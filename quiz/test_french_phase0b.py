"""
Tests for French upgrade Phase 0b — sticky subject switcher UX (upgrades.md §5.3 & §6.2).
"""
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase, override_settings

from qastudio.models import SkillCertification
from quiz import taxonomy
from quiz.generators import GENERATORS
from quiz.models import ParentProfile, ProblemInteraction, Skill, SkillDomain, Student


def _dummy_fr_gen(level='medium'):
    return {
        'q_type': 'multiple_choice',
        'prompt_fr': 'Conjugue : Nous ___ (finir).',
        'prompt_en': '',
        'choices': [
            {'label': 'finissons', 'correct': True, 'error_type': '', 'feedback_fr': '', 'feedback_en': ''},
            {'label': 'finisons', 'correct': False, 'error_type': 'conj_radical', 'feedback_fr': '', 'feedback_en': ''},
        ],
        'hint_fr': 'Les verbes en -ir prennent -issons.',
        'hint_en': 'Regular -ir verbs take -issons with nous.',
        'explanation_fr': 'Nous finissons.',
        'explanation_en': 'Nous finissons.',
    }


class SubjectSwitcherUXTests(TestCase):
    def setUp(self):
        taxonomy.invalidate()
        self.kid = User.objects.create_user('leo_0b', password='secret')
        self.student = Student.objects.create(user=self.kid, grade=4)
        self.parent_user = User.objects.create_user('mom_0b', password='secret', email='m0b@example.com')
        self.parent = ParentProfile.objects.create(user=self.parent_user)
        self.parent.children.add(self.kid)

        self.fr_domain = SkillDomain.objects.create(
            slug='fr-g4-conj-0b', subject='fr',
            name_en='Conjugation (G4)', name_fr='Conjugaison (4e)',
            icon='📖', grade=4, order=998,
        )
        self.fr_skill = Skill.objects.create(
            slug='fr-g4-present-0b', domain=self.fr_domain,
            name_en='Present tense (-ir)', name_fr='Présent des verbes en -ir',
            answer_type='french_word', is_active=True, order=1,
        )
        cert, _ = SkillCertification.objects.get_or_create(skill=self.fr_skill)
        cert.state = SkillCertification.CERTIFIED
        cert.approved_count = cert.threshold
        cert.save()
        taxonomy.invalidate()

    def tearDown(self):
        taxonomy.invalidate()

    @override_settings(FRENCH_ENABLED=False)
    def test_switcher_hidden_and_subject_forced_to_math_when_off(self):
        self.client.login(username='leo_0b', password='secret')
        r = self.client.get('/?lang=fr&subject=fr&grade=4')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context['subject'], 'math')
        self.assertNotContains(r, 'subject=fr')
        self.assertNotContains(r, 'Présent des verbes en -ir')

        r_dash = self.client.get('/progress/?lang=fr&subject=fr')
        self.assertEqual(r_dash.status_code, 200)
        self.assertNotContains(r_dash, 'Filtrer par matière')

    @override_settings(FRENCH_ENABLED=True, QA_GATE_ENABLED=False)
    def test_home_switcher_is_sticky_and_preserves_grade(self):
        self.client.login(username='leo_0b', password='secret')
        # Switch to French on grade 4
        r = self.client.get('/?lang=fr&subject=fr&grade=4')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context['subject'], 'fr')
        self.assertEqual(r.context['grade_filter'], 4)
        self.assertContains(r, 'Présent des verbes en -ir')
        self.assertTrue(all(g['subject'] == 'fr' for g in r.context['topic_groups']))
        self.assertIsNone(r.context['mission_grade'])

        # Session remembers French when ?subject is omitted
        r2 = self.client.get('/?lang=fr&grade=4')
        self.assertEqual(r2.context['subject'], 'fr')
        self.assertContains(r2, 'Présent des verbes en -ir')

        # Switching back to Math preserves grade 4
        r3 = self.client.get('/?lang=fr&subject=math&grade=4')
        self.assertEqual(r3.context['subject'], 'math')
        self.assertEqual(r3.context['grade_filter'], 4)
        self.assertTrue(all(g['subject'] == 'math' for g in r3.context['topic_groups']))

    @override_settings(FRENCH_ENABLED=True, QA_GATE_ENABLED=False)
    def test_practice_drawer_scoped_to_active_skill_subject(self):
        self.client.login(username='leo_0b', password='secret')
        with patch.dict(GENERATORS, {self.fr_skill.slug: _dummy_fr_gen}):
            r_fr = self.client.get(f'/practice/{self.fr_skill.slug}/?lang=fr')
            self.assertEqual(r_fr.status_code, 200)
            self.assertTrue(all(g['subject'] == 'fr' for g in r_fr.context['topic_groups']))

        r_math = self.client.get('/practice/add/?lang=fr')
        self.assertEqual(r_math.status_code, 200)
        self.assertTrue(all(g['subject'] == 'math' for g in r_math.context['topic_groups']))

    @override_settings(FRENCH_ENABLED=True, QA_GATE_ENABLED=False)
    def test_progress_and_parent_dashboard_subject_filters(self):
        ProblemInteraction.objects.create(user=self.kid, topic='add', is_correct=True)
        ProblemInteraction.objects.create(user=self.kid, topic=self.fr_skill.slug, is_correct=True)
        ProblemInteraction.objects.create(user=self.kid, topic=self.fr_skill.slug, is_correct=False)

        self.client.login(username='leo_0b', password='secret')
        r_fr = self.client.get('/progress/?lang=fr&tab=skills&subject=fr')
        self.assertEqual(r_fr.status_code, 200)
        self.assertEqual([s['slug'] for s in r_fr.context['skills']], [self.fr_skill.slug])
        self.assertEqual(r_fr.context['summary_cards'][1]['value'], 2)

        r_math = self.client.get('/progress/?lang=fr&tab=skills&subject=math')
        self.assertEqual(r_math.status_code, 200)
        self.assertEqual([s['slug'] for s in r_math.context['skills']], ['add'])
        self.assertEqual(r_math.context['summary_cards'][1]['value'], 1)

        self.client.logout()
        self.client.login(username='mom_0b', password='secret')
        r_parent_fr = self.client.get('/parent/?lang=fr&subject=fr')
        self.assertEqual(r_parent_fr.status_code, 200)
        self.assertContains(r_parent_fr, '📖 Français')
        child_skills = r_parent_fr.context['children_data'][0]['skills']
        self.assertEqual([s['slug'] for s in child_skills], [self.fr_skill.slug])
