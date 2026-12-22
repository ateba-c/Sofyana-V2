"""Missions — the Problem Solver (docs/problem-solver/UPGRADE.md): engine, checks, pages, recording."""
import json
import random
from unittest import mock

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase

from . import applications
from .applications import checks, engine, missions
from .models import ProblemInteraction, Student

M4, M6 = 'm4-class-trip', 'm6-fundraiser'


def _t(tid):
    applications.reload()
    return applications.templates()[tid]


def _all_missions():
    return [t for t in applications.templates().values() if t.is_mission]


class MissionTemplateTests(SimpleTestCase):
    def test_every_mission_passes_the_checks(self):
        applications.reload()
        for t in _all_missions():
            errors = [f for f in checks.check(t, 120) if f['level'] == 'error']
            self.assertEqual(errors, [], t.id)

    def test_build_is_consistent(self):
        random.seed(3)
        for t in _all_missions():
            for _ in range(20):
                q = missions.build(t)
                self.assertEqual(q['q_type'], 'mission')
                self.assertTrue(3 <= len(q['checkpoints']) <= 5)
                for c in q['checkpoints']:
                    for lang in ('fr', 'en'):
                        self.assertTrue(c[f'ask_{lang}'].endswith('?'))
                        self.assertTrue(c[f'explain_{lang}'])
                    if c['type'] == 'number':
                        self.assertTrue(missions.grade(c, c['correct_answers'][0])[0])
                        for m in c['misconceptions']:
                            ok, diag = missions.grade(c, m['value'])
                            self.assertFalse(ok)
                            self.assertEqual(diag['error_type'], m['error_type'])
                    else:
                        right = [i for i, o in enumerate(c['choices']) if o['correct']]
                        self.assertEqual(len(right), 1)
                        self.assertTrue(missions.grade(c, right[0])[0])
                # story tokens rebuild the story
                text = ''.join(p['t'] for p in q['story_parts_fr'])
                self.assertEqual(text, q['prompt_fr'].replace('**', ''))

    def test_public_payload_never_has_the_answers(self):
        random.seed(5)
        for t in _all_missions():
            q = missions.build(t)
            blob = json.dumps(missions.public(q, 'fr'), ensure_ascii=False)
            self.assertNotIn('correct', blob)
            self.assertNotIn('misconceptions', blob)
            self.assertNotIn('explain', blob)

    def test_needed_numbers_come_from_the_solution(self):
        needed, extra = missions.needed_numbers(_t(M4))
        self.assertEqual(needed, ['budget', 'bus', 'kids', 'price'])
        self.assertEqual(extra, [])


class MissionCheckRuleTests(SimpleTestCase):
    def _mut(self, fn):
        data = json.loads(json.dumps(_t(M4).data))
        fn(data)
        return {f['rule'] for f in checks.static_check(engine.Template(data)) if f['level'] == 'error'}

    def test_hidden_data_is_refused(self):
        def drop_bus(d):
            d['story']['fr'] = d['story']['fr'].replace('{bus:$}', 'un prix')
            d['story']['en'] = d['story']['en'].replace('{bus:$}', 'a price')
        self.assertIn('hidden-data', self._mut(drop_bus))

    def test_a_declared_fact_may_stay_implicit(self):
        def with_fact(d):
            d['facts'] = ['days_per_week']
            d['let']['tix'] = 'kids * price * days_per_week'
        self.assertNotIn('hidden-data', self._mut(with_fact))

    def test_unknown_fact_and_skill(self):
        def bad(d):
            d['facts'] = ['legs_per_spider']
            d['checkpoints'][0]['skill'] = 'g4-nope'
        rules = self._mut(bad)
        self.assertIn('facts', rules)
        self.assertIn('skills', rules)

    def test_extra_number_must_be_declared(self):
        def extra(d):
            d['params']['hours'] = [2, 5]
            d['story']['fr'] += ' La visite dure {hours} heures.'
            d['story']['en'] += ' The visit lasts {hours} hours.'
        self.assertIn('unused-data', self._mut(extra))

        def declared(d):
            extra(d)
            d['unused'] = ['hours']
        self.assertNotIn('unused-data', self._mut(declared))

    def test_answer_shown_before_its_step_is_a_leak(self):
        def leak(d):
            d['checkpoints'][0]['ask']['fr'] = 'Les billets coûtent-ils {tix:$} ?'
            d['checkpoints'][0]['ask']['en'] = 'Do the tickets cost {tix:$}?'
        self.assertIn('leak', self._mut(leak))


