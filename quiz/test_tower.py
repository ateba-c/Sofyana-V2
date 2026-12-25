"""La Tour des Nombres (quiz/tower.py, quiz/tower_views.py)."""
import random

from django.contrib.auth.models import User
from django.test import TestCase

from . import tower
from .models import GameRun, ParentProfile, ProblemInteraction, Student


class TowerEngineTests(TestCase):
    def test_every_challenge_has_its_planted_solution(self):
        random.seed(11)
        for topic, *_ in tower.TOWER_SKILLS:
            for level in ('easy', 'medium', 'hard'):
                for _ in range(400):
                    c = tower.challenge(topic, level)
                    picks = [c['values'].index(v) for v in c['solution']]
                    self.assertEqual(tower.check(c, picks)[0], True)
                    self.assertEqual(len(set(c['labels'])), len(c['labels']))
                    if c['kind'] != 'chain':
                        self.assertNotIn(c['target'], c['values'])      # no one-block answer

    def test_any_valid_construction_counts(self):
        c = {'kind': 'sum', 'target': 24, 'values': [5, 8, 11, 12, 4], 'solution': [12, 8, 4]}
        self.assertEqual(tower.check(c, [3, 1, 4]), (True, 24, ''))
        self.assertEqual(tower.check(c, [0, 1, 2]), (True, 24, ''))     # 5 + 8 + 11, not the planted one
        self.assertEqual(tower.check(c, [3, 2]), (False, 23, 'too_small'))
        self.assertEqual(tower.check(c, [3, 2, 4]), (False, 27, 'too_big'))
        self.assertEqual(tower.check(c, [3])[2], 'too_few')
        self.assertEqual(tower.check(c, [3, 3])[2], 'invalid')
        self.assertEqual(tower.check(c, [9, 1])[2], 'invalid')

    def test_products_and_chains(self):
        p = {'kind': 'product', 'target': 36, 'values': [2, 3, 6, 9, 4], 'solution': [4, 9]}
        self.assertTrue(tower.check(p, [4, 3])[0])
        self.assertTrue(tower.check(p, [0, 1, 2])[0])                   # 2 × 3 × 6
        ch = {'kind': 'chain', 'target': 24, 'start': 4, 'values': [('×', 3), ('×', 2), ('−', 5), ('÷', 5)],
              'solution': [('×', 3), ('×', 2)]}
        self.assertTrue(tower.check(ch, [0, 1])[0])
        self.assertTrue(tower.check(ch, [1, 0])[0])                     # ×2 then ×3 works too
        self.assertEqual(tower.check(ch, [2, 3])[2], 'not_allowed')     # 4 − 5 < 0
        self.assertEqual(tower.check(ch, [3])[2], 'not_allowed')        # 4 ÷ 5 is not exact
        self.assertEqual(tower.expression(ch, [0, 1]), '4 → ×3 → 12 → ×2 → 24')

    def test_skills_by_grade(self):
        self.assertEqual([s[0] for s in tower.skills_for_grade(2)], ['add'])
        self.assertEqual(len(tower.skills_for_grade(6)), 3)


class TowerFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('builder', password='abcd')
        Student.objects.create(user=self.user, grade=5)
        self.client.login(username='builder', password='abcd')

    def _start(self, topic='add', level='easy', mode='challenge'):
        return self.client.post('/games/tower/start/', {'topic': topic, 'level': level, 'mode': mode}).json()

    def _floor(self, topic='add'):
        r = self.client.get('/games/tower/floor/', {'topic': topic, 'level': 'easy'})
        self.assertEqual(r.status_code, 200)
        return r.json()

    def _solution(self, f):
        c = self.client.session['tower_q'][f['id']]
        vals = [tuple(v) if isinstance(v, list) else v for v in c['values']]
        return ','.join(str(vals.index(tuple(v) if isinstance(v, list) else v)) for v in c['solution'])

    def _wrong(self, f):
        """Two blocks that do not reach the target."""
        c = self.client.session['tower_q'][f['id']]
        n = len(c['values'])
        for i in range(n):
            for j in range(n):
                if i != j:
                    ok, _v, reason = tower.check({**c, 'values': [tuple(v) if isinstance(v, list) else v for v in c['values']]}, [i, j])
                    if not ok and reason != 'not_allowed':
                        return f'{i},{j}'
        raise AssertionError('no wrong build')

    def test_pages(self):
        self.assertContains(self.client.get('/games/tower/?topic=add&level=easy&lang=fr'), 'La Tour des Nombres')
        self.assertEqual(self.client.get('/games/tower/?topic=nope').status_code, 404)
        hub = self.client.get('/games/?lang=fr')
        self.assertContains(hub, '/games/tower/?topic=g5-expression-for-story')
        self.assertContains(hub, 'Machine à calculer')

    def test_floor_never_sends_the_solution(self):
        self._start()
        f = self._floor()
        self.assertEqual(set(f), {'id', 'kind', 'target', 'start', 'labels', 'values', 'prompt', 'level', 'limit_reached'})

    def test_right_build_first_try(self):
        self._start()
        f = self._floor()
        r = self.client.post('/games/tower/check/', {'id': f['id'], 'picks': self._solution(f)}).json()
        self.assertTrue(r['correct'] and r['settled'] and r['first'])
        self.assertEqual(r['stars'], 1)
        p = ProblemInteraction.objects.get(user=self.user)
        self.assertEqual((p.topic, p.source, p.is_correct), ('add', 'game', True))
        run = GameRun.objects.get(user=self.user)
        self.assertEqual((run.game, run.answered, run.correct, run.stars), ('tower', 1, 1, 1))

    def test_one_miss_then_right_then_two_misses(self):
        self._start(level='medium')
        f = self._floor()
        r = self.client.post('/games/tower/check/', {'id': f['id'], 'picks': self._wrong(f)}).json()
        self.assertEqual((r['correct'], r['settled'], r['tries_left']), (False, False, 1))
        self.assertIn(r['reason'], ('too_big', 'too_small'))
        self.assertNotIn('solution', r)
        r = self.client.post('/games/tower/check/', {'id': f['id'], 'picks': self._solution(f)}).json()
        self.assertTrue(r['correct'] and r['settled'])
        self.assertFalse(r['first'])
        self.assertEqual(r['stars'], 1)                                 # medium first try would be 2
        f = self._floor()
        self.client.post('/games/tower/check/', {'id': f['id'], 'picks': self._wrong(f)})
        r = self.client.post('/games/tower/check/', {'id': f['id'], 'picks': self._wrong(f)}).json()
        self.assertEqual((r['correct'], r['settled'], r['stars']), (False, True, 0))
        self.assertTrue(r['solution'])
        self.assertEqual(ProblemInteraction.objects.filter(user=self.user).count(), 2)   # one per floor
        self.assertEqual(self.client.post('/games/tower/check/', {'id': f['id'], 'picks': '0,1'}).status_code, 404)

    def test_bad_picks_are_not_a_try(self):
        self._start()
        f = self._floor()
        self.assertEqual(self.client.post('/games/tower/check/', {'id': f['id'], 'picks': '0'}).status_code, 400)
        self.assertEqual(self.client.post('/games/tower/check/', {'id': f['id'], 'picks': 'a,b'}).status_code, 400)
        r = self.client.post('/games/tower/check/', {'id': f['id'], 'picks': self._solution(f)}).json()
        self.assertTrue(r['first'])

    def test_level_up_and_end(self):
        self._start()
        for k in range(5):
            f = self._floor()
            r = self.client.post('/games/tower/check/', {'id': f['id'], 'picks': self._solution(f)}).json()
        self.assertEqual((r.get('level_change'), r.get('level')), ('up', 'medium'))
        self.assertEqual(self._floor()['level'], 'medium')
        end = self.client.post('/games/tower/end/', {'outcome': 'hearts'}).json()
        self.assertEqual((end['score'], end['floors'], end['level']), (5, 5, 'medium'))
        self.assertTrue(end['new_best'])

    def test_explore_steps_down(self):
        self._start('g4-missing-factor', 'medium', 'explore')
        for _ in range(2):
            f = self._floor('g4-missing-factor')
            self.client.post('/games/tower/check/', {'id': f['id'], 'picks': self._wrong(f)})
            r = self.client.post('/games/tower/check/', {'id': f['id'], 'picks': self._wrong(f)}).json()
        self.assertEqual((r.get('level_change'), r.get('level')), ('down', 'easy'))

    def test_chain_floor(self):
        self._start('g5-expression-for-story', 'hard')
        f = self._floor('g5-expression-for-story')
        self.assertEqual(f['kind'], 'chain')
        self.assertIsNotNone(f['start'])
        r = self.client.post('/games/tower/check/', {'id': f['id'], 'picks': self._solution(f)}).json()
        self.assertTrue(r['correct'])
        self.assertIn('→', r['built'])

    def test_scorecard_names_the_game(self):
        self._start()
        f = self._floor()
        self.client.post('/games/tower/check/', {'id': f['id'], 'picks': self._solution(f)})
        self.client.post('/games/tower/end/', {'outcome': 'quit'})
        r = self.client.get('/progress/?tab=play&lang=fr')
        self.assertContains(r, 'Tour des Nombres')
        pu = User.objects.create_user('dad', password='abcd')
        ParentProfile.objects.create(user=pu).children.add(self.user)
        self.client.login(username='dad', password='abcd')
        self.assertContains(self.client.get('/parent/?lang=en'), 'Number Tower')
