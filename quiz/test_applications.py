"""
Applications (real-life word problems from templates):
- every shipped template passes the static and sampled checks
- the expression language is exact and cannot run code
- the checks catch the classic authoring faults (hidden data, unused data, FR/EN drift, two questions)
- French elision and agreement
- a template is served only once a human approved enough of its samples; a rejection blocks it
- QA samples are pinned to their template; the practice page records it and explains known mistakes
"""
import copy
import random
from fractions import Fraction

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase

from qastudio import sampling, services
from qastudio.models import CRITERIA_KEYS, QuestionSample, ReviewerProfile

from . import applications, taxonomy
from .applications import checks, engine, expr
from .models import ProblemInteraction, Skill, Student

ALL_OK = {k: True for k in CRITERIA_KEYS}

BASE = {
    'id': 'test-tpl', 'title': 't', 'schema': 'compare', 'grades': [3], 'level': 'easy', 'skills': ['subtract'],
    'people': ['p1', 'p2'],
    'params': {'a': [40, 90], 'b': [10, 30]},
    'let': {'diff': 'a - b'},
    'answer': {'value': 'diff', 'type': 'integer', 'unit': {'fr': 'billes', 'en': 'marbles'}},
    'story': {'fr': '{p1} a {a} billes. {p2} en a {b}.', 'en': '{p1} has {a} marbles. {p2} has {b}.'},
    'question': {'fr': 'Combien de billes {p1} a-t-{p1.il} de plus ?', 'en': 'How many more marbles does {p1} have?'},
    'hints': [{'fr': 'Quel est l’écart entre {a} et {b} ?', 'en': 'What is the gap between {a} and {b}?'}],
    'steps': [{'fr': '{a} − {b} = {diff}', 'en': '{a} − {b} = {diff}'}],
    'mistakes': [{'value': 'a + b', 'error_type': 'added', 'fr': 'Tu as additionné.', 'en': 'You added.'}],
}


def tpl(**changes):
    d = copy.deepcopy(BASE)
    d.update(changes)
    return engine.Template(d)


def rules(t, level='error'):
    return {f['rule'] for f in checks.static_check(t) if f['level'] == level}


class ShippedTemplatesTests(SimpleTestCase):
    def test_every_template_passes_all_checks(self):
        applications.reload()
        for t in applications.templates().values():
            errors = [f for f in checks.check(t, n=120) if f['level'] == 'error']
            self.assertEqual(errors, [], t.id)

    def test_every_grade_has_templates_and_skills_exist(self):
        from .generators import GENERATORS
        for g in applications.GRADES:
            self.assertTrue(applications.for_grade(g), f'grade {g} has no template')
        for t in applications.templates().values():
            for s in t.skills:
                self.assertIn(s, GENERATORS, f'{t.id}: unknown skill {s}')

    def test_same_template_and_seed_give_the_same_problem(self):
        for t in applications.templates().values():
            slug = f'applications-g{t.grades[0]}'
            a = sampling.generate(slug, t.level, 77, template=t.id)
            b = sampling.generate(slug, t.level, 77, template=t.id)
            self.assertEqual(a, b, t.id)
            self.assertEqual(a['template'], t.id)

    def test_answer_steps_and_mistakes_agree(self):
        """The last line of the worked solution is the answer; no mistake equals the answer."""
        from .answers import parse_number
        for t in applications.templates().values():
            if t.is_mission:                       # missions: per-checkpoint keys, see test_missions
                continue
            random.seed(3)
            for _ in range(40):
                p = engine.build(t)
                key = parse_number(p['correct_answers'][0])
                last = p['explanation_en'].split('\n')[-1]
                self.assertEqual(parse_number(last.split(':', 1)[1]), key, f'{t.id}: {last}')
                for m in p['misconceptions']:
                    self.assertNotEqual(parse_number(m['value']), key, t.id)


class ExprTests(SimpleTestCase):
    def test_exact_arithmetic(self):
        self.assertEqual(expr.evaluate('0.1 + 0.2', {}), Fraction(3, 10))
        self.assertEqual(expr.evaluate('ceil(n / c)', {'n': Fraction(53), 'c': Fraction(24)}), 3)
        self.assertEqual(expr.evaluate('a % b', {'a': Fraction(43), 'b': Fraction(6)}), 1)

    def test_refuses_anything_but_arithmetic(self):
        for bad in ('__import__("os")', 'a.real', '"x"', 'open(1)', 'a[0]', 'lambda: 1', '[1]'):
            with self.assertRaises(expr.ExprError, msg=bad):
                expr.parse(bad)