def _live_all():
    # the page tests play the two reference missions (other missions may share their concept pages)
    return frozenset(t.id for t in applications.templates().values() if not t.is_mission or t.id in (M4, M6))


@mock.patch('quiz.applications.live_ids', _live_all)
class MissionPageTests(TestCase):
    def setUp(self):
        applications.reload()
        self.user = User.objects.create_user('kid', password='pw-123456')
        Student.objects.create(user=self.user, grade=4)
        self.client.login(username='kid', password='pw-123456')

    def _start(self, topic='g4-times-tables'):
        r = self.client.get(f'/mission/{topic}/?lang=fr&new=1')
        self.assertEqual(r.status_code, 200)
        return r, self.client.session['mission']

    def _post(self, url, data):
        return self.client.post(url, json.dumps(data), content_type='application/json').json()

    def test_page_sends_no_answers(self):
        r, state = self._start()
        cfg = r.context['config']
        self.assertNotIn('correct', json.dumps(cfg))
        self.assertEqual(len(cfg['checkpoints']), len(state['q']['checkpoints']))

    def test_full_mission_right_first_time(self):
        _, state = self._start()
        q = state['q']
        out = None
        for i, c in enumerate(q['checkpoints']):
            ans = c['correct_answers'][0] if c['type'] == 'number' else next(
                k for k, o in enumerate(c['choices']) if o['correct'])
            out = self._post('/mission/answer/', {'n': i, 'answer': ans})
            self.assertTrue(out['correct'] and out['settled'])
        s = out['summary']
        self.assertTrue(s['solved'] and s['perfect'])
        self.assertEqual(s['stars'], len(q['checkpoints']) + 2)
        pi = ProblemInteraction.objects.get(user=self.user)
        self.assertEqual((pi.level, pi.topic, pi.item, pi.is_correct), ('mission', 'g4-times-tables', M4, True))
        self.assertEqual(len(pi.review['answer_data']), len(q['checkpoints']))
        ratings = Student.objects.get(user=self.user).skill_ratings
        self.assertEqual(ratings['g4-compare']['correct'], ratings['g4-compare']['total'])
        # a finished mission cannot be answered again
        r = self.client.post('/mission/answer/', json.dumps({'n': 0, 'answer': '1'}), content_type='application/json')
        self.assertEqual(r.status_code, 409)

    def test_two_misses_show_the_answer_and_go_on(self):
        _, state = self._start()
        c = state['q']['checkpoints'][0]
        m = c['misconceptions'][0]['value']
        first = self._post('/mission/answer/', {'n': 0, 'answer': m})
        self.assertFalse(first['correct'] or first['settled'])
        self.assertTrue(first['feedback'])
        self.assertEqual(first['tries_left'], 1)
        second = self._post('/mission/answer/', {'n': 0, 'answer': '999999'})
        self.assertTrue(second['settled'])
        self.assertEqual(second['result'], 'shown')
        self.assertIn(c['value_fr'].split(',')[0], second['value'])
        self.assertEqual(self.client.session['mission']['i'], 1)
        # answering a step out of order is refused
        r = self.client.post('/mission/answer/', json.dumps({'n': 0, 'answer': '1'}), content_type='application/json')
        self.assertEqual(r.status_code, 409)

    def test_guide_steps(self):
        _, state = self._start()
        q = state['q']
        right = next(i for i, o in enumerate(q['looking_for']) if o['correct'])
        self.assertTrue(self._post('/mission/guide/', {'step': 'looking', 'answer': right})['correct'])
        r = self._post('/mission/guide/', {'step': 'needed', 'picked': ['kids', 'price']})
        self.assertFalse(r['correct'])
        self.assertEqual(r['missing'], ['budget', 'bus'])
        self.assertTrue(self.client.session['mission']['guided'])

    def test_reload_resumes_the_same_mission(self):
        _, state = self._start()
        c = state['q']['checkpoints'][0]
        self._post('/mission/answer/', {'n': 0, 'answer': c['correct_answers'][0]})
        r = self.client.get('/mission/g4-times-tables/?lang=fr')
        self.assertEqual(r.context['config']['current'], 1)
        self.assertEqual(r.context['config']['progress'][0]['result'], 'first')

    def test_hub_and_pill(self):
        r = self.client.get('/missions/?lang=fr')
        self.assertContains(r, 'Mission surprise')
        self.assertContains(r, '/mission/g4-times-tables/')
        r = self.client.get('/practice/g4-times-tables/?lang=fr')
        self.assertContains(r, '🧭 Mission')
        r = self.client.get('/practice/missions-g4/?lang=fr')
        self.assertEqual(r.status_code, 302)
        self.assertIn('/missions/', r['Location'])

    def test_mixed_mission_and_day_review(self):
        self._start('missions-g4')
        state = self.client.session['mission']
        for i, c in enumerate(state['q']['checkpoints']):
            self._post('/mission/answer/', {'n': i, 'answer': '0'})
            if not self.client.session['mission']['done'] and self.client.session['mission']['i'] == i:
                self._post('/mission/answer/', {'n': i, 'answer': '0'})
        pi = ProblemInteraction.objects.get(user=self.user)
        self.assertEqual(pi.topic, 'missions-g4')
        self.assertFalse(pi.is_correct)
        from django.template.loader import render_to_string
        html = render_to_string('partials/answer_review.html', {'r': pi.review, 'is_correct': pi.is_correct})
        self.assertIn('🎯', html)


