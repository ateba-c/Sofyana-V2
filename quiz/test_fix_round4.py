"""
Round-4 regression tests: the last skills flagged by review 3 (thousands spaces in pictures
and choices, explanations that skipped the step through the full hour or the d × w product,
hints that gave the tested fact away, French agreements, comparisons and money lists on their
own lines, protractor / line-graph / triangle drawings, ± key on every thermometer card).
"""
import math
import random
import re

from django.test import SimpleTestCase

from quiz.generators import generator_for
from quiz.geometry_utils import render_shape
from quiz.labels import localize_problem

LEVELS = ('easy', 'medium', 'hard')
NNBSP, NBSP = ' ', ' '


def _samples(slug, levels=LEVELS, n=40):
    for level in levels:
        gen = generator_for(slug, level)
        for i in range(n):
            random.seed(7919 * i + len(level))
            yield level, gen(level)


def _clock(s):
    """'9 h 15' → minutes (12-hour reading)."""
    h, m = re.match(r'(\d+) h (\d\d)', s).groups()
    return int(h) % 12 * 60 + int(m)


class ArithmeticTests(SimpleTestCase):
    def test_divide_picture_groups_thousands(self):
        for level, q in _samples('divide', ('medium', 'hard')):
            op1 = q['shape_data'][0]['op1']
            self.assertIn(op1, q['prompt_fr'])
            if len(op1.replace(NNBSP, '')) >= 4:
                self.assertIn(NNBSP, op1)

    def test_fraction_divide_shows_d_times_w(self):
        seen = 0
        for level, q in _samples('fraction-divide', ('medium', 'hard'), 80):
            m = re.match(r'Calcule : (\d+)/(\d+) ÷ (\d+)$', q['prompt_fr'])
            if m:
                d, w = int(m.group(2)), int(m.group(3))
                self.assertIn(f'{d} × {w} = {d * w}', q['explanation_fr'])
                self.assertIn(f'{d} × {w} = {d * w}', q['explanation_en'])
                seen += 1
        self.assertGreater(seen, 10)

    def test_fraction_multiply_asks_to_simplify_when_it_reduces(self):
        for level, q in _samples('fraction-multiply'):
            reduces = 'se divisent tous les deux par' in q['explanation_fr']
            self.assertEqual(reduces, q['prompt_fr'].startswith('Calcule et simplifie'), q['prompt_fr'])
            self.assertEqual(reduces, 'simplifie' in q['hint_fr'])

    def test_squares_medium_matching_shows_n_times_n(self):
        seen = 0
        for level, q in _samples('squares', ('medium',), 120):
            if q['q_type'] == 'mix_match':
                seen += 1
                for p in q['pairs']:
                    b = int(p['left'][:-1])
                    self.assertIn(f'{b}² = {b} × {b} = {b * b}', q['explanation_fr'])
        self.assertGreater(seen, 5)


class TensOnesTests(SimpleTestCase):
    def test_letter_choices_in_order_and_singular_unit(self):
        for level, q in _samples('g2-tens-ones-picture', ('medium',), 80):
            self.assertEqual([c['label'] for c in q['choices']], list('ABCDE'))
            self.assertNotIn(' 1 unités', q['explanation_fr'])
            self.assertNotIn(' 1 ones', q['explanation_en'])


