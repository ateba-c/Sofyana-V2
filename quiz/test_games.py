"""Games (quiz/games.py, quiz/game_views.py) and the installable-app files (quiz/pwa.py)."""
import json
import os
import random
from unittest import mock

from django.contrib.auth.models import User
from django.test import TestCase

from . import games
from .models import ProblemInteraction, Student


def _child(name='kid'):
    u = User.objects.create_user(name, password='abcd')
    Student.objects.create(user=u, grade=4)
    return u


class DistractorTests(TestCase):
    def test_two_distinct_wrong_non_negative_answers(self):
        random.seed(3)
        for a, op, b, ans in [(7, '×', 8, 56), (0, '+', 1, 1), (1, '×', 1, 1), (9, '−', 9, 0), (56, '÷', 7, 8), (6, '+', 9, 15)]:
            for _ in range(30):
                d = games.distractors(a, op, b, ans)
                self.assertEqual(len(d), 2)
                self.assertEqual(len(set(d)), 2)
                self.assertNotIn(ans, d)
                self.assertTrue(all(x >= 0 for x in d))

    def test_every_game_skill_gives_three_choices_with_the_answer(self):
        for slug, *_ in games.GAME_SKILLS:
            for level in games.LEVELS:
                for _ in range(15):
                    raw, shown = games.question(slug, level)
                    answer = raw['correct_answers'][0]
                    self.assertEqual(len({str(c) for c in shown['choices']}), 3)
                    self.assertIn(answer, [str(c) for c in shown['choices']])
                    self.assertEqual(sum(c['correct'] for c in raw['choices']), 1)
                    if slug not in games.MENTAL:
                        self.assertTrue(raw['fact'])


class MentalMathTests(TestCase):
    """Multi-digit mental maths: right sizes, real slips, wrong answers that the units digit cannot rule out."""

    def test_sizes_and_carries(self):
        random.seed(5)
        for _ in range(300):
            a, op, b, ans, _s = games._add('medium')
            self.assertTrue(10 <= a <= 99 and 10 <= b <= 99 and ans == a + b and games._carry(a, b))
            a, op, b, ans, _s = games._add('hard')
            self.assertTrue(100 <= a <= 999 and ans < 1000)
            a, op, b, ans, _s = games._sub('hard')
            self.assertTrue(a % 10 < b % 10 and ans == a - b and ans >= 5)

    def test_wrong_answers_mostly_share_the_units_digit(self):
        random.seed(8)
        same = total = 0
        for topic in ('add', 'subtract'):
            for level in games.LEVELS:
                for _ in range(200):
                    raw, _shown = games.mental_question(topic, level, 'en')
                    ans = raw['correct_answers'][0]
                    for c in raw['choices']:
                        if not c['correct']:
                            total += 1
                            same += c['label'][-1] == ans[-1]
                            self.assertTrue(c['error_type'])
        self.assertGreater(same / total, 0.95)

    def test_slips_are_the_real_mistakes(self):
        self.assertEqual(games._no_carry_sum(47, 38), 75)
        self.assertEqual(games._small_from_large(72, 38), 46)

    def test_decimals_in_each_language(self):
        self.assertEqual(games._fmt(1310, 'decimal-add', 'fr'), '13,1')
        self.assertEqual(games._fmt(1305, 'decimal-add', 'en'), '13.05')
        self.assertEqual(games._fmt(1300, 'decimal-add', 'fr'), '13')
        raw, shown = games.question('decimal-add', 'medium', lang='fr')
        self.assertIn(',', shown['text'])

    def test_skills_by_grade(self):
        self.assertEqual(games.levels_for_grade(2), ['g1-add-facts', 'g1-sub-facts', 'add', 'subtract'])
        self.assertIn('decimal-add', games.levels_for_grade(6))
        self.assertNotIn('multiply', games.levels_for_grade(3))
        self.assertGreater(games.sink_seconds('add', 'hard'), games.sink_seconds('g1-add-facts', 'hard'))