class MissionNotLiveTests(TestCase):
    def test_nothing_live_means_locked(self):
        applications.reload()
        u = User.objects.create_user('kid2', password='pw-123456')
        Student.objects.create(user=u, grade=4)
        self.client.login(username='kid2', password='pw-123456')
        with mock.patch('quiz.applications.live_ids', lambda: frozenset()):
            self.assertEqual(self.client.get('/mission/g4-times-tables/?lang=fr').status_code, 403)
            self.assertContains(self.client.get('/missions/?lang=fr'), 'arrivent bientôt')


class BlindCompareTests(SimpleTestCase):
    def test_every_checkpoint_is_compared(self):
        from qastudio.management.commands.apps_blind_apply import compare_mission
        random.seed(11)
        q = missions.build(_t(M4))
        key = [c['correct_answers'][0] if c['type'] == 'number' else
               str(next(i for i, o in enumerate(c['choices']) if o['correct']) + 1) for c in q['checkpoints']]
        self.assertEqual(compare_mission(q, {'answers': key})['status'], 'match')
        wrong = list(key)
        wrong[1] = '1'
        self.assertEqual(compare_mission(q, {'answers': wrong})['status'], 'mismatch')
        self.assertEqual(compare_mission(q, {'answers': key[:2]})['status'], 'unsure')


class EngineFixTests(SimpleTestCase):
    def test_round_is_school_rounding(self):
        from fractions import Fraction
        from .applications import expr
        self.assertEqual(expr.evaluate('round(25 / 10) * 10', {}), 30)
        self.assertEqual(expr.evaluate('round(165 / 10) * 10', {}), 170)
        self.assertEqual(expr.evaluate('round(x, 1)', {'x': Fraction('2.25')}), Fraction('2.3'))
        self.assertEqual(expr.evaluate('round(0 - x)', {'x': Fraction('2.5')}), -3)

    def test_no_elision_before_y(self):
        self.assertEqual(engine.elide('le vélo de Yara et celui de Emma', ['Yara', 'Emma']),
                         'le vélo de Yara et celui d’Emma')


@mock.patch('quiz.applications.live_ids', _live_all)
class HomeCardTests(TestCase):
    def test_home_shows_missions_for_the_childs_grade(self):
        applications.reload()
        u = User.objects.create_user('kid6', password='pw-123456')
        Student.objects.create(user=u, grade=6)
        self.client.login(username='kid6', password='pw-123456')
        r = self.client.get('/?lang=fr')
        self.assertContains(r, '/missions/?lang=fr&grade=6')


