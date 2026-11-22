"""
Competitions (Nov 2026): see quiz/competitions.py.
"""
import datetime
from collections import Counter
from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from . import competitions as cmp
from .models import Competition, CompetitionEntry, ParentProfile, ProblemInteraction, Student


def _open_comp(**kw):
    return Competition.objects.create(date=timezone.localdate(), opens_at_time=datetime.time(0, 0),
                                      closes_at_time=datetime.time(23, 59, 59), **kw)


def _kid(name, grade=4):
    u = User.objects.create_user(name, password='abcd', first_name='Realfirst', last_name='Reallast')
    Student.objects.create(user=u, grade=grade)
    return u


class BlueprintTests(TestCase):
    def test_paper_mixes_levels_and_gets_harder(self):
        comp = _open_comp()
        bp = cmp.blueprint(comp, 4)
        self.assertEqual(len(bp), 40)
        kinds = Counter(s['kind'] for s in bp)
        self.assertEqual(kinds, {'easy': 12, 'medium': 12, 'hard': 10, 'problem': 6})
        first, last = bp[:10], bp[-10:]
        rank = lambda part: sum(cmp.LEVEL_RANK[s['kind']] for s in part)
        self.assertLess(rank(first), rank(last))
        self.assertEqual(sum(s['points'] for s in bp), cmp.max_score(comp, 4))
        # stored once: the same paper for the next child
        comp.refresh_from_db()
        self.assertEqual(cmp.blueprint(comp, 4), bp)

    def test_same_paper_different_numbers(self):
        comp = _open_comp()
        a, b = _kid('ana'), _kid('ben')
        ea, eb = cmp.start(comp, a, 4), cmp.start(comp, b, 4)
        differ = 0
        for slot in range(len(cmp.blueprint(comp, 4))):
            qa, qb = cmp.draw(ea, slot, 'fr'), cmp.draw(eb, slot, 'fr')
            self.assertEqual(qa['topic'], qb['topic'])
            self.assertEqual(qa['points'], qb['points'])
            self.assertNotIn('hint_fr', qa)
            differ += qa['prompt_fr'] != qb['prompt_fr'] or qa.get('choices') != qb.get('choices')
            # the same child gets the same question again (reload)
            self.assertEqual(cmp.draw(ea, slot, 'fr')['prompt_fr'], qa['prompt_fr'])
        self.assertGreater(differ, 30)


class SittingTests(TestCase):
    def setUp(self):
        self.comp = _open_comp()
        self.kid = _kid('kid')
        self.client.login(username='kid', password='abcd')

    def test_cannot_start_outside_hours(self):
        late = Competition.objects.create(date=timezone.localdate() - timedelta(days=1))
        with self.assertRaises(cmp.Closed):
            cmp.start(late, self.kid, 4)
        soon = Competition.objects.create(date=timezone.localdate() + timedelta(days=3))
        with self.assertRaises(cmp.Closed):
            cmp.start(soon, self.kid, 4)

    def test_deadline_is_one_hour_but_not_past_closing(self):
        e = cmp.start(self.comp, self.kid, 4)
        self.assertLessEqual(e.deadline, timezone.now() + timedelta(minutes=60, seconds=5))
        self.assertLessEqual(e.deadline, self.comp.closes_at)

    def test_flow_scores_and_ignores_double_posts(self):
        r = self.client.post(f'/competitions/{self.comp.pk}/start/')
        self.assertRedirects(r, f'/competitions/{self.comp.pk}/play/?lang=fr', fetch_redirect_response=False)
        self.assertEqual(self.client.get(f'/competitions/{self.comp.pk}/play/').status_code, 200)
        entry = CompetitionEntry.objects.get(user=self.kid)
        expected = 0
        for i in range(3):
            r = self.client.get(f'/competitions/{self.comp.pk}/question/?lang=fr')
            self.assertContains(r, f'Question {i + 1} / 40')
            q = self.client.session[f'cq_{entry.pk}']
            answer = q['correct_answers'][0] if q['q_type'] == 'text_input' else (
                str(next(k for k, c in enumerate(q['choices']) if c['correct'])) if q['q_type'] == 'multiple_choice' else 'x')
            self.client.post(f'/competitions/{self.comp.pk}/answer/', {'answer': answer, 'lang': 'fr', 'slot': str(i)})
            if q['q_type'] in ('text_input', 'multiple_choice'):
                expected += q['points']
            # posting again for the same question changes nothing
            self.client.post(f'/competitions/{self.comp.pk}/answer/', {'answer': answer, 'lang': 'fr', 'slot': str(i)})
        entry.refresh_from_db()
        self.assertEqual(entry.next_slot, 3)
        self.assertEqual(ProblemInteraction.objects.filter(entry=entry).count(), 3)
        self.assertGreaterEqual(entry.score, expected)
        self.assertEqual(self.kid.student.__class__.objects.get(user=self.kid).total_stars, entry.score)
        # skip
        self.client.get(f'/competitions/{self.comp.pk}/question/?lang=fr')
        self.client.post(f'/competitions/{self.comp.pk}/answer/', {'skip': '1', 'lang': 'fr', 'slot': '3'})
        entry.refresh_from_db()
        self.assertEqual(entry.next_slot, 4)
        self.assertFalse(ProblemInteraction.objects.get(entry=entry, slot=3).is_correct)

    def test_time_up_ends_the_sitting(self):
        entry = cmp.start(self.comp, self.kid, 4)
        CompetitionEntry.objects.filter(pk=entry.pk).update(deadline=timezone.now() - timedelta(seconds=1))
        r = self.client.get(f'/competitions/{self.comp.pk}/question/?lang=fr')
        self.assertContains(r, 'Le temps est écoulé')
        entry.refresh_from_db()
        self.assertIsNotNone(entry.finished_at)
        r = self.client.post(f'/competitions/{self.comp.pk}/answer/', {'answer': '1', 'lang': 'fr', 'slot': '0'})
        self.assertEqual(ProblemInteraction.objects.filter(entry=entry).count(), 0)

    def test_one_entry_per_child(self):
        e1 = cmp.start(self.comp, self.kid, 4)
        e2 = cmp.start(self.comp, self.kid, 5)
        self.assertEqual(e1.pk, e2.pk)
        self.assertEqual(e2.grade, 4)


