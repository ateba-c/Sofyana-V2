"""
Time spent and the day review (Nov 2026):
- time counts the whole gap between answers of one sitting (reading the feedback included),
  not only each question's own timer; a long break starts a new sitting
- each answer keeps the question as shown and the answer given; the parent (own children only)
  and the child can open a day and see them again
"""
from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from . import activity
from .models import ParentProfile, ProblemInteraction, Student


def _at(base, *offsets):
    return [base + timedelta(seconds=o) for o in offsets]


class ActiveTimeTests(TestCase):
    def test_gap_between_answers_counts_but_not_a_break(self):
        t = _at(timezone.now(), 0, 40, 100, 1000, 1030)
        rows = list(zip(t, [10, 12, 15, 20, 8]))
        # 1st: own timer; 2nd, 3rd: the gaps; 4th after a 15-min break: own timer; 5th: the gap
        self.assertEqual(activity.active_seconds(rows), [10, 40, 60, 20, 30])

    def test_day_minutes_and_journal_use_the_gaps(self):
        kid = User.objects.create_user('kid', password='abcd')
        Student.objects.create(user=kid, grade=4)
        now = timezone.localtime()
        start = now.replace(hour=12, minute=0) if now.hour >= 13 else now.replace(hour=0, minute=30)
        for i, at in enumerate(_at(start, *range(0, 60 * 20, 60))):       # 20 answers, one a minute
            p = ProblemInteraction.objects.create(user=kid, topic='add', is_correct=i % 4 != 0, time_taken_seconds=10)
            ProblemInteraction.objects.filter(pk=p.pk).update(created_at=at)
        log = activity.daily_log(kid, 'en', lambda t, l: t)
        self.assertEqual(log[0]['total'], 20)
        self.assertEqual(log[0]['minutes'], round((10 + 19 * 60) / 60))   # 19, not 3 (20 × 10 s)


class DayReviewTests(TestCase):
    def setUp(self):
        self.parent_user = User.objects.create_user('dad', password='secret1')
        self.parent = ParentProfile.objects.create(user=self.parent_user)
        self.kid = User.objects.create_user('kid', password='abcd')
        Student.objects.create(user=self.kid, grade=4)
        self.parent.children.add(self.kid)

    def _practice(self, n=3):
        self.client.login(username='kid', password='abcd')
        for _ in range(n):
            self.client.get('/practice/g4-roman-to-arabic/next/?level=easy&lang=fr')
            q = self.client.session['pq_g4-roman-to-arabic']
            self.client.post('/practice/g4-roman-to-arabic/check/?lang=fr', {'level': 'easy', 'answer': '0'})
        return q

    def test_answer_keeps_the_question_and_the_answer(self):
        q = self._practice(1)
        p = ProblemInteraction.objects.get(user=self.kid)
        self.assertEqual(p.review['q']['prompt_fr'], q['prompt_fr'])
        self.assertEqual(p.review['answer'], '0')
        self.assertEqual(p.review['lang'], 'fr')
        self.assertNotIn('served_at', p.review['q'])

    def test_child_opens_a_day(self):
        q = self._practice(3)
        today = timezone.localdate().isoformat()
        r = self.client.get('/progress/?tab=session&lang=fr')
        self.assertContains(r, f'/progress/day/{today}/')
        r = self.client.get(f'/progress/day/{today}/?lang=fr')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context['detail']['total'], 3)
        pk = ProblemInteraction.objects.filter(user=self.kid).first().pk
        self.assertContains(self.client.get(f'/progress/answer/{pk}/?lang=fr'), 'Ta réponse')
        self.assertTrue(r.context['detail']['has_reviews'])
        self.assertContains(r, activity._preview(ProblemInteraction.objects.filter(user=self.kid).first().review)[:15])

    def test_parent_opens_own_child_day_only(self):
        self._practice(2)
        self.client.logout()
        self.client.login(username='dad', password='secret1')
        today = timezone.localdate().isoformat()
        r = self.client.get('/parent/?lang=fr')
        self.assertContains(r, f'/parent/child/{self.kid.pk}/day/{today}/')
        r = self.client.get(f'/parent/child/{self.kid.pk}/day/{today}/?lang=fr')
        self.assertEqual(r.context['detail']['total'], 2)
        pk = ProblemInteraction.objects.filter(user=self.kid).first().pk
        self.assertContains(self.client.get(f'/progress/answer/{pk}/?lang=fr'), 'Réponse de kid')
        # another parent cannot open this child's day
        other = User.objects.create_user('other', password='secret2')
        ParentProfile.objects.create(user=other)
        self.client.logout()
        self.client.login(username='other', password='secret2')
        self.assertEqual(self.client.get(f'/parent/child/{self.kid.pk}/day/{today}/').status_code, 404)
        self.assertEqual(self.client.get(f'/parent/child/{self.kid.pk}/day/not-a-date/').status_code, 404)
        self.assertEqual(self.client.get(f'/progress/answer/{pk}/').status_code, 404)

    def test_old_answers_without_a_saved_question_still_list(self):
        ProblemInteraction.objects.create(user=self.kid, topic='add', is_correct=False, time_taken_seconds=5)
        self.client.login(username='kid', password='abcd')
        r = self.client.get(f'/progress/day/{timezone.localdate().isoformat()}/?lang=en')
        self.assertContains(r, 'Question not saved')