class ClockTimeTests(SimpleTestCase):
    """Times of day are minutes after midnight; durations are minutes."""

    def test_formats(self):
        self.assertEqual(engine.fmt_clock(825, 'fr'), '13 h 45')
        self.assertEqual(engine.fmt_clock(480, 'fr'), '8 h')
        self.assertEqual(engine.fmt_clock(825, 'en'), '1:45 p.m.')
        self.assertEqual(engine.fmt_clock(720, 'en'), '12:00 p.m.')
        self.assertEqual(engine.fmt_clock(5, 'en'), '12:05 a.m.')
        self.assertEqual(engine.fmt_duration(85), '1 h 25 min')
        self.assertEqual(engine.fmt_duration(45), '45 min')
        self.assertEqual(engine.fmt_duration(120), '2 h')

    def test_time_param(self):
        random.seed(3)
        for _ in range(50):
            v = engine.draw_param({'time': ['8:00', '10:30'], 'step': 5})
            self.assertTrue(480 <= v <= 630 and v % 5 == 0)

    def _cp(self, kind, v):
        from fractions import Fraction
        _, answers = engine.answer_strings(None, Fraction(v), kind)
        return {'type': 'number', 'answer_type': kind, 'correct_answers': answers}

    def test_grade_clock(self):
        cp = self._cp('clock_time', 825)
        for ok in ('13:45', '13 h 45', '13h45', '1:45 pm', '1:45 p.m.', '1 h 45', '1:45'):
            self.assertTrue(missions.grade(cp, ok)[0], ok)
        for bad in ('1:45 am', '13:40', '12:45', '825'):
            self.assertFalse(missions.grade(cp, bad)[0], bad)
        morning = self._cp('clock_time', 480)
        self.assertTrue(missions.grade(morning, '8 h')[0])
        self.assertFalse(missions.grade(morning, '8:00 pm')[0])
        self.assertFalse(missions.grade(morning, '20:00')[0])

    def test_grade_duration(self):
        cp = self._cp('duration', 85)
        for ok in ('85', '85 min', '1 h 25 min', '1h25', '1:25'):
            self.assertTrue(missions.grade(cp, ok)[0], ok)
        self.assertFalse(missions.grade(cp, '80 min')[0])

    def test_swim_mission(self):
        t = engine.load_dir()['m4-swim-lesson']
        self.assertEqual([f for f in checks.check(t, n=60) if f['level'] == 'error'], [])
        random.seed(5)
        q = missions.build(t)
        away = q['checkpoints'][-1]
        self.assertEqual(away['answer_type'], 'duration')
        self.assertEqual(q['answer_type'], 'duration')
        pub = missions.public(q, 'fr')
        self.assertEqual(pub['checkpoints'][0]['placeholder'], '16 h 05')
        self.assertNotIn('correct_answers', json.dumps(pub))
        # the "an hour is 100 minutes" subtraction is diagnosed when it differs from the answer
        cp = q['checkpoints'][-1]
        for m in cp['misconceptions']:
            self.assertEqual(missions.grade(cp, m['value'])[1]['error_type'], m['error_type'])


class ClockSentenceEndTests(SimpleTestCase):
    def test_no_double_period(self):
        t = engine.Template({'id': 'x', 'params': {'t': {'time': ['16:00', '16:00']}}, 'answer': {'value': 't'},
                             'story': {'en': 'It ends at {t}.', 'fr': 'Ça finit à {t}.'}})
        d = engine.draw(t)
        self.assertEqual(engine.Renderer(d, 'en').render('It ends at {t}.', bold=True), 'It ends at **4:00 p.m.**')
        self.assertEqual(engine.Renderer(d, 'en').render('It ends at {t}.'), 'It ends at 4:00 p.m.')
        marked = engine.Renderer(d, 'en', mark=True).render('It ends at {t}.', bold=True)
        self.assertTrue(marked.endswith('p.m.\x03'))


R3 = 'm4-r3-bakery'