class StaticCheckTests(SimpleTestCase):
    def test_base_is_clean(self):
        self.assertEqual(rules(tpl()), set())

    def test_hidden_data(self):
        t = tpl(let={'diff': 'a - b - c'}, params={'a': [40, 90], 'b': [10, 30], 'c': [1, 5]})
        self.assertIn('hidden-data', rules(t))

    def test_unused_data_unless_declared(self):
        story = {'fr': '{p1} a {a} billes et {c} ans. {p2} en a {b}.', 'en': '{p1} has {a} marbles and is {c}. {p2} has {b}.'}
        params = {'a': [40, 90], 'b': [10, 30], 'c': [7, 9]}
        self.assertIn('unused-data', rules(tpl(story=story, params=params)))
        self.assertNotIn('unused-data', rules(tpl(story=story, params=params, unused=['c'], level='hard')))

    def test_generation_numbers_behind_a_shown_total_are_fine(self):
        t = tpl(params={'n': [3, 8], 'k': [3, 9]}, let={'total': 'n * k'},
                answer={'value': 'total / n', 'type': 'integer', 'unit': {'fr': 'billes', 'en': 'marbles'}},
                story={'fr': '{p1} partage {total} billes entre {n} amis.', 'en': '{p1} shares {total} marbles among {n} friends.'},
                question={'fr': 'Combien chacun en reçoit-il ?', 'en': 'How many does each get?'},
                steps=[{'fr': '{total} ÷ {n} = {answer}', 'en': '{total} ÷ {n} = {answer}'}],
                hints=[{'fr': 'Combien de tours ?', 'en': 'How many rounds?'}],
                mistakes=[{'value': 'total - n', 'fr': 'x', 'en': 'x'}])
        self.assertEqual(rules(t), set())

    def test_languages_must_show_the_same_numbers(self):
        t = tpl(story={'fr': '{p1} a {a} billes. {p2} en a {b}.', 'en': '{p1} has {a} marbles. {p2} has some.'})
        self.assertIn('parity', rules(t))

    def test_one_question_with_a_unit(self):
        self.assertIn('one-question', rules(tpl(question={'fr': 'Qui ? Combien ?', 'en': 'Who? How many?'})))
        self.assertIn('unit', rules(tpl(answer={'value': 'diff', 'type': 'integer', 'unit': {'fr': '', 'en': ''}})))

    def test_answer_in_story_is_a_leak(self):
        t = tpl(story={'fr': '{p1} a {a} billes, {answer} de plus. {p2} en a {b}.',
                       'en': '{p1} has {a} marbles, {answer} more. {p2} has {b}.'})
        self.assertIn('leak', rules(t))

    def test_mistakes_and_steps_required(self):
        self.assertIn('mistakes', rules(tpl(mistakes=[])))
        self.assertIn('steps', rules(tpl(steps=[{'fr': '{a} − {b}', 'en': '{a} − {b}'}])))

    def test_negative_results_are_caught_by_sampling(self):
        t = tpl(params={'a': [5, 20], 'b': [10, 30]})
        self.assertIn('negative', {f['rule'] for f in checks.sample_check(t, n=60)})


class TextTests(SimpleTestCase):
    def test_elision_before_vowel_names_only(self):
        self.assertEqual(engine.elide('les pages de Emma et que Inès', ['Emma', 'Inès']), 'les pages d’Emma et qu’Inès')
        self.assertEqual(engine.elide('les pages de Hugo', ['Hugo']), 'les pages de Hugo')
        self.assertEqual(engine.elide('de Emmanuel', ['Emma']), 'de Emmanuel')

    def test_plural_rules(self):
        self.assertFalse(engine.plural(Fraction(3, 2), 'fr'))        # 1,5 litre
        self.assertTrue(engine.plural(2, 'fr'))
        self.assertFalse(engine.plural(Fraction(1, 2), 'en'))        # 1/2 cup
        self.assertTrue(engine.plural(Fraction(9, 4), 'en'))         # 2 1/4 cups

    def test_money_and_numbers(self):
        self.assertEqual(engine.fmt_money(Fraction(29, 4), 'fr'), '7,25 $')
        self.assertEqual(engine.fmt_money(10, 'en'), '$10')
        self.assertEqual(engine.fmt_number(12345, 'fr'), '12 345')
        self.assertEqual(engine.fmt_mixed(Fraction(9, 4)), '2 1/4')