class LeapFlowTests(TestCase):
    def setUp(self):
        self.user = _child()
        self.client.login(username='kid', password='abcd')

    def _batch(self, topic='g4-times-tables', level='easy'):
        r = self.client.get('/games/leap/batch/', {'topic': topic, 'level': level})
        self.assertEqual(r.status_code, 200)
        return r.json()['questions']

    def _right(self, qid):
        q = self.client.session['game_q'][qid]
        return next(c['label'] for c in q['choices'] if c['correct'])

    def test_pages_render(self):
        self.assertContains(self.client.get('/games/?lang=en'), 'Island Hop')
        self.assertContains(self.client.get('/games/?lang=fr'), 'Saute-Îles')
        r = self.client.get('/games/leap/', {'topic': 'g1-add-facts', 'level': 'medium'})
        self.assertContains(r, 'leap-config')
        self.assertEqual(self.client.get('/games/leap/', {'topic': 'nope'}).status_code, 404)

    def test_login_required(self):
        self.client.logout()
        self.assertEqual(self.client.get('/games/').status_code, 302)
        self.assertEqual(self.client.get('/games/leap/batch/', {'topic': 'g1-add-facts'}).status_code, 302)

    def test_batch_never_sends_the_answer(self):
        qs = self._batch()
        self.assertEqual(len(qs), games.BATCH)
        for q in qs:
            self.assertEqual(set(q), {'id', 'text', 'choices'})

    def test_right_pick_is_recorded_with_stars(self):
        q = self._batch(level='hard')[0]
        right = self._right(q['id'])
        r = self.client.post('/games/leap/answer/', {'id': q['id'], 'choice': right, 'ms': 2500}).json()
        self.assertTrue(r['correct'])
        self.assertEqual(r['stars'], 3)
        self.assertTrue(r['fact'].endswith(f'= {right}'))
        p = ProblemInteraction.objects.get(user=self.user)
        self.assertTrue(p.is_correct)
        self.assertEqual((p.topic, p.level, p.points_earned, p.time_taken_seconds), ('g4-times-tables', 'hard', 3, 2))
        self.assertTrue(p.item)
        self.assertEqual(p.review['q']['q_type'], 'multiple_choice')
        st = Student.objects.get(user=self.user)
        self.assertEqual(st.total_stars, 3)
        self.assertEqual(st.skill_ratings['g4-times-tables'], {'correct': 1, 'total': 1})

    def test_wrong_pick_and_timeout(self):
        q1, q2 = self._batch()[:2]
        right = self._right(q1['id'])
        wrong = next(str(c) for c in q1['choices'] if str(c) != right)
        r = self.client.post('/games/leap/answer/', {'id': q1['id'], 'choice': wrong, 'ms': 1000}).json()
        self.assertFalse(r['correct'])
        self.assertEqual(r['answer'], right)
        r = self.client.post('/games/leap/answer/', {'id': q2['id'], 'choice': '', 'ms': 'x'}).json()
        self.assertFalse(r['correct'])
        self.assertEqual(ProblemInteraction.objects.filter(user=self.user, is_correct=False).count(), 2)
        self.assertEqual(ProblemInteraction.objects.get(user=self.user, error_type='timeout').review['answer_index'], None)
        self.assertEqual(Student.objects.get(user=self.user).total_stars, 0)
        # a missed fact comes back in the summary
        s = self.client.get('/games/leap/summary/', {'topic': 'g4-times-tables'}).json()
        self.assertTrue(s['review'])

    def test_a_question_counts_once(self):
        q = self._batch()[0]
        right = self._right(q['id'])
        self.client.post('/games/leap/answer/', {'id': q['id'], 'choice': right})
        r = self.client.post('/games/leap/answer/', {'id': q['id'], 'choice': right})
        self.assertEqual(r.status_code, 404)
        self.assertEqual(ProblemInteraction.objects.count(), 1)

    def test_daily_limit_is_respected(self):
        with mock.patch('quiz.plans.questions_left', return_value=0):
            r = self.client.get('/games/leap/batch/', {'topic': 'g1-sub-facts'}).json()
        self.assertEqual(r, {'questions': [], 'limit_reached': True})


