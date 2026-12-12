"""
Tests for Phase 3 French subject (Lecture & Littérature passages, 12 standalone
skills, Missions-style multi-checkpoint reading hub, read-aloud accommodation,
and always-on French gate).
"""
import json
import random

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from qastudio.lint import PASSAGE_STORY_MAX, lint_french
from qastudio.models import SkillCertification
from qastudio.taxonomy import field_of
from quiz import plans
from quiz.french import FRENCH_GENERATORS, FRENCH_SKILL_MAP, PHASE1_SKILLS, PHASE2_SKILLS, PHASE3_SKILLS
from quiz.french import lecture as fr_lecture
from quiz.models import ProblemInteraction, Skill
from quiz.taxonomy import invalidate as reload_cache
from quiz.views import _check_practice

User = get_user_model()


class Phase3GeneratorsAndPassagesTest(TestCase):

    def test_passage_bank_size_grades_and_length_bounds(self):
        passages = fr_lecture.all_passages()
        self.assertEqual(len(passages), 20)
        for grade in (3, 4, 5, 6):
            gp = fr_lecture.all_passages(grade=grade)
            self.assertEqual(len(gp), 5, f'Expected 5 passages for grade {grade}')
            for p in gp:
                self.assertLessEqual(len(p['id']), 20, p['id'])        # ProblemInteraction.item holds 20 characters
                self.assertLessEqual(len(p['text']), PASSAGE_STORY_MAX, p['id'])
                self.assertGreaterEqual(len(p['checkpoints']), 4, p['id'])
                self.assertEqual(len(p['order_events']), 4, p['id'])
                for cp in p['checkpoints']:
                    self.assertIn(cp['skill'], FRENCH_GENERATORS, (p['id'], cp['skill']))

    def test_all_phase3_skills_seeded_and_full_83_skill_prereq_graph_acyclic(self):
        self.assertEqual(len(PHASE3_SKILLS), 12)
        self.assertEqual(len(PHASE1_SKILLS) + len(PHASE2_SKILLS) + len(PHASE3_SKILLS), 83)
        for row in PHASE3_SKILLS:
            slug = row[0]
            self.assertLessEqual(len(slug), 50, slug)
            sk = Skill.objects.get(slug=slug)
            self.assertEqual(sk.domain.subject, 'fr')
            fid, _, _ = field_of(sk)
            self.assertIn(fid, ('lecture', 'litterature'), (slug, fid))

        for start in FRENCH_SKILL_MAP:
            seen, cur = set(), start
            while cur:
                self.assertNotIn(cur, seen, f'Cycle at {cur}')
                seen.add(cur)
                cur = (FRENCH_SKILL_MAP.get(cur) or {}).get('prereq')

    def test_every_phase3_generator_deterministic_lint_clean_and_answerable(self):
        for row in PHASE3_SKILLS:
            slug = row[0]
            gen = FRENCH_GENERATORS[slug]
            for level in ('easy', 'medium', 'hard'):
                for seed in range(1, 11):
                    random.seed(seed)
                    q1 = gen(level)
                    random.seed(seed)
                    q2 = gen(level)
                    self.assertEqual(q1, q2, f'{slug}({level}, seed={seed}) not deterministic')
                    self.assertTrue(q1.get('passage'), f'{slug} missing passage')
                    self.assertTrue(q1.get('passage_title'), f'{slug} missing passage_title')

                    errors = [f for f in lint_french(q1, slug) if f['severity'] == 'error']
                    self.assertEqual(errors, [], f'{slug}({level}, seed={seed}) lint errors: {errors}')

                    qt = q1['q_type']
                    if qt == 'multiple_choice':
                        idx = next(i for i, c in enumerate(q1['choices']) if c.get('correct'))
                        self.assertTrue(_check_practice(q1, str(idx)), f'{slug} mc failed')
                    elif qt == 'ordering':
                        ordered = [it['label'] for it in sorted(q1['items'], key=lambda x: x['order'])]
                        self.assertTrue(_check_practice(q1, json.dumps(ordered)), f'{slug} order failed')