class LeaderboardTests(TestCase):
    def setUp(self):
        self.comp = _open_comp()
        self.kids = [_kid(n) for n in ('alpha', 'bravo', 'charlie')]
        now = timezone.now()
        for kid, score, secs in zip(self.kids, (10, 10, 25), (600, 300, 900)):
            e = cmp.start(self.comp, kid, 4)
            CompetitionEntry.objects.filter(pk=e.pk).update(score=score, next_slot=5, started_at=now,
                                                            last_answer_at=now + timedelta(seconds=secs))

    def test_rank_by_score_then_time_and_disqualified_hidden(self):
        self.assertEqual([r['username'] for r in cmp.leaderboard(self.comp, 4)], ['charlie', 'bravo', 'alpha'])
        CompetitionEntry.objects.filter(user__username='charlie').update(disqualified=True)
        self.assertEqual([r['username'] for r in cmp.leaderboard(self.comp, 4)], ['bravo', 'alpha'])

    def test_pages_are_public_and_show_pseudos_only(self):
        for url in ('/competitions/?lang=fr', f'/competitions/{self.comp.pk}/?lang=fr'):
            r = self.client.get(url)
            self.assertContains(r, 'charlie')
            self.assertNotContains(r, 'Realfirst')
            self.assertNotContains(r, 'Reallast')

    def test_banner_on_child_home(self):
        self.client.login(username='alpha', password='abcd')
        self.assertContains(self.client.get('/?lang=fr'), f'/competitions/{self.comp.pk}/')

    def test_free_month_for_the_winners_once_closed(self):
        self.assertEqual(cmp.give_rewards(self.comp), [])            # still open: nothing
        Competition.objects.filter(pk=self.comp.pk).update(date=timezone.localdate() - timedelta(days=1), winners=2)
        self.comp.refresh_from_db()
        CompetitionEntry.objects.filter(user__username='charlie').update(disqualified=True)
        self.assertEqual(sorted(cmp.give_rewards(self.comp)), ['alpha', 'bravo'])
        bravo = Student.objects.get(user__username='bravo')
        self.assertEqual(bravo.free_until, timezone.localdate() + timedelta(days=29))
        self.assertIsNone(Student.objects.get(user__username='charlie').free_until)
        self.assertEqual(cmp.give_rewards(self.comp), [])            # again: no double month
        r = self.client.get(f'/competitions/{self.comp.pk}/?lang=fr')
        self.assertContains(r, '1 mois gratuit')
        self.assertNotContains(r, ' $')


class CorrectionsTests(TestCase):
    def test_corrections_only_after_closing(self):
        comp = _open_comp()
        kid = _kid('kid')
        self.client.login(username='kid', password='abcd')
        self.client.post(f'/competitions/{comp.pk}/start/')
        self.client.get(f'/competitions/{comp.pk}/question/?lang=fr')
        self.client.post(f'/competitions/{comp.pk}/answer/', {'answer': '1', 'lang': 'fr', 'slot': '0'})
        p = ProblemInteraction.objects.get(user=kid)
        self.assertEqual(self.client.get(f'/progress/answer/{p.pk}/').status_code, 404)
        self.assertEqual(self.client.get(f'/competitions/{comp.pk}/review/').status_code, 302)
        day = self.client.get(f'/progress/day/{timezone.localdate().isoformat()}/?lang=fr')
        self.assertNotContains(day, f'/progress/answer/{p.pk}/')
        # closed: everything opens
        Competition.objects.filter(pk=comp.pk).update(date=timezone.localdate() - timedelta(days=1))
        self.assertEqual(self.client.get(f'/progress/answer/{p.pk}/').status_code, 200)
        self.assertContains(self.client.get(f'/competitions/{comp.pk}/review/?lang=fr'), 'Mes corrections')