class RuleOfThreeEngineTests(SimpleTestCase):
    """« Unit bridges » (2026-12): hint2, step-by-step guide sub-steps, method, track, fractions."""

    def test_build_carries_help_ladder(self):
        random.seed(5)
        q = missions.build(_t(R3))
        self.assertEqual(q['track'], 'rule3')
        self.assertIn('[[', q['method_fr'])
        last = q['checkpoints'][-1]
        self.assertEqual(len(last['guide']), 1)
        g = last['guide'][0]
        self.assertEqual((g['type'], g['k']), ('number', 0))
        self.assertTrue(g['correct_answers'] and g['value_fr'] and g['explain_en'])
        self.assertTrue(last['hint2_fr'])
        # the whole-mission explanation is plain text (no fraction markup) for reports
        self.assertNotIn('[[', q['explanation_fr'])
        self.assertIn(' / ', missions.plain('[[3 $ // 4 cakes]]'))

    def test_public_sends_sub_asks_not_keys(self):
        random.seed(5)
        q = missions.build(_t(R3))
        pub = missions.public(q, 'en')
        cp = pub['checkpoints'][-1]
        self.assertEqual(len(cp['guide']), 1)
        self.assertNotIn('correct', json.dumps(pub))
        self.assertNotIn(q['checkpoints'][-1]['guide'][0]['correct_answers'][0], json.dumps(cp['guide']))
        self.assertTrue(pub['method'] and pub['track'] == 'rule3')

    def test_flat_steps_put_sub_steps_before_their_checkpoint(self):
        random.seed(5)
        q = missions.build(_t(R3))
        flat = missions.flat_steps(q)
        self.assertEqual(len(flat), len(q['checkpoints']) + 1)
        self.assertTrue(flat[-2].get('sub'))
        self.assertEqual(flat[-1]['id'], 'total')

    def test_blind_compare_covers_sub_steps(self):
        from qastudio.management.commands.apps_blind_apply import compare_mission
        random.seed(5)
        q = missions.build(_t(R3))
        key = [c['correct_answers'][0] if c['type'] == 'number' else
               str(next(i for i, o in enumerate(c['choices']) if o['correct']) + 1) for c in missions.flat_steps(q)]
        self.assertEqual(compare_mission(q, {'answers': key})['status'], 'match')
        bad = list(key)
        bad[-2] = '999'
        self.assertEqual(compare_mission(q, {'answers': bad})['status'], 'mismatch')

    def test_checks_refuse_bad_guide(self):
        data = json.loads(json.dumps(_t(R3).data))
        data['checkpoints'][-1]['guide'][0]['ask'] = {'fr': 'Le prix', 'en': 'The price'}
        data['checkpoints'][-1]['guide'][0]['value'] = 'secret'
        data['track'] = 'nope'
        t = engine.Template(data)
        rules = {f['rule'] for f in checks.mission_static_check(t) if f['level'] == 'error'}
        self.assertTrue({'one-question', 'expr', 'track'} <= rules)

    def test_reference_passes_all_checks(self):
        self.assertEqual([f for f in checks.check(_t(R3), n=120) if f['level'] == 'error'], [])


def _live_r3():
    return frozenset({R3})


@mock.patch('quiz.applications.live_ids', _live_r3)
class RuleOfThreePageTests(TestCase):
    def setUp(self):
        applications.reload()
        self.user = User.objects.create_user('kid3', password='pw-123456')
        Student.objects.create(user=self.user, grade=4)
        self.client.login(username='kid3', password='pw-123456')

    def _post(self, data):
        return self.client.post('/mission/guide/', json.dumps(data), content_type='application/json')

    def test_track_card_and_track_mission(self):
        r = self.client.get('/missions/?lang=fr&grade=4')
        self.assertContains(r, 'la règle de trois')
        self.assertContains(r, '/mission/rule3-g4/')
        r = self.client.get('/mission/missions-g4/?lang=fr&new=1&track=rule3')
        self.assertEqual(r.status_code, 200)
        state = self.client.session['mission']
        self.assertEqual((state['q']['template'], state['track']), (R3, 'rule3'))
        self.assertTrue(r.context['config']['method'])

    def test_sub_steps_are_graded_then_the_checkpoint(self):
        self.client.get('/mission/missions-g4/?lang=fr&new=1&track=rule3')
        q = self.client.session['mission']['q']
        last = len(q['checkpoints']) - 1
        # a sub-step of a checkpoint that is not the current one is refused
        self.assertEqual(self._post({'step': 'sub', 'n': last, 'k': 0, 'answer': '1'}).status_code, 409)
        for i, c in enumerate(q['checkpoints'][:-1]):
            k = next(j for j, o in enumerate(c['choices']) if o['correct'])
            self.client.post('/mission/answer/', json.dumps({'n': i, 'answer': k}), content_type='application/json')
        g = q['checkpoints'][last]['guide']
        r = self._post({'step': 'sub', 'n': last, 'k': 0, 'answer': '0'}).json()
        self.assertFalse(r['settled'])
        self.assertEqual(r['tries_left'], 1)
        r = self._post({'step': 'sub', 'n': last, 'k': 0, 'answer': g[0]['correct_answers'][0]}).json()
        self.assertTrue(r['settled'] and r['correct'])
        self.assertEqual(r['result'], 'second')
        self.assertEqual(self._post({'step': 'sub', 'n': last, 'k': 0, 'answer': '1'}).status_code, 409)
        # a reload keeps the settled sub-step
        cfg = self.client.get('/mission/missions-g4/?lang=fr&track=rule3').context['config']
        self.assertEqual([s['k'] for s in cfg['subs']], [0])
        out = self.client.post('/mission/answer/', json.dumps({'n': last, 'answer': q['checkpoints'][last]['correct_answers'][0]}),
                               content_type='application/json').json()
        s = out['summary']
        self.assertTrue(s['solved'] and s['guided'])
        self.assertFalse(s['perfect'])


