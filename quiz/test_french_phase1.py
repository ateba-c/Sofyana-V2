"""
Tests for French Phase 1 — Core Deterministic French (Grades 3-6, 41 skills),
select_tokens widget, multi-order ordering, and end-to-end vertical slice.
"""
import json

from django.contrib.auth.models import User
from django.test import TestCase, override_settings

from qastudio import lint, sampling
from qastudio.models import SkillCertification
from quiz import taxonomy
from quiz.french import FRENCH_SKILL_MAP, PHASE1_SKILLS
from quiz.models import ParentAssignment, ParentProfile, ProblemInteraction, Skill, Student
from quiz.views import _check_practice


class Phase1CatalogAndGeneratorTests(TestCase):
    def test_all_phase1_skills_seeded_valid_slugs_and_acyclic_prereqs(self):
        self.assertGreaterEqual(len(PHASE1_SKILLS), 40)
        for row in PHASE1_SKILLS:
            slug = row[0]
            self.assertLessEqual(len(slug), 50, f'slug too long for ProblemInteraction.topic: {slug}')
            sk = Skill.objects.get(slug=slug)
            self.assertEqual(sk.domain.subject, 'fr')
            self.assertTrue(sk.answer_type.startswith('french_'), f'{slug} must declare French answer_type')
            self.assertIn(sk.domain.grade, (3, 4, 5, 6))

        # Acyclic prerequisite graph check
        for start in FRENCH_SKILL_MAP:
            seen, cur = set(), start
            while cur:
                self.assertNotIn(cur, seen, f'Prerequisite cycle detected at {cur}')
                seen.add(cur)
                cur = (FRENCH_SKILL_MAP.get(cur) or {}).get('prereq')

    @override_settings(FRENCH_VARIANT='qc')
    def test_all_phase1_generators_deterministic_lint_clean_and_answerable(self):
        for row in PHASE1_SKILLS:
            slug = row[0]
            for level in ('easy', 'medium', 'hard'):
                # Seeded determinism
                a = sampling.fingerprint(sampling.generate(slug, level, 42))
                b = sampling.fingerprint(sampling.generate(slug, level, 42))
                self.assertEqual(a, b, f'{slug}/{level} not deterministic')

                for seed in range(1, 11):
                    payload = sampling.generate(slug, level, seed)
                    self.assertEqual(payload.get('content_lang'), 'fr', f'{slug}/{level}')
                    findings = lint.lint_payload(payload, slug)
                    errors = [f for f in findings if f['severity'] == 'error']
                    self.assertEqual(errors, [], f'{slug}/{level}#{seed} lint errors: {errors}')

                    # Verify _check_practice accepts the generated key
                    q = sampling.render_question(payload, slug, 'fr')
                    qt = q['q_type']
                    if qt == 'multiple_choice':
                        idx = next(i for i, c in enumerate(q['choices']) if c.get('correct'))
                        self.assertTrue(_check_practice(q, str(idx)), f'{slug}/{level}#{seed}')
                        wrong_idx = next(i for i, c in enumerate(q['choices']) if not c.get('correct'))
                        self.assertFalse(_check_practice(q, str(wrong_idx)), f'{slug}/{level}#{seed}')
                    elif qt == 'text_input':
                        self.assertTrue(_check_practice(q, q['correct_answers'][0]), f'{slug}/{level}#{seed}')
                        self.assertFalse(_check_practice(q, 'zzz_invalide'), f'{slug}/{level}#{seed}')
                    elif qt == 'select_tokens':
                        self.assertTrue(_check_practice(q, json.dumps(q['correct_token_ids'])), f'{slug}/{level}#{seed}')
                        self.assertFalse(_check_practice(q, json.dumps([])), f'{slug}/{level}#{seed}')
                    elif qt == 'mix_match':
                        ans_map = {p['left']: p['right'] for p in q['pairs']}
                        self.assertTrue(_check_practice(q, json.dumps(ans_map)), f'{slug}/{level}#{seed}')

    def test_multi_order_ordering_accepts_alternate_valid_order(self):
        q = {
            'q_type': 'ordering',
            'items': [
                {'label': 'Demain,', 'order': 1},
                {'label': 'les enfants', 'order': 2},
                {'label': 'jouent au parc.', 'order': 3},
            ],
            'accepted_orders': [
                ['Les enfants', 'jouent au parc', 'demain.'],
                ['les enfants', 'jouent au parc.', 'Demain,'],
            ],
        }
        self.assertTrue(_check_practice(q, json.dumps(['Demain,', 'les enfants', 'jouent au parc.'])))
        self.assertTrue(_check_practice(q, json.dumps(['les enfants', 'jouent au parc.', 'Demain,'])))
        self.assertFalse(_check_practice(q, json.dumps(['jouent au parc.', 'Demain,', 'les enfants'])))


