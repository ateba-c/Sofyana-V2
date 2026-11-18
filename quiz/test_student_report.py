from django.contrib.auth.models import User
from django.test import TestCase

from qastudio.models import AuditEntry, QuestionSample, SkillCertification
from quiz.models import Student


class StudentReportTests(TestCase):
    def setUp(self):
        self.kid = User.objects.create_user('tester', password='pw-123456')
        Student.objects.create(user=self.kid, grade=4)
        self.client.login(username='tester', password='pw-123456')

    def _answer(self, slug='subtract'):
        self.client.get(f'/practice/{slug}/next/?lang=fr&level=medium')
        q = self.client.session[f'pq_{slug}']
        self.client.post(f'/practice/{slug}/check/', {'answer': '0', 'level': 'medium', 'lang': 'fr'})
        return q

    def test_live_questions_are_seeded_and_reproducible(self):
        from qastudio import sampling
        q = self._answer()
        self.assertIsInstance(q.get('seed'), int)
        regen = sampling.generate('subtract', 'medium', q['seed'])
        self.assertEqual(regen['correct_answers'], q['correct_answers'])

    def test_report_queues_the_exact_question_without_touching_certification(self):
        q = self._answer()
        html = self.client.post('/practice/subtract/report/',
                                {'reason': 'wrong_answer', 'text': 'je pense que c est faux', 'level': 'medium', 'lang': 'fr'}).content.decode()
        self.assertIn('Merci', html)
        s = QuestionSample.objects.get()
        self.assertEqual(s.student_reports, 1)
        self.assertEqual(s.seed, q['seed'])
        self.assertEqual(s.payload['correct_answers'], q['correct_answers'])
        self.assertTrue(AuditEntry.objects.filter(sample=s, action='student_report', user=self.kid).exists())
        self.assertFalse(SkillCertification.objects.filter(state=SkillCertification.DEGRADED).exists())
        # a second tap on the same question does not count twice
        self.client.post('/practice/subtract/report/', {'reason': 'unclear', 'lang': 'fr'})
        self.assertEqual(QuestionSample.objects.get().student_reports, 1)

    def test_feedback_shows_report_button(self):
        self.client.get('/practice/subtract/next/?lang=fr&level=medium')
        html = self.client.post('/practice/subtract/check/', {'answer': '0', 'level': 'medium', 'lang': 'fr'}).content.decode()
        self.assertIn('Signaler un problème', html)