class GameRunTests(TestCase):
    """Runs are tracked (GameRun), answers tagged, the level adapts, and the scorecards show it all."""

    def setUp(self):
        self.user = _child('runner')
        self.client.login(username='runner', password='abcd')

    def _start(self, topic='add', level='easy', mode='challenge'):
        r = self.client.post('/games/leap/start/', {'topic': topic, 'level': level, 'mode': mode}).json()
        self.assertEqual((r['level'], r['mode']), (level, mode))
        return r

    def _play(self, n, right=True, ms=1000, topic='add'):
        out = []
        while len(out) < n:
            qs = self.client.get('/games/leap/batch/', {'topic': topic, 'level': 'easy'}).json()['questions']
            for q in qs:
                if len(out) >= n:
                    break
                store = self.client.session['game_q'][q['id']]
                pick = next(c['label'] for c in store['choices'] if c['correct'] == right)
                r = self.client.post('/games/leap/answer/', {'id': q['id'], 'choice': pick, 'ms': ms}).json()
                out.append(r)
                if r.get('level_change'):
                    break                           # the queue is stale after a level change, like the page
        return out

    def test_run_is_recorded_and_closed(self):
        from .models import GameRun
        self._start()
        self._play(3)
        run = GameRun.objects.get(user=self.user)
        self.assertEqual((run.answered, run.correct, run.stars, run.best_streak, run.topic), (3, 3, 3, 3, 'add'))
        self.assertEqual(ProblemInteraction.objects.filter(game_run=run, source='game').count(), 3)
        end = self.client.post('/games/leap/end/', {'outcome': 'hearts'}).json()
        self.assertEqual((end['score'], end['best_before'], end['new_best']), (3, 0, True))
        run.refresh_from_db()
        self.assertEqual(run.outcome, 'hearts')
        self.assertIsNotNone(run.ended_at)
        # the next run has a record to beat
        self._start()
        self._play(1)
        end = self.client.post('/games/leap/end/', {'outcome': 'bogus'}).json()
        self.assertEqual((end['best_before'], end['new_best']), (3, False))
        self.assertEqual(GameRun.objects.filter(user=self.user, outcome='quit').count(), 1)

    def test_wrong_pick_records_the_slip(self):
        self._start()
        self._play(1, right=False)
        p = ProblemInteraction.objects.get(user=self.user)
        self.assertIn(p.error_type, {'forgot_carry', 'extra_carry', 'off_by_one'})

    def test_level_goes_up_after_fast_right_answers_and_not_when_slow(self):
        from .models import GameRun
        self._start()
        slow = self._play(9, ms=14000)              # right but slow: no level change
        self.assertFalse(any(r.get('level_change') for r in slow))
        fast = self._play(8, ms=2000)
        self.assertEqual(fast[-1]['level_change'], 'up')
        self.assertEqual(fast[-1]['level'], 'medium')
        self.assertEqual(self.client.session['game_run']['level'], 'medium')
        self.assertEqual(GameRun.objects.get(user=self.user).level_end, 'medium')
        nxt = self.client.get('/games/leap/batch/', {'topic': 'add', 'level': 'easy'}).json()
        self.assertEqual(nxt['level'], 'medium')    # the run's level, whatever the page asks

    def test_mastering_hard_suggests_the_next_skill(self):
        self._start('g1-add-facts', 'hard')
        out = self._play(8, ms=1000, topic='g1-add-facts')
        self.assertTrue(out[-1].get('mastered'))
        end = self.client.post('/games/leap/end/', {'outcome': 'crossed'}).json()
        self.assertIn('topic=add', end['next']['url'])

    def test_explore_mode_steps_down_after_misses(self):
        self._start('add', 'medium', 'explore')
        out = self._play(3, right=False)
        self.assertEqual(out[-1].get('level_change'), 'down')
        self.assertEqual(out[-1]['level'], 'easy')

    def test_challenge_mode_never_steps_down(self):
        self._start('add', 'medium')
        out = self._play(4, right=False)
        self.assertFalse(any(r.get('level_change') for r in out))

    def test_scorecards_for_child_and_parent(self):
        from .models import ParentProfile
        self._start()
        self._play(4)
        self.client.post('/games/leap/end/', {'outcome': 'crossed'})
        r = self.client.get('/progress/?tab=play&lang=fr')
        self.assertContains(r, 'Jeux et missions')
        self.assertContains(r, 'Calcul mental : additions')
        hub = self.client.get('/games/?lang=fr')
        self.assertContains(hub, '🏆 4 ⭐')
        self.assertContains(hub, 'class="resume"')
        pu = User.objects.create_user('mum', password='abcd')
        ParentProfile.objects.create(user=pu).children.add(self.user)
        self.client.login(username='mum', password='abcd')
        r = self.client.get('/parent/?lang=en')
        self.assertContains(r, 'Games and missions')
        self.assertContains(r, 'Mental maths: addition')

    def test_hub_follows_the_grade(self):
        Student.objects.filter(user=self.user).update(grade=2)
        r = self.client.get('/games/?lang=en')
        self.assertContains(r, 'Mental maths: addition')
        self.assertNotContains(r, 'Mental maths: multiplication')


class PwaTests(TestCase):
    def test_manifest(self):
        r = self.client.get('/manifest.webmanifest?lang=fr')
        self.assertEqual(r['Content-Type'], 'application/manifest+json')
        m = json.loads(r.content)
        self.assertEqual(m['display'], 'standalone')
        self.assertEqual({i['sizes'] for i in m['icons']}, {'192x192', '512x512'})

    def test_service_worker_and_offline(self):
        r = self.client.get('/sw.js')
        self.assertEqual(r['Content-Type'], 'application/javascript')
        self.assertIn('/offline/', r.content.decode())
        self.assertContains(self.client.get('/offline/'), 'Sofyana')

    def test_assetlinks(self):
        self.assertEqual(self.client.get('/.well-known/assetlinks.json').json(), [])
        with mock.patch.dict(os.environ, {'SOFYANA_ANDROID_SHA256': 'AA:BB', 'SOFYANA_ANDROID_PACKAGE': 'app.x'}):
            d = self.client.get('/.well-known/assetlinks.json').json()
        self.assertEqual(d[0]['target'], {'namespace': 'android_app', 'package_name': 'app.x', 'sha256_cert_fingerprints': ['AA:BB']})
