from django.contrib.auth.models import User
from django.test import TestCase

from quiz.models import ParentProfile, ProblemInteraction, Student
from quiz.progress import skill_summaries


class SkillSummaryTests(TestCase):
    def setUp(self):
        self.kid = User.objects.create_user('kid', password='pw-123456')
        Student.objects.create(user=self.kid, grade=4)

    def _log(self, topic, ok, err=''):
        ProblemInteraction.objects.create(user=self.kid, topic=topic, level='medium', is_correct=ok, error_type=err)

    def test_recurring_mistake_is_named_with_a_tip(self):
        for _ in range(3):
            self._log('subtract', False, 'smaller_from_larger')
        self._log('subtract', True)
        self._log('subtract', False, 'off_by_one')
        s = skill_summaries(self.kid, 'fr')[0]
        self.assertEqual(s['slug'], 'subtract')
        self.assertEqual(s['status'], 'learning')
        self.assertEqual(s['mistake']['code'], 'smaller_from_larger')
        self.assertIn('échange', s['mistake']['tip'])

    def test_single_slip_is_not_a_pattern_and_mastery_needs_8_of_10(self):
        for i in range(10):
            self._log('add', i != 3, 'off_by_one' if i == 3 else '')
        s = skill_summaries(self.kid, 'fr')[0]
        self.assertEqual(s['status'], 'mastered')
        self.assertIsNone(s['mistake'])

    def test_unknown_or_hidden_skill_codes_are_not_shown_raw(self):
        self._log('no-such-skill', False)
        self.assertEqual(skill_summaries(self.kid, 'fr'), [])

    def test_pages_render_for_child_and_parent(self):
        for _ in range(3):
            self._log('subtract', False, 'smaller_from_larger')
        self.client.login(username='kid', password='pw-123456')
        html = self.client.get('/progress/?lang=fr').content.decode()
        self.assertIn('Mes compétences', html)
        self.assertIn('Retravailler', html)
        self.client.logout()
        mom = User.objects.create_user('mom', password='pw-123456', email='m@example.invalid')
        ParentProfile.objects.create(user=mom).children.add(self.kid)
        self.client.login(username='mom', password='pw-123456')
        html = self.client.get('/parent/?lang=fr').content.decode()
        self.assertIn('Où en est kid', html)
        self.assertIn('Erreur qui revient', html)