@mock.patch('quiz.applications.live_ids', _live_r3)
class TrackSkillAndSoloTests(TestCase):
    """rule3-g4 as an assignable skill, solo mode (final answer only), assignment goals (2026-12-22)."""

    def setUp(self):
        applications.reload()
        from quiz import taxonomy
        taxonomy.invalidate() if hasattr(taxonomy, 'invalidate') else None
        self.user = User.objects.create_user('kid4', password='pw-123456')
        Student.objects.create(user=self.user, grade=4)
        self.client.login(username='kid4', password='pw-123456')

    def _post(self, url, data):
        return self.client.post(url, json.dumps(data), content_type='application/json')

    def _key(self, cp):
        return cp['correct_answers'][0] if cp['type'] == 'number' else next(
            k for k, o in enumerate(cp['choices']) if o['correct'])

    def test_track_skill_serves_track_and_feeds_assignment(self):
        from .models import ParentAssignment, ParentProfile
        pu = User.objects.create_user('mom', password='pw-123456')
        parent = ParentProfile.objects.create(user=pu)
        parent.children.add(self.user)
        pa = ParentAssignment.objects.create(parent=parent, student=self.user, topic_slug='rule3-g4', goal=1)
        r = self.client.get('/practice/rule3-g4/?lang=fr')
        self.assertEqual(r.status_code, 302)
        self.assertIn('/mission/rule3-g4/', r['Location'])
        r = self.client.get('/mission/rule3-g4/?lang=fr&new=1')
        self.assertEqual(r.status_code, 200)
        state = self.client.session['mission']
        self.assertEqual((state['q']['template'], state['track'], state['topic']), (R3, 'rule3', 'rule3-g4'))
        self.assertIsNone(r.context['config']['mode'])
        self.assertTrue(r.context['config']['can_expert'])
        for i, cp in enumerate(state['q']['checkpoints']):
            out = self._post('/mission/answer/', {'n': i, 'answer': self._key(cp)}).json()
        self.assertTrue(out['summary']['solved'])
        pa.refresh_from_db()
        self.assertTrue(pa.is_done)

    def test_solo_right_answer_solves_the_whole_mission(self):
        self.client.get('/mission/rule3-g4/?lang=fr&new=1')
        q = self.client.session['mission']['q']
        last = len(q['checkpoints']) - 1
        self.assertEqual(self._post('/mission/mode/', {'mode': 'expert'}).json()['mode'], 'expert')
        self.assertEqual(self._post('/mission/answer/', {'n': 0, 'answer': '1'}).status_code, 409)
        out = self._post('/mission/answer/', {'n': last, 'answer': self._key(q['checkpoints'][last])}).json()
        s = out['summary']
        self.assertTrue(s['solved'] and s['expert'] and s['perfect'])
        self.assertEqual(s['stars'], len(q['checkpoints']) + 2 + 2)
        pi = ProblemInteraction.objects.get(user=self.user)
        self.assertTrue(pi.review['mission']['expert'])
        self.assertIn('solo', pi.review['answer'])

    def test_solo_two_misses_continue_step_by_step(self):
        self.client.get('/mission/rule3-g4/?lang=fr&new=1')
        q = self.client.session['mission']['q']
        last = len(q['checkpoints']) - 1
        self._post('/mission/mode/', {'mode': 'expert'})
        r1 = self._post('/mission/answer/', {'n': last, 'answer': '0'}).json()
        self.assertEqual(r1['tries_left'], 1)
        r2 = self._post('/mission/answer/', {'n': last, 'answer': '0'}).json()
        self.assertEqual(r2['switched'], 'steps')
        st = self.client.session['mission']
        self.assertEqual((st['mode'], st['i'], st['expert_failed']), ('steps', 0, True))
        # no way back to solo; the steps then finish the mission without the perfect bonus
        self.assertEqual(self._post('/mission/mode/', {'mode': 'expert'}).status_code, 409)
        for i, cp in enumerate(q['checkpoints']):
            out = self._post('/mission/answer/', {'n': i, 'answer': self._key(cp)}).json()
        self.assertTrue(out['summary']['solved'])
        self.assertFalse(out['summary']['perfect'] or out['summary']['expert'])

    def test_solo_refused_after_a_step_and_for_flagged_templates(self):
        self.client.get('/mission/rule3-g4/?lang=fr&new=1')
        q = self.client.session['mission']['q']
        self._post('/mission/answer/', {'n': 0, 'answer': self._key(q['checkpoints'][0])})
        self.assertEqual(self._post('/mission/mode/', {'mode': 'expert'}).status_code, 409)
        from .mission_views import _solo_ok
        num, choice = {'type': 'number'}, {'type': 'choice'}
        self.assertFalse(_solo_ok({'template': 'm4-allowance', 'checkpoints': [num, num, num]}))
        self.assertTrue(_solo_ok({'template': R3, 'checkpoints': [num, num, num]}))
        # a final choice could be guessed (2 tries on 3 options): step by step only
        self.assertFalse(_solo_ok({'template': R3, 'checkpoints': [num, num, choice]}))

    def test_solo_review_marks_unasked_steps(self):
        self.client.get('/mission/rule3-g4/?lang=fr&new=1')
        q = self.client.session['mission']['q']
        last = len(q['checkpoints']) - 1
        self._post('/mission/mode/', {'mode': 'expert'})
        self._post('/mission/answer/', {'n': last, 'answer': self._key(q['checkpoints'][last])})
        steps = ProblemInteraction.objects.get(user=self.user).review['answer_data']
        self.assertEqual([s['solo'] for s in steps], [True] * last + [False])
        from django.template.loader import render_to_string
        pi = ProblemInteraction.objects.get(user=self.user)
        html = render_to_string('partials/answered_card.html', {
            'question': pi.review['q'], 'answer_data': steps, 'correct': True, 'lang': 'fr'})
        self.assertEqual(html.count('Étape non demandée'), last)