class LiveGateTests(TestCase):
    """A template reaches students only after a reviewer approved enough of its samples."""

    def setUp(self):
        applications.reload()
        taxonomy.invalidate()
        self.skill = Skill.objects.get(slug='applications-g3')
        self.master = User.objects.create_user('boss', password='x')
        ReviewerProfile.objects.create(user=self.master, role=ReviewerProfile.MASTER, all_skills=True)
        self.kid = User.objects.create_user('kid', password='abcd')
        Student.objects.create(user=self.kid, grade=3)
        self.client.login(username='kid', password='abcd')

    def tearDown(self):
        applications.reload()
        taxonomy.invalidate()

    def _approve(self, tid, n=None):
        samples = services.ingest_templates(self.skill, per_template=n or applications.threshold(), template_ids=[tid])
        for s in samples:
            services.vote(s, self.master, services.APPROVE, ALL_OK)
        applications.invalidate()
        taxonomy.invalidate()
        return samples

    def _listed(self):
        return any(t['slug'] == 'applications-g3' for g in taxonomy.topic_groups() for t in g['topics'])

    def test_nothing_is_served_before_review(self):
        self.assertFalse(applications.has_live('applications-g3'))
        self.assertFalse(self._listed())
        self.assertEqual(self.client.get('/practice/applications-g3/?lang=en').status_code, 403)
        self.assertEqual(self.client.get('/practice/applications-g3/next/?lang=en&level=easy').status_code, 403)

    def test_ingest_pins_each_sample_to_its_template(self):
        samples = services.ingest_templates(self.skill, per_template=2)
        ids = {t.id for t in applications.for_grade(3) if t.grades[0] == 3}
        self.assertEqual({s.payload['template'] for s in samples}, ids)
        for s in samples:                       # refresh regenerates the same problem from (template, seed)
            self.assertFalse(services.refresh(s))

    def test_approved_template_goes_live_and_is_the_only_one_served(self):
        self._approve('cmp-collection-diff')
        self.assertTrue(applications.has_live('applications-g3'))
        self.assertTrue(self._listed())
        for _ in range(5):
            r = self.client.get('/practice/applications-g3/next/?lang=fr&level=medium')   # falls back to easy
            self.assertEqual(r.status_code, 200)
            q = self.client.session['pq_applications-g3']
            self.assertEqual(q['template'], 'cmp-collection-diff')

    def test_too_few_approvals_or_a_rejection_blocks(self):
        samples = self._approve('cmp-collection-diff', n=applications.threshold() - 1)
        self.assertFalse(applications.has_live('applications-g3'))
        extra = self._approve('cmp-collection-diff', n=1)
        self.assertTrue(applications.has_live('applications-g3'))
        services.vote(extra[0], self.master, services.REJECT, note='ambiguous')
        applications.invalidate()
        self.assertFalse(applications.has_live('applications-g3'))
        self.assertTrue(samples)

    def _blind(self, sample, verdict):
        from qastudio.models import AIReview
        AIReview.objects.create(sample=sample, fingerprint=sample.fingerprint, model='blind:test',
                                verdict=verdict, criteria={}, solver={})
        applications.invalidate()
        taxonomy.invalidate()

    def test_clean_blind_solves_put_a_template_live(self):
        samples = services.ingest_templates(self.skill, per_template=applications.threshold(),
                                            template_ids=['cmp-collection-diff'])
        for s in samples[:-1]:
            self._blind(s, 'clean')
        self.assertFalse(applications.has_live('applications-g3'))
        self._blind(samples[-1], 'clean')
        self.assertTrue(applications.has_live('applications-g3'))
        self.assertTrue(self._listed())
        with self.settings(APPLICATIONS_AI_APPROVAL=False):
            applications.invalidate()
            self.assertFalse(applications.has_live('applications-g3'))

    def test_a_major_blind_solve_or_a_human_rejection_blocks(self):
        samples = services.ingest_templates(self.skill, per_template=applications.threshold() + 1,
                                            template_ids=['cmp-collection-diff'])
        for s in samples[:-1]:
            self._blind(s, 'clean')
        self.assertTrue(applications.has_live('applications-g3'))
        self._blind(samples[-1], 'major')
        self.assertFalse(applications.has_live('applications-g3'))
        self._blind(samples[-1], 'clean')       # a later clean solve of the same text replaces it
        self.assertTrue(applications.has_live('applications-g3'))
        services.vote(samples[0], self.master, services.REJECT, note='ambiguous')
        applications.invalidate()
        self.assertFalse(applications.has_live('applications-g3'))

    def test_a_blind_solve_of_an_older_text_does_not_count(self):
        samples = services.ingest_templates(self.skill, per_template=applications.threshold(),
                                            template_ids=['cmp-collection-diff'])
        for s in samples:
            self._blind(s, 'clean')
        samples[0].fingerprint = 'changed'
        samples[0].save()
        applications.invalidate()
        self.assertFalse(applications.has_live('applications-g3'))

    def test_known_mistake_gets_the_template_feedback_and_template_is_recorded(self):
        self._approve('cmp-collection-diff')
        self.client.get('/practice/applications-g3/next/?lang=fr&level=easy')
        q = self.client.session['pq_applications-g3']
        wrong = q['misconceptions'][0]['value']
        r = self.client.post('/practice/applications-g3/check/?lang=fr', {'level': 'easy', 'answer': wrong})
        self.assertContains(r, 'Tu as additionné les deux collections')
        it = ProblemInteraction.objects.get(user=self.kid)
        self.assertFalse(it.is_correct)
        self.assertEqual(it.item, 'cmp-collection-diff')
        self.assertEqual(it.error_type, 'add_instead_of_compare')
        r = self.client.post('/practice/applications-g3/check/?lang=fr', {'level': 'easy', 'answer': q['correct_answers'][0]})
        self.assertTrue(ProblemInteraction.objects.filter(user=self.kid, is_correct=True).exists())

    def test_student_report_regenerates_the_exact_story(self):
        self._approve('cmp-collection-diff')
        self.client.get('/practice/applications-g3/next/?lang=fr&level=easy')
        q = self.client.session['pq_applications-g3']
        payload = {k: v for k, v in q.items() if k not in ('served_at', 'seed', 'input', 'answer_type', 'fact')}
        s = services.student_report('applications-g3', 'easy', q['seed'], payload, self.kid, 'other')
        self.assertEqual(s.seed, q['seed'])
        self.assertEqual(s.payload['template'], 'cmp-collection-diff')


