from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase

from quiz.diagnose import diagnose, prompt_numbers
from quiz.models import ProblemInteraction, Student


class DiagnoseRulesTests(SimpleTestCase):
    def code(self, student, correct, prompt=''):
        d = diagnose(student, correct, prompt_numbers(prompt))
        return d and d['error_type']

    def test_right_answer_or_unparseable_is_not_diagnosed(self):
        self.assertIsNone(diagnose('42', '42'))
        self.assertIsNone(diagnose('quarante', '42'))
        self.assertIsNone(diagnose('', '42'))

    def test_exact_patterns(self):
        self.assertEqual(self.code('-7', '7'), 'sign_error')
        self.assertEqual(self.code('890', '89'), 'place_value_shift')
        self.assertEqual(self.code('8,9', '89'), 'place_value_shift')
        self.assertEqual(self.code('98', '89'), 'digits_swapped')
        self.assertEqual(self.code('41', '42'), 'off_by_one')
        self.assertEqual(self.code('51', '61', 'Calcule 35 + 26.'), 'regrouping')

    def test_operation_confusion_names_the_calculation(self):
        d = diagnose('73', '43', prompt_numbers('Calcule 58 − 15.'))
        self.assertEqual(d['error_type'], 'used_addition')
        self.assertIn('58 + 15 = 73', d['feedback_fr'])
        self.assertIn('58 + 15 = 73', d['feedback_en'])

    def test_copied_number_from_question(self):
        self.assertEqual(self.code('15', '43', 'Calcule 58 − 15.'), 'copied_given')

    def test_no_guess_when_nothing_matches(self):
        self.assertIsNone(diagnose('17', '43', prompt_numbers('Calcule 58 − 15.')))

    def test_prompt_numbers_reads_decimals_fractions_and_bold(self):
        self.assertEqual([str(x) for x in prompt_numbers('**3,5** kg et 3/4 de 12')], ['7/2', '3/4', '12'])


class FeedbackPageTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('kid', password='pw-123456')
        Student.objects.create(user=self.user, grade=4)
        self.client.login(username='kid', password='pw-123456')

    def _serve(self, q):
        s = self.client.session
        s['pq_subtract'] = q
        s.save()

    def _typed(self):
        return {'q_type': 'text_input', 'prompt_fr': 'Calcule 58 − 15.', 'prompt_en': 'Calculate 58 − 15.',
                'correct_answers': ['43'], 'answer_type': 'integer',
                'explanation_fr': '58 − 15 = 43', 'explanation_en': '58 − 15 = 43', 'choices': []}

    def test_typed_wrong_answer_is_diagnosed_and_logged_without_the_answer(self):
        self._serve(self._typed())
        r = self.client.post('/practice/subtract/check/', {'answer': '73', 'level': 'medium', 'lang': 'fr'})
        html = r.content.decode()
        self.assertIn('58 + 15 = 73', html)            # names the mistake
        self.assertIn('Bonne réponse', html)            # shows the right answer
        self.assertIn('Question suivante', html)        # manual next, no auto-advance
        self.assertNotIn('setTimeout(function () { htmx.trigger(area', html)
        it = ProblemInteraction.objects.get()
        self.assertEqual(it.error_type, 'used_addition')
        # The typed answer is kept only in the day review snapshot (quiz/activity.py), nowhere else.
        text_fields = [f.name for f in ProblemInteraction._meta.get_fields()
                       if f.get_internal_type() in ('CharField', 'TextField', 'JSONField') and f.name != 'review']
        self.assertNotIn('73', ' '.join(str(getattr(it, f)) for f in text_fields))
        self.assertEqual(it.review['answer'], '73')

    def test_right_answer_offers_why_and_auto_advances(self):
        self._serve(self._typed())
        html = self.client.post('/practice/subtract/check/', {'answer': '43', 'level': 'medium', 'lang': 'fr'}).content.decode()
        self.assertIn("Pourquoi c'est juste", html)
        self.assertIn("htmx.trigger(area, 'next-question'); }, 2500", html)

    def test_untagged_mc_distractor_gets_a_diagnosis(self):
        q = {'q_type': 'multiple_choice', 'prompt_fr': 'Calcule 58 − 15.', 'prompt_en': 'Calculate 58 − 15.',
             'explanation_fr': '58 − 15 = 43', 'explanation_en': '58 − 15 = 43',
             'choices': [{'label': '73', 'correct': False, 'error_type': 'distractor'},
                         {'label': '43', 'correct': True, 'error_type': ''}]}
        self._serve(q)
        html = self.client.post('/practice/subtract/check/', {'answer': '0', 'level': 'medium', 'lang': 'fr'}).content.decode()
        self.assertIn('58 + 15 = 73', html)
        self.assertEqual(ProblemInteraction.objects.get().error_type, 'used_addition')