class Phase1VerticalSliceEndToEndTests(TestCase):
    def setUp(self):
        taxonomy.invalidate()
        self.kid = User.objects.create_user('zoe_p1', password='secret')
        self.student = Student.objects.create(user=self.kid, grade=3)
        self.parent_user = User.objects.create_user('papa_p1', password='secret', email='p1@example.com')
        self.parent = ParentProfile.objects.create(user=self.parent_user)
        self.parent.children.add(self.kid)
        for slug in ('fr-g3-present-reguliers', 'fr-g3-adjectif'):
            sk = Skill.objects.get(slug=slug)
            cert, _ = SkillCertification.objects.get_or_create(skill=sk)
            cert.state = SkillCertification.CERTIFIED
            cert.certified_by = 'ai'
            cert.approved_count = cert.threshold
            cert.save()
        taxonomy.invalidate()

    def tearDown(self):
        taxonomy.invalidate()

    @override_settings(FRENCH_ENABLED=True, QA_GATE_ENABLED=False)
    def test_vertical_slice_conjugation_and_select_tokens_end_to_end(self):
        # 1) Parent assigns fr-g3-present-reguliers
        self.client.login(username='papa_p1', password='secret')
        self.client.post('/parent/assign/', {'child_id': self.kid.pk, 'topic_slug': 'fr-g3-present-reguliers'})
        self.assertTrue(ParentAssignment.objects.filter(student=self.kid, topic_slug='fr-g3-present-reguliers').exists())

        # 2) Student practices fr-g3-present-reguliers (typed medium) & gets stars + assignment progress
        self.client.logout()
        self.client.login(username='zoe_p1', password='secret')
        r_page = self.client.get('/practice/fr-g3-present-reguliers/?lang=fr&level=medium')
        self.assertEqual(r_page.status_code, 200)
        r_next = self.client.get('/practice/fr-g3-present-reguliers/next/?lang=fr&level=medium')
        self.assertEqual(r_next.status_code, 200)
        q = self.client.session['pq_fr-g3-present-reguliers']
        r_check = self.client.post('/practice/fr-g3-present-reguliers/check/', {
            'lang': 'fr', 'level': 'medium', 'answer': q['correct_answers'][0],
        })
        self.assertEqual(r_check.status_code, 200)
        self.assertContains(r_check, 'data-correct="true"')
        pa = ParentAssignment.objects.get(student=self.kid, topic_slug='fr-g3-present-reguliers')
        self.assertEqual(pa.questions_done, 1)
        self.assertEqual(pa.correct_done, 1)

        # 3) Student practices select_tokens widget (fr-g3-adjectif)
        r_tok = self.client.get('/practice/fr-g3-adjectif/next/?lang=fr&level=medium')
        self.assertEqual(r_tok.status_code, 200)
        self.assertContains(r_tok, 'pq-tokens-answer')
        qt = self.client.session['pq_fr-g3-adjectif']
        r_tok_ok = self.client.post('/practice/fr-g3-adjectif/check/', {
            'lang': 'fr', 'level': 'medium', 'answer': json.dumps(qt['correct_token_ids']),
        })
        self.assertEqual(r_tok_ok.status_code, 200)
        self.assertContains(r_tok_ok, 'data-correct="true"')

        # 4) Progress page filters to French accurately
        r_prog = self.client.get('/progress/?lang=fr&tab=skills&subject=fr')
        self.assertEqual(r_prog.status_code, 200)
        self.assertEqual({s['slug'] for s in r_prog.context['skills']},
                         {'fr-g3-present-reguliers', 'fr-g3-adjectif'})
        self.assertEqual(ProblemInteraction.objects.filter(user=self.kid).count(), 2)


class FrenchCatalogueIntegrityTests(TestCase):
    """Guards for later edits: the seeded catalogue and the code agree; every French error code is explained."""

    def test_seed_migration_matches_the_code_catalogue(self):
        # Changing a name, description or link in quiz/french needs a new migration (0039 is frozen)
        from pathlib import Path
        import quiz.migrations
        from quiz.french import PHASE1_SKILLS, PHASE2_SKILLS, PHASE3_SKILLS
        data = json.loads((Path(quiz.migrations.__file__).parent / '0039_seed_french.json').read_text(encoding='utf-8'))
        frozen = {s['slug']: s for s in data['skills']}
        rows = PHASE1_SKILLS + PHASE2_SKILLS + PHASE3_SKILLS
        self.assertEqual(set(frozen), {r[0] for r in rows})
        for slug, dom, nfr, nen, ref, at, dfr, den, kfr, ken, _ in rows:
            s = frozen[slug]
            self.assertEqual((s['domain'], s['name_fr'], s['name_en'], s['answer_type'], s['description_fr'], s['description_en']),
                             (dom, nfr, nen, at, dfr, den), slug)
            m = FRENCH_SKILL_MAP[slug]
            self.assertEqual((s['prereq'], s['next'], s['mastery_next'], s['downgrade']),
                             (m['prereq'], m['next'], m['mastery_next'], m['downgrade']), slug)

    def test_every_french_error_code_has_a_label_and_a_tip(self):
        import random
        from quiz.french import FRENCH_GENERATORS
        from quiz.progress import TIPS
        from quiz.views import ERROR_TYPE_LABELS
        from quiz.lecture_views import ERROR_BY_KIND
        codes = set(ERROR_BY_KIND.values())
        for slug, gen in FRENCH_GENERATORS.items():
            for lv in ('easy', 'medium', 'hard'):
                for seed in range(15):
                    random.seed(seed)
                    q = gen(lv)
                    codes |= {c.get('error_type') for c in q.get('choices') or []} | {q.get('error_type')}
        for code in codes - {None, ''}:
            self.assertIn(code, ERROR_TYPE_LABELS, code)
            self.assertIn(code, TIPS, code)