class BlindSolveCommandTests(TestCase):
    """apps_blind_pack exports only what the student sees; apps_blind_apply records the comparison."""

    def test_pack_hides_the_key_and_apply_flags_a_disagreement(self):
        import json
        import os
        import tempfile

        from django.core.management import call_command

        from qastudio.models import AIReview
        applications.reload()
        skill = Skill.objects.get(slug='applications-g3')
        s = services.ingest_templates(skill, per_template=1, template_ids=['cmp-collection-diff'])[0]
        with tempfile.TemporaryDirectory() as d:
            pack, res = os.path.join(d, 'pack.json'), os.path.join(d, 'res.json')
            call_command('apps_blind_pack', pack, stdout=open(os.devnull, 'w'))
            items = json.load(open(pack, encoding='utf-8'))
            self.assertEqual({i['id'] for i in items}, {f'{s.pk}:fr', f'{s.pk}:en'})
            blob = json.dumps(items, ensure_ascii=False)
            self.assertNotIn('Étape', blob)                       # no worked solution
            self.assertNotIn('misconceptions', blob)
            key = s.payload['correct_answers'][0]
            json.dump([{'id': f'{s.pk}:fr', 'answer': key, 'confident': True, 'ambiguous': False},
                       {'id': f'{s.pk}:en', 'answer': str(int(key) + 1), 'confident': True, 'ambiguous': False}],
                      open(res, 'w', encoding='utf-8'))
            call_command('apps_blind_apply', res, model='test', stdout=open(os.devnull, 'w'))
            r = AIReview.objects.get(sample=s)
            self.assertEqual(r.verdict, 'major')
            self.assertEqual(r.solver['status'], 'mismatch')
            self.assertEqual(r.fingerprint, s.fingerprint)
            # already solved at this version: not exported again
            call_command('apps_blind_pack', pack, stdout=open(os.devnull, 'w'))
            self.assertEqual(json.load(open(pack, encoding='utf-8')), [])


class StatsCommandTests(TestCase):
    def test_flags_a_template_far_below_its_grade(self):
        import io

        from django.core.management import call_command
        u = User.objects.create_user('k2', password='x')
        for i in range(30):
            ProblemInteraction.objects.create(user=u, topic='applications-g4', level='easy', is_correct=True, item='good-one')
            ProblemInteraction.objects.create(user=u, topic='applications-g4', level='easy', is_correct=i < 3,
                                              item='bad-one', error_type='' if i < 3 else 'remainder_ignored')
        out = io.StringIO()
        call_command('apps_stats', stdout=out)
        lines = {l.split()[1] if l.strip().startswith('CHECK') else l.split()[0]: l for l in out.getvalue().splitlines() if 'attempts' in l and l.startswith('  ')}
        self.assertIn('CHECK', lines['bad-one'])
        self.assertNotIn('CHECK', lines['good-one'])
        self.assertIn('remainder_ignored x27', lines['bad-one'])