class MalformedAnswerTests(TestCase):
    def test_a_matching_question_answered_with_a_number_is_just_wrong(self):
        from .views import _check_practice
        q = {'q_type': 'mix_match', 'pairs': [{'left': 'a', 'right': 'b'}]}
        self.assertFalse(_check_practice(q, '1'))
        self.assertTrue(_check_practice(q, '{"a": "b"}'))


class SignupTests(TestCase):
    def setUp(self):
        self.comp = Competition.objects.create(date=timezone.localdate() + timedelta(days=3))
        self.kid = _kid('kid')

    def test_child_signs_up_before_the_day(self):
        self.client.login(username='kid', password='abcd')
        self.assertContains(self.client.get(f'/competitions/{self.comp.pk}/?lang=fr'), "Je m'inscris")
        self.client.post(f'/competitions/{self.comp.pk}/signup/?lang=fr')
        self.assertEqual(cmp.signup_count(self.comp), 1)
        r = self.client.get(f'/competitions/{self.comp.pk}/?lang=fr')
        self.assertContains(r, 'Tu es inscrit')
        self.assertContains(r, '1 inscrit')

    def test_visitor_creates_an_account_and_comes_back(self):
        r = self.client.get(f'/competitions/{self.comp.pk}/?lang=fr')
        self.assertContains(r, f'next=/competitions/{self.comp.pk}/')
        r = self.client.post(f'/register/?lang=fr&next=/competitions/{self.comp.pk}/',
                             {'username': 'newkid', 'password1': 'Xyzzy-12345', 'password2': 'Xyzzy-12345', 'grade': '4',
                              'next': f'/competitions/{self.comp.pk}/'})
        self.assertRedirects(r, f'/competitions/{self.comp.pk}/', fetch_redirect_response=False)
        r = self.client.post(f'/register/', {'username': 'other', 'password1': 'Xyzzy-12345', 'password2': 'Xyzzy-12345',
                                             'grade': '4', 'next': 'https://evil.example/'})
        self.assertRedirects(r, '/', fetch_redirect_response=False)

    def test_starting_signs_up_too(self):
        comp = _open_comp()
        cmp.start(comp, self.kid, 4)
        self.assertEqual(cmp.signup_count(comp), 1)


class WeekendTests(TestCase):
    def test_a_two_day_competition_stays_open_on_the_second_day(self):
        comp = Competition.objects.create(date=timezone.localdate() - timedelta(days=1), days=2,
                                          closes_at_time=datetime.time(23, 59, 59))
        self.assertEqual(comp.status(), 'open')
        self.assertEqual(cmp.current(), comp)
        e = cmp.start(comp, _kid('kid'), 4)
        self.assertLessEqual(e.deadline, comp.closes_at)

    def test_admin_repeats_a_competition_on_the_next_weekends(self):
        from django.contrib.admin.sites import site
        from django.test import RequestFactory
        from django.contrib.messages.storage.fallback import FallbackStorage
        saturday = datetime.date(2026, 11, 28)
        comp = Competition.objects.create(date=saturday, days=2, winners=5)
        req = RequestFactory().post('/')
        req.session, req._messages = {}, None
        req._messages = FallbackStorage(req)
        site._registry[Competition].repeat_weekends(req, Competition.objects.filter(pk=comp.pk))
        dates = list(Competition.objects.exclude(pk=comp.pk).order_by('date').values_list('date', flat=True))
        self.assertEqual(dates, [saturday + timedelta(days=7 * i) for i in range(1, 5)])
        self.assertTrue(all(c.days == 2 for c in Competition.objects.all()))


class DailyLimitTests(TestCase):
    """Free tier: off by default; with a limit, practice stops after N answers a day."""
    def setUp(self):
        self.kid = _kid('kid')
        self.client.login(username='kid', password='abcd')
        from .generators import GENERATORS
        self.topic = next(iter(GENERATORS))

    def _answer(self, n):
        for _ in range(n):
            ProblemInteraction.objects.create(user=self.kid, topic=self.topic, level='easy', is_correct=True)

    def test_no_limit_by_default(self):
        from . import plans
        self._answer(50)
        self.assertIsNone(plans.questions_left(self.kid))

    def test_limit_counts_practice_not_competitions(self):
        from django.test import override_settings
        from . import plans
        with override_settings(FREE_DAILY_QUESTIONS=5):
            self._answer(4)
            comp = _open_comp()
            e = cmp.start(comp, self.kid, 4)
            ProblemInteraction.objects.create(user=self.kid, topic=self.topic, level='easy', is_correct=True, entry=e, slot=0)
            self.assertEqual(plans.questions_left(self.kid), 1)
            self._answer(1)
            self.assertEqual(plans.questions_left(self.kid), 0)
            r = self.client.get(f'/practice/{self.topic}/next/?lang=fr')
            self.assertContains(r, 'tes 5 questions du jour')
            # a free month lifts the limit
            plans.give_free_month(self.kid.student)
            self.assertIsNone(plans.questions_left(self.kid))

    def test_free_month_extends_a_running_one(self):
        from . import plans
        st = self.kid.student
        first = plans.give_free_month(st)
        self.assertEqual(plans.give_free_month(st), first + timedelta(days=30))
