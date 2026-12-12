"""
Tests for Phase 2 French subject (Syntaxe, Ponctuation, Vocabulaire, Dictée,
accommodation recording, and subject-scoped AI search).
"""
import json
import random

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from qastudio.lint import lint_french
from qastudio.models import SkillCertification
from qastudio.taxonomy import field_of
from quiz.ai import search as ai_search
from quiz.french import FRENCH_GENERATORS, FRENCH_SKILL_MAP, PHASE2_SKILLS
from quiz.models import ProblemInteraction, Skill
from quiz.taxonomy import invalidate as reload_cache
from quiz.views import _check_practice

User = get_user_model()


class Phase2GeneratorsTest(TestCase):

    def test_all_phase2_skills_seeded_and_valid(self):
        self.assertEqual(len(PHASE2_SKILLS), 30)
        for row in PHASE2_SKILLS:
            slug = row[0]
            self.assertLessEqual(len(slug), 50, slug)
            self.assertEqual(slug, slug.lower())
            self.assertIn(slug, FRENCH_GENERATORS)
            self.assertIn(slug, FRENCH_SKILL_MAP)
            sk = Skill.objects.get(slug=slug)
            self.assertEqual(sk.domain.subject, 'fr')
            self.assertTrue(sk.answer_type.startswith('french_'), slug)
            fid, _, _ = field_of(sk)
            self.assertIn(fid, ('syntaxe', 'ponctuation', 'vocabulaire', 'orthographe'), (slug, fid))

    def test_prereq_graph_acyclic_across_phase1_and_2(self):
        for start in FRENCH_SKILL_MAP:
            seen, cur = set(), start
            while cur:
                self.assertNotIn(cur, seen, f'Cycle at {cur}')
                seen.add(cur)
                cur = (FRENCH_SKILL_MAP.get(cur) or {}).get('prereq')

    def test_every_phase2_generator_deterministic_lint_clean_and_answerable(self):
        for row in PHASE2_SKILLS:
            slug = row[0]
            gen = FRENCH_GENERATORS[slug]
            for level in ('easy', 'medium', 'hard'):
                for seed in range(1, 11):
                    random.seed(seed)
                    q1 = gen(level)
                    random.seed(seed)
                    q2 = gen(level)
                    self.assertEqual(q1, q2, f'{slug}({level}, seed={seed}) not deterministic')

                    errors = [f for f in lint_french(q1, slug) if f['severity'] == 'error']
                    self.assertEqual(errors, [], f'{slug}({level}, seed={seed}) lint errors: {errors}')

                    # Dictation must NEVER show the exact target answer in the prompt
                    if slug.startswith('fr-') and 'dictee' in slug:
                        self.assertIn('dictation', q1)
                        target = q1['correct_answers'][0].lower()
                        self.assertNotIn(target, q1['prompt_fr'].lower(), f'{slug} leaked target in prompt')

                    # Every generated item must be answerable via _check_practice
                    qt = q1['q_type']
                    if qt == 'multiple_choice':
                        idx = next(i for i, c in enumerate(q1['choices']) if c.get('correct'))
                        self.assertTrue(_check_practice(q1, str(idx)), f'{slug} mc failed')
                    elif qt == 'text_input':
                        q1_typed = {**q1, 'answer_type': q1.get('answer_type') or row[5]}
                        self.assertTrue(_check_practice(q1_typed, q1['correct_answers'][0]), f'{slug} typed failed')
                    elif qt == 'ordering':
                        ordered = [it['label'] for it in sorted(q1['items'], key=lambda x: x['order'])]
                        self.assertTrue(_check_practice(q1, json.dumps(ordered)), f'{slug} order failed')
                        for alt in q1.get('accepted_orders') or []:
                            self.assertTrue(_check_practice(q1, json.dumps(alt)), f'{slug} alt order failed')
                    elif qt == 'select_tokens':
                        self.assertTrue(
                            _check_practice(q1, json.dumps(q1['correct_token_ids'])),
                            f'{slug} select_tokens failed',
                        )