@override_settings(FRENCH_ENABLED=True)
class LectureMissionsEndToEndTests(TestCase):

    def setUp(self):
        reload_cache()
        self.user = User.objects.create_user('lectrice_p3', password='pw')
        self.client.force_login(self.user)

    def tearDown(self):
        reload_cache()

    def _certify(self, slug):
        sk = Skill.objects.get(slug=slug)
        SkillCertification.objects.update_or_create(
            skill=sk, defaults={'state': SkillCertification.CERTIFIED, 'certified_by': 'ai'},
        )
        reload_cache()

    def test_lecture_hub_and_passage_gated_when_uncertified_or_flag_off(self):
        # Uncertified: hub and passage return 403
        self.assertEqual(self.client.get('/lecture/').status_code, 403)
        self.assertEqual(self.client.get('/lecture/g3-cabane-a-sucre/').status_code, 403)

        # Certify Grade 3 lecture skill, then turn flag off: still 403
        self._certify('fr-g3-lecture-explicite')
        with override_settings(FRENCH_ENABLED=False):
            reload_cache()
            self.assertEqual(self.client.get('/lecture/').status_code, 403)
            self.assertEqual(self.client.get('/lecture/g3-cabane-a-sucre/').status_code, 403)

    def test_multi_checkpoint_reading_mission_and_read_aloud_accommodation(self):
        self._certify('fr-g3-lecture-explicite')

        # Home page shows Reading Missions banner on French subject only
        r_fr = self.client.get('/?lang=fr&subject=fr')
        self.assertEqual(r_fr.status_code, 200)
        self.assertIn('Missions de lecture', r_fr.content.decode())
        r_math = self.client.get('/?lang=fr&subject=math')
        self.assertNotIn('Missions de lecture', r_math.content.decode())

        # Hub lists Grade 3 passages
        r_hub = self.client.get('/lecture/?lang=fr&grade=3')
        self.assertEqual(r_hub.status_code, 200)
        self.assertIn('Une journée à la cabane à sucre', r_hub.content.decode())

        # Open passage mission; answer keys are NOT leaked in HTML config
        r_pass = self.client.get('/lecture/g3-cabane-a-sucre/?lang=fr')
        self.assertEqual(r_pass.status_code, 200)
        self.assertIn('Écouter le texte', r_pass.content.decode())
        self.assertNotIn('"correct": true', r_pass.content.decode())

        # Solve all 4 checkpoints on the first try with read_aloud accommodation
        state = self.client.session['fr_lecture_mission']
        total_cps = len(state['checkpoints'])
        self.assertEqual(total_cps, 4)

        for idx in range(total_cps):
            state = self.client.session['fr_lecture_mission']
            right_idx = next(j for j, c in enumerate(state['checkpoints'][idx]['choices']) if c['correct'])
            resp = self.client.post(
                '/lecture/answer/',
                data=json.dumps({
                    'n': idx,
                    'answer': right_idx,
                    'accommodation': 'read_aloud' if idx == 0 else '',
                }),
                content_type='application/json',
            )
            self.assertEqual(resp.status_code, 200)
            body = resp.json()
            self.assertTrue(body['correct'])
            self.assertTrue(body['settled'])
            if idx == total_cps - 1:
                self.assertTrue(body['done'])
                self.assertTrue(body['perfect'])
                self.assertEqual(body['bonus'], 2)

        # 4 skill-tagged ProblemInteractions recorded with accommodation='read_aloud'
        pis = list(ProblemInteraction.objects.filter(user=self.user, level='lecture').order_by('pk'))
        self.assertEqual(len(pis), 4)
        self.assertTrue(all(p.is_correct for p in pis))
        self.assertTrue(all(p.review.get('accommodation') == 'read_aloud' for p in pis))
        # French Reading Missions do NOT count toward free daily math quota (Decision 6)
        self.assertEqual(plans.answered_today(self.user), 0)
