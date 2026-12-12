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
                    answer = int(raw['correct_answers'][0])
                    self.assertEqual(len(set(shown['choices'])), 3)
                    self.assertIn(answer, shown['choices'])
                    self.assertEqual(sum(c['correct'] for c in raw['choices']), 1)
                    self.assertTrue(raw['fact'])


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