class AssignmentGoalTests(TestCase):
    def setUp(self):
        from .models import ParentProfile
        self.kid = User.objects.create_user('kid5', password='pw-123456')
        Student.objects.create(user=self.kid, grade=4)
        self.pu = User.objects.create_user('dad', password='pw-123456')
        self.parent = ParentProfile.objects.create(user=self.pu)
        self.parent.children.add(self.kid)

    def test_parent_sets_and_changes_the_minimum(self):
        from .models import ParentAssignment
        self.client.login(username='dad', password='pw-123456')
        self.client.post('/parent/assign/?lang=fr', {'child_id': self.kid.pk, 'topic_slugs': ['g4-times-tables'], 'goal': '5'})
        a = ParentAssignment.objects.get(student=self.kid)
        self.assertEqual(a.goal, 5)
        self.client.post('/parent/assign/?lang=fr', {'child_id': self.kid.pk, 'topic_slugs': ['g4-arrays']})
        self.assertEqual(ParentAssignment.objects.get(topic_slug='g4-arrays').goal, ParentAssignment.DEFAULT_GOAL)
        a.questions_done = 3
        a.save()
        self.client.post('/parent/assignment-goal/?lang=fr', {'assignment_id': a.pk, 'goal': '15'})
        a.refresh_from_db()
        self.assertEqual((a.goal, a.is_done), (15, False))
        self.client.post('/parent/assignment-goal/?lang=fr', {'assignment_id': a.pk, 'goal': '2'})
        a.refresh_from_db()
        self.assertTrue(a.is_done)

    def test_child_cannot_close_homework_early_and_sees_todo_first(self):
        from .models import ParentAssignment
        open_a = ParentAssignment.objects.create(parent=self.parent, student=self.kid, topic_slug='g4-times-tables', goal=10)
        from django.utils import timezone
        ParentAssignment.objects.create(parent=self.parent, student=self.kid, topic_slug='g4-arrays', goal=10,
                                        questions_done=10, completed_at=timezone.now())
        self.client.login(username='kid5', password='pw-123456')
        self.client.post('/assignments/complete/?lang=fr', {'assignment_id': open_a.pk})
        open_a.refresh_from_db()
        self.assertFalse(open_a.is_done)
        r = self.client.get('/?lang=fr')
        self.assertContains(r, 'À faire')
        self.assertContains(r, 'Terminés')
        self.assertEqual((r.context['open_assignments'], r.context['done_assignments']), (1, 1))
        self.assertNotContains(r, 'Fait !')