class ClockTests(SimpleTestCase):
    def _check_steps(self, slug):
        crossing = 0
        for level, q in _samples(slug, LEVELS, 80):
            steps = [l for l in q['explanation_fr'].split('\n') if re.match(r'Étape [2-9] : \d', l)]
            for l in steps:
                m = re.match(r'Étape \d : (\d+ h \d\d) ([+−]) (?:(\d+) h(?: (\d+) min)?|(\d+) min) = (\d+ h \d\d)', l)
                if not m:
                    continue
                a, op, b = _clock(m.group(1)), m.group(2), _clock(m.group(6))
                mins = int(m.group(3) or 0) * 60 + int(m.group(4) or 0) + int(m.group(5) or 0)
                self.assertEqual((a + (mins if op == '+' else -mins)) % 720, b, l)
                if not m.group(3):        # a minutes-only step never jumps over a full hour
                    lo, hi = sorted((a, a + (mins if op == '+' else -mins)))
                    self.assertLessEqual(hi // 60 - lo // 60 - (1 if hi % 60 == 0 else 0), 0, l)
            if 'heure juste' in q['explanation_fr'] or ', c’est ' in q['explanation_fr']:
                crossing += 1
        self.assertGreater(crossing, 10)

    def test_clock_later_goes_through_the_full_hour(self):
        self._check_steps('g3-clock-later')

    def test_clock_back_goes_through_the_full_hour(self):
        self._check_steps('g4-clock-back')

    def test_borrow_on_the_hour_is_shown(self):
        from quiz.generators.clock import _steps_via_hour
        fr, en = _steps_via_hour(8 * 60, 30, -1)
        self.assertEqual(fr, ['8 h 00, c’est 7 h 60 (1 h = 60 min).', '7 h 60 − 30 min = 7 h 30'])
        fr, en = _steps_via_hour(9 * 60 + 15, 50, -1)
        self.assertEqual(fr, ['9 h 15 − 15 min = 9 h 00 (l’heure juste)', '9 h 00 − 35 min = 8 h 25'])
        fr, en = _steps_via_hour(4 * 60 + 30, 50, 1)
        self.assertEqual(fr, ['4 h 30 + 30 min = 5 h 00 (l’heure juste)', '5 h 00 + 20 min = 5 h 20'])


class HintTests(SimpleTestCase):
    def test_symmetry_triangle_hint_has_no_diagonals(self):
        for level, q in _samples('g3-symmetry-axis', LEVELS, 80):
            if 'triangle' in q['explanation_fr'] or 'Les 5 côtés' in q['explanation_fr'] or 'Les 3 côtés' in q['explanation_fr'] \
                    or 'Seuls 2 côtés' in q['explanation_fr']:
                self.assertNotIn('diagonale', q['hint_fr'])
                self.assertIn('sommet', q['hint_fr'])

    def test_time_units_single_step_hint_asks_the_fact(self):
        for level, q in _samples('g4-time-units', LEVELS, 60):
            h = q['hint_fr']
            if h.startswith('Passe par'):        # two-step chains: the route, as questions
                self.assertIn('?', h)
            else:
                self.assertTrue(h.startswith('Combien'), h)
            self.assertNotIn('Multiplie', h)
            self.assertNotRegex(h, r'1 \w+ = \d')

    def test_fraction_meanings_ratio_hint(self):
        seen = 0
        for level, q in _samples('g5-fraction-meanings', ('medium', 'hard'), 80):
            if ' pour ' in q['prompt_fr'] and 'Dans un groupe' in q['prompt_fr']:
                seen += 1
                self.assertNotIn('additionne', q['hint_fr'].lower())
                self.assertNotIn('dénominateur', q['hint_fr'])
                self.assertTrue(q['explanation_fr'].split('\n')[-1].startswith('Réponse : '))
        self.assertGreater(seen, 5)

    def test_integer_read_hints_do_not_state_the_rule(self):
        for level, q in _samples('g6-integer-read', LEVELS, 60):
            h = q['hint_fr']
            self.assertNotIn('s’écrit avec', h)
            self.assertNotRegex(h, r':\s*(nombre )?(positif|négatif)')

    def test_rate_problem_hard_hint_is_open(self):
        for level, q in _samples('g6-rate-problem', ('hard',)):
            self.assertNotIn('×', q['hint_fr'])
            self.assertNotIn('ne sert pas', q['hint_fr'])
            self.assertNotRegex(q['hint_fr'], r'=\s*\d')
            self.assertIn('Estimation', q['explanation_fr'])
            self.assertTrue(q['explanation_fr'].split('\n')[-1].startswith('Réponse : '))

    def test_rate_problem_one_digit_explanation_has_steps(self):
        for level, q in _samples('g6-rate-problem', ('medium', 'hard'), 80):
            if q['q_type'] == 'text_input':
                self.assertIn('Estimation', q['explanation_fr'])
                lines = q['explanation_fr'].split('\n')
                self.assertGreaterEqual(len(lines), 3)

    def test_volume_medium_hint_has_no_formula(self):
        for level, q in _samples('g6-volume-units', ('medium',)):
            self.assertNotIn('×', q['hint_fr'])
            self.assertNotIn('Volume =', q['hint_fr'])
            self.assertTrue(q['explanation_fr'].split('\n')[-1].startswith('Réponse : '))

    def test_time_convert_hints_and_thousands(self):
        from quiz.generators.measurement import _TIME_FACTS
        for level, facts in _TIME_FACTS.items():
            for f in facts:
                hint_fr = f[4][0]
                self.assertNotIn('Compte 7 deux fois', hint_fr)
                self.assertNotIn('compte 60 deux fois', hint_fr)
                for label in [f[2]] + f[3]:
                    if len(label.replace(NNBSP, '')) >= 4:
                        self.assertIn(NNBSP, label)


class FrenchTests(SimpleTestCase):
    def test_comparative_phrase_agreements(self):
        for level, q in _samples('g6-comparative-phrase', LEVELS, 80):
            e = q['explanation_fr']
            self.assertNotRegex(e, r'la plus (grand|petit) valeur')
            self.assertNotRegex(e, r'\bde (le|les) ')
            self.assertNotRegex(e, r', le plus (grand|petit)\b')


class LayoutTests(SimpleTestCase):
    def test_tally_emoji_sticks_to_the_word(self):
        for level, q in _samples('g3-tally-table', ('easy',)):
            self.assertRegex(q['prompt_fr'], r'\w \S+ \?$')

    def test_integer_compare_statement(self):
        for level, q in _samples('g6-integer-compare'):
            self.assertIn('___', q['statement'])
            self.assertNotIn(' ', q['statement'])
            self.assertNotIn('___', q['prompt_fr'])

    def test_money_compare_lists_and_statement(self):
        for level, q in _samples('g6-money-compare', ('medium', 'hard')):
            self.assertEqual(len(q['bullets']), 2)
            self.assertNotIn('billet', q['prompt_fr'])
            self.assertIn(f'<,{NBSP}>{NBSP}ou{NBSP}=', q['prompt_fr'])
            self.assertIn('⬜', q['statement'])
            fr = localize_problem(dict(q), 'fr')['bullets']
            self.assertTrue(all(isinstance(b, str) and NBSP + ': ' in b for b in fr))

    def test_number_line_labels_group_thousands(self):
        shape = {'type': 'number_line_svg', 'nl_start': 10000, 'nl_end': 14000, 'nl_step': 500,
                 'nl_target': 12000, 'nl_labels': [10000, 14000], 'nl_group': True}
        texts = [l['text'] for l in render_shape(shape, vw=340, vh=100, pad=14)['labels']]
        self.assertIn(f'10{NNBSP}000', texts)
        shape.pop('nl_group')                       # other skills keep their labels as they were
        texts = [l['text'] for l in render_shape(shape, vw=340, vh=100, pad=14)['labels']]
        self.assertIn('10000', texts)
        for level, q in _samples('g4-number-line-point'):
            self.assertTrue(q['shape_data'][0]['nl_group'])


class DrawingTests(SimpleTestCase):
    def test_perimeter_triangle_drawn_to_scale(self):
        for sides in ([36, 36, 9], [28, 47, 28], [10, 10, 10]):
            out = render_shape({'type': 'labeled_triangle', 'sides': sides, 'unit': 'cm'}, vw=280, vh=190, pad=34)
            pts = [tuple(map(float, p.split(','))) for p in re.findall(r'[\d.]+,[\d.]+', out['path'])]
            lens = [math.dist(pts[i], pts[(i + 1) % 3]) for i in range(3)]
            for k in range(3):
                self.assertAlmostEqual(lens[k] / lens[1], sides[k] / sides[1], places=2)

    def test_quadrilateral_hard_draws_equal_side_ticks_only(self):
        for level, q in _samples('g4-quadrilateral-name', ('hard',), 60):
            s = q['shape_data'][0]
            self.assertEqual(s['marks'], 'sides')
            self.assertNotIn('flèches', q['hint_fr'])
            self.assertNotIn('petits carrés', q['hint_fr'])
            out = render_shape(s, vw=280, vh=190, pad=34)
            n_marks = len(out['marks'])
            self.assertEqual(n_marks, {'square': 4, 'rhombus': 4, 'rectangle': 6, 'parallelogram': 6, 'trapezoid': 0}[s['kind']])

    def test_line_graph_plant_numbers_every_two(self):
        for level, q in _samples('g4-line-graph', LEVELS, 60):
            labels = [l['text'] for l in q['shape_data'][0]['labels']]
            if 'cm' in labels:
                nums = sorted(int(t) for t in labels if t.isdigit() and int(t) <= 30 and labels.index(t) < labels.index('cm'))
                self.assertEqual(nums[:3], [0, 2, 4])

    def test_protractor_numbers_and_arm_gap(self):
        for level, q in _samples('g6-protractor', ('easy', 'medium')):
            s = q['shape_data'][0]
            nums = [l for l in s['labels'] if l['text'].isdigit()]
            self.assertTrue(all(l['size'] >= 14 for l in nums))
            # rendered ≥ 12 px on a 346 px card: font × min(346 / vw, max_h / vh)
            scale = min(346 / s['vw'], s['max_h'] / s['vh'])
            self.assertGreaterEqual(min(l['size'] for l in nums) * scale, 12)

    def test_protractor_estimate_explanations_use_benchmarks(self):
        for level, q in _samples('g6-protractor', ('hard',), 80):
            d = int(re.search(r'environ (\d+)°', q['explanation_fr'].split('\n')[-1]).group(1))
            if d != 90:
                self.assertRegex(q['explanation_fr'], r'45°|135°|180°')


class ThermometerTests(SimpleTestCase):
    def test_plus_minus_on_every_card_and_never_at_the_bottom(self):
        for level, q in _samples('g5-thermometer', LEVELS + ('resolution',), 60):
            self.assertEqual(q['answer_type'], 'signed')
            for s in q['shape_data']:
                self.assertGreater(s['temp'], s['min_temp'])

    def test_winter_scale_has_both_signs(self):
        signs = set()
        for level, q in _samples('g5-thermometer', ('hard',), 200):
            s = q['shape_data'][0]
            if s['min_temp'] < 0:
                signs.add(s['temp'] > 0)
        self.assertEqual(signs, {True, False})