@override_settings(FRENCH_ENABLED=True)
class DictationAndSearchTests(TestCase):

    def setUp(self):
        reload_cache()
        self.user = User.objects.create_user('eleve_p2', password='pw')
        self.client.force_login(self.user)

    def tearDown(self):
        reload_cache()

    def _certify(self, slug):
        sk = Skill.objects.get(slug=slug)
        SkillCertification.objects.update_or_create(
            skill=sk, defaults={'state': SkillCertification.CERTIFIED, 'certified_by': 'ai'},
        )
        reload_cache()
        return sk

    def test_dictation_vertical_slice_and_accommodation_recorded(self):
        slug = 'fr-g3-dictee-mots'
        self._certify(slug)

        r_next = self.client.get(f'/practice/{slug}/next/?level=medium&lang=fr')
        self.assertEqual(r_next.status_code, 200)
        html = r_next.content.decode()
        self.assertIn('Écouter / Réécouter la dictée', html)
        self.assertIn('Plus lentement', html)
        # the words to write never appear as visible text (only as the speech source)
        q0 = self.client.session[f'pq_{slug}']
        self.assertNotIn(f'>{q0["correct_answers"][0]}<', html)
        self.assertIn('name="accommodation"', html)

        q = self.client.session[f'pq_{slug}']
        ans = q['correct_answers'][0]

        r_chk = self.client.post(f'/practice/{slug}/check/', {
            'level': 'medium', 'lang': 'fr', 'answer': ans, 'accommodation': 'slow',
        })
        self.assertEqual(r_chk.status_code, 200)
        pi = ProblemInteraction.objects.filter(user=self.user, topic=slug).latest('pk')
        self.assertTrue(pi.is_correct)
        self.assertEqual(pi.review.get('accommodation'), 'slow')

    def test_subject_scoped_ai_search_hides_uncertified_french_and_finds_certified(self):
        # Uncertified French skill must not show up in French search
        res_before, eng = ai_search.search_skills('imparfait conjugaison', lang='fr', subject='fr')
        self.assertEqual(eng, 'keyword')
        self.assertEqual(res_before, [])

        # Certify one French skill and verify it is found ONLY under subject='fr'
        self._certify('fr-g4-imparfait')
        self._certify('fr-g3-synonymes')
        res_fr, _ = ai_search.search_skills('imparfait conjugaison', lang='fr', subject='fr')
        slugs_fr = [r['slug'] for r in res_fr]
        self.assertIn('fr-g4-imparfait', slugs_fr)
        self.assertTrue(all(s.startswith('fr-') for s in slugs_fr))

        # Math search never leaks French skills
        res_math, _ = ai_search.search_skills('imparfait synonyme', lang='fr', subject='math')
        self.assertFalse(any(r['slug'].startswith('fr-') for r in res_math))

        # Search page shows subject switcher when FRENCH_ENABLED=True
        r_page = self.client.get('/search/?lang=fr&subject=fr')
        self.assertEqual(r_page.status_code, 200)
        self.assertIn('Français', r_page.content.decode())

        # Search POST endpoint with subject=fr returns the certified French skill
        r_run = self.client.post('/search/run/', {'q': 'synonyme contraire', 'lang': 'fr', 'subject': 'fr'})
        self.assertEqual(r_run.status_code, 200)
        self.assertIn('fr-g3-synonymes', r_run.content.decode())

    @override_settings(FRENCH_ENABLED=False)
    def test_search_page_hides_french_toggle_when_flag_off(self):
        reload_cache()
        self._certify('fr-g3-synonymes')
        r_page = self.client.get('/search/?lang=fr')
        self.assertEqual(r_page.status_code, 200)
        self.assertNotIn('subject === \'fr\'', r_page.content.decode())
        # Even if someone POSTs subject=fr while flag is off, it falls back to math
        r_run = self.client.post('/search/run/', {'q': 'synonyme', 'lang': 'fr', 'subject': 'fr'})
        self.assertNotIn('fr-g3-synonymes', r_run.content.decode())
