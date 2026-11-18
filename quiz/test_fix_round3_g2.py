"""
Round-3 regression tests (group 2): hints that gave the tested fact away, explanations
that skipped the work, ambiguous pictures, grammar slips (g6-rate-problem, g6-partial-products,
g6-comparative-phrase, identify-angle, parallel-perp, g3-symmetry-axis, g6-integer-*,
g6-protractor, g6-volume-units, g3-thermometer, g5-simulation, g3-build-chart,
g4-compare-angles, cartesian-place-point, g3-congruent, g3-net-match, perimeter-labeled,
g4-clock-24h and the résolution stories of fraction-to-decimal and g5-mass-convert).
"""
import json
import random
import re
from unittest import mock

from django.test import SimpleTestCase

from quiz.generators import GENERATORS, generator_for
from quiz.generators import measurement_plus as MP
from quiz.generators import geometry_plus as GP

LEVELS = ('easy', 'medium', 'hard')


def _samples(slug, levels=LEVELS, n=40):
    for level in levels:
        gen = generator_for(slug, level)
        for i in range(n):
            random.seed(7919 * i + len(level))
            yield level, gen(level)


def _texts(q, lang='fr'):
    out = [q.get(f'prompt_{lang}', ''), q.get(f'hint_{lang}', ''), q.get(f'explanation_{lang}', '')]
    out += [c.get('label' if lang == 'fr' else 'label_en', c.get('label', '')) for c in q.get('choices') or []]
    out += [c.get(f'feedback_{lang}', '') for c in q.get('choices') or []]
    return ' '.join(str(t) for t in out)


def _num(s):
    return int(re.sub(r'[\s  ]', '', s))


class ComparativePhraseTests(SimpleTestCase):
    def test_hint_is_not_a_keyword_table(self):
        for level, q in _samples('g6-comparative-phrase'):
            for h in (q['hint_fr'], q['hint_en']):
                self.assertNotIn('→', h)
                self.assertNotRegex(h.lower(), r'addition|soustraction|multiplication|\badd\b|subtract|multiply')

    def test_inverted_comparisons_exist_and_are_right(self):
        inverted = 0
        for level, q in _samples('g6-comparative-phrase', ('medium', 'hard'), 80):
            calc = q['explanation_fr'].split('\n')[-2]
            m = re.match(r'([\d\s ]+) ([+−×÷]) ([\d\s ]+) = ([\d\s ]+)$', calc)
            self.assertIsNotNone(m, calc)
            a, op, b, r = _num(m.group(1)), m.group(2), _num(m.group(3)), _num(m.group(4))
            self.assertEqual({'+': a + b, '−': a - b, '×': a * b, '÷': a // b}[op], r)
            self.assertEqual(q['correct_answers'], [str(r)])
            if ('de plus que' in q['prompt_fr'] and op == '−') or ('de moins que' in q['prompt_fr'] and op == '+') \
                    or ('fois plus' in q['prompt_fr'] and op == '÷'):
                inverted += 1
        self.assertGreater(inverted, 10)


class PartialProductsTests(SimpleTestCase):
    def test_hard_is_not_an_addition_of_given_products(self):
        for level, q in _samples('g6-partial-products', ('hard',), 60):
            self.assertNotIn('Les produits partiels de', q['prompt_fr'])
            self.assertNotIn('somme des deux produits partiels', q['hint_fr'])
            m = re.search(r'\*\*([\d\s ]+) × (\d+)\*\*', q['prompt_fr'])
            if 'Un des produits partiels est faux' in q['prompt_fr']:
                self.assertEqual(q['correct_answers'], [str(_num(m.group(1)) * int(m.group(2)))])

    def test_hint_never_states_the_rule(self):
        for level, q in _samples('g6-partial-products'):
            self.assertNotIn('Le produit final est la somme', q['hint_fr'])


class RateProblemTests(SimpleTestCase):
    def test_elision(self):
        for level, q in _samples('g6-rate-problem', LEVELS, 80):
            for c in q['choices']:
                self.assertNotIn('nombre de heures', c.get('feedback_fr', ''))
            self.assertNotIn('nombre de heures', q['hint_fr'])


class IdentifyAngleTests(SimpleTestCase):
    def test_non_right_angles_far_from_90(self):
        for level, q in _samples('identify-angle', LEVELS, 80):
            d = q['shape_data'][0]['degrees']
            self.assertTrue(d == 90 or abs(d - 90) >= 15, (level, d))


class ParallelPerpTests(SimpleTestCase):
    def test_no_giveaway_marks_and_varied_drawings(self):
        drawings = set()
        for level, q in _samples('parallel-perp'):
            shape = q['shape_data'][0]
            self.assertEqual(shape['type'], 'canvas')
            # 2 lines + 4 end chevrons, nothing else (no right-angle square, no parallel ticks)
            self.assertEqual(len(shape['marks']), 6, q['correct_answers'])
            drawings.add(json.dumps(shape['marks'][0]))
            self.assertNotIn('petit carré', q['hint_fr'])
        self.assertGreater(len(drawings), 30)


class SymmetryAxisTests(SimpleTestCase):
    NAMES = ('carré', 'rectangle', 'triangle', 'losange', 'parallélogramme', 'pentagone', 'hexagone')

    def test_hard_prompt_does_not_name_the_shape_and_explanation_shows_axes(self):
        for level, q in _samples('g3-symmetry-axis', ('hard',), 60):
            self.assertFalse(any(n in q['prompt_fr'] for n in self.NAMES), q['prompt_fr'])
            lines = q['explanation_fr'].split('\n')
            self.assertGreaterEqual(len(lines), 3)
            self.assertRegex(lines[-1], rf"(^|= ){q['correct_answers'][0]} axes? de symétrie$")

    def test_letter_choices_in_order(self):
        for level, q in _samples('g3-symmetry-axis', ('easy', 'medium')):
            self.assertEqual([c['label'] for c in q['choices']], list('ABCDE'))


class IntegerReadTests(SimpleTestCase):
    def test_same_number_in_both_languages(self):
        for level, q in _samples('g6-integer-read', ('hard',), 120):
            for c in q['choices']:
                if 'élèves' in c['label']:
                    self.assertEqual(c['label'].split()[0], c['label_en'].split()[0])

    def test_read_hint_does_not_give_the_word(self):
        for level, q in _samples('g6-integer-read', ('easy', 'medium')):
            self.assertNotIn('sous zéro', q['hint_fr'])
            self.assertNotIn('Quel mot', q['hint_fr'])


class IntegerThermometerTests(SimpleTestCase):
    def test_degree_agreement_and_calculation_below_zero(self):
        seen_short = 0
        for level, q in _samples('g6-integer-thermometer', ('hard',), 150):
            self.assertNotRegex(q['explanation_fr'], r'(?<![\d])[01] degrés')
            self.assertNotRegex(q['explanation_en'], r'(?<![\d])1 degrees')
            if 'il manque' in q['explanation_fr']:
                seen_short += 1
                self.assertRegex(q['explanation_fr'], r'\d+ − \d+ = \d+')
            self.assertNotIn('ne suffisent pas', q['explanation_fr'])
        self.assertGreater(seen_short, 0)


class ProtractorTests(SimpleTestCase):
    def test_explanation_describes_the_reading(self):
        for level, q in _samples('g6-protractor', ('easy', 'medium')):
            lines = q['explanation_fr'].split('\n')
            self.assertGreaterEqual(len(lines), 3)
            self.assertIn('0', lines[0])
            self.assertTrue(lines[-1].endswith(f"{q['correct_answers'][1]}°."))


class VolumeUnitsTests(SimpleTestCase):
    def test_explanation_compares_with_unit_cubes(self):
        for level, q in _samples('g6-volume-units', ('easy',)):
            e = q['explanation_fr']
            self.assertIn('cm²', e)
            self.assertIn('cube', e)
            self.assertNotIn('on utilise le', e)


class G3ThermometerTests(SimpleTestCase):
    def test_hard_hint_has_no_operation_and_shows_a_thermometer(self):
        for level, q in _samples('g3-thermometer', ('hard',)):
            self.assertNotRegex(q['hint_fr'], r'ajoute|soustrai|«')
            self.assertEqual(q['shape_data'][0]['type'], 'thermometer')

    def test_medium_explanation_reads_the_scale(self):
        for level, q in _samples('g3-thermometer', ('medium',)):
            self.assertIn('2 °C', q['explanation_fr'])
            self.assertEqual(q['explanation_fr'].split('\n')[-1], f"{q['correct_answers'][1]} °C")


class SimulationTests(SimpleTestCase):
    def test_hints_do_not_state_the_concept(self):
        for level, q in _samples('g5-simulation', ('easy', 'hard')):
            self.assertNotIn('pas ce qui arrivera', q['hint_fr'])
            self.assertNotIn('Plus on fait', q['hint_fr'])


class BuildChartTests(SimpleTestCase):
    def test_no_truncated_labels(self):
        for level, q in _samples('g3-build-chart'):
            blob = json.dumps(q, ensure_ascii=False)
            self.assertNotRegex(blob, r'"[A-ZÀ-Ý][a-zà-ÿ]{3}\."')      # « Auto. », « Voit. »
            self.assertNotIn('Auto.', blob)

    def test_check_chart_has_exactly_one_wrong_bar(self):
        for level, q in _samples('g3-build-chart', ('easy', 'medium')):
            if q['q_type'] != 'multiple_choice':
                continue
            rows = q['explanation_fr'].split('\n')[:-1]
            self.assertEqual(sum('✘' in r for r in rows), 1)
            self.assertEqual(len(q['shape_data']), 1)


class AnglesAndPointsTests(SimpleTestCase):
    def test_compare_angles_far_apart_and_long_sides(self):
        for level in LEVELS:
            for i in range(40):
                random.seed(i)
                calls = []
                real = MP.I.draw_angle
                with mock.patch.object(MP.I, 'draw_angle', side_effect=lambda c, box, d, ray=1.0, rot=0, **k:
                                       (calls.append((box, d, ray)), real(c, box, d, ray=ray, rot=rot, **k))[1]):
                    GENERATORS['g4-compare-angles'](level)
                degs = sorted(d for _, d, _ in calls)
                self.assertGreaterEqual(min(b - a for a, b in zip(degs, degs[1:])), 20, degs)
                for box, d, ray in calls:
                    self.assertGreaterEqual(min(box[2], box[3]) * 0.8 * ray, 50, (d, ray))

    def test_cartesian_points_not_neighbours_and_letters_in_order(self):
        for i in range(300):
            random.seed(i)
            seen = {}
            real = GP.I.grid
            with mock.patch.object(GP.I, 'grid', side_effect=lambda *a, **k: (seen.update(k.get('points') or {}), real(*a, **k))[1]):
                q = GENERATORS['cartesian-place-point']('easy')
            pts = list(seen)
            self.assertEqual(len(pts), 5)
            for a in pts:
                for b in pts:
                    if a != b:      # never a left/right neighbour: the letter would sit between them
                        self.assertFalse(abs(a[0] - b[0]) == 1 and abs(a[1] - b[1]) <= 1, (a, b))
            self.assertEqual([c['label'] for c in q['choices']], list('ABCDE'))

    def test_congruent_and_net_letters_in_order(self):
        for slug, levels in (('g3-congruent', LEVELS), ('g3-net-match', ('hard',))):
            for level, q in _samples(slug, levels, 20):
                self.assertEqual([c['label'] for c in q['choices']], list('ABCDE'))


class MiscTests(SimpleTestCase):
    def test_perimeter_figure_not_an_enclosure_in_cm(self):
        for level, q in _samples('perimeter-labeled'):
            self.assertNotIn('enclos', q['prompt_fr'])
            s = (q['shape_data'] or [{}])[0]
            if s.get('type') == 'labeled_rect':
                self.assertLessEqual(max(s['w_val'], s['h_val']), 3 * min(s['w_val'], s['h_val']))

    def test_clock_hands_apart(self):
        for level, q in _samples('g4-clock-24h', ('medium', 'hard'), 80):
            s = q['shape_data'][0]
            h, m = s['hours'] % 12, s['minutes']
            d = abs(h * 30 + m * 0.5 - m * 6) % 360
            self.assertGreaterEqual(min(d, 360 - d), 18)

    def test_integer_compare_comparison_on_its_own_line(self):
        for level, q in _samples('g6-integer-compare'):
            # round 4: the comparison is the separate `statement` line (no-break spaces), not in the prompt
            self.assertIn('___', q['statement'])
            self.assertNotIn(' ', q['statement'])
            self.assertNotIn('___', q['prompt_fr'])


class ResolutionTests(SimpleTestCase):
    def test_fraction_to_decimal_parenthesised(self):
        for level, q in _samples('fraction-to-decimal', ('resolution',), 80):
            for e in (q['explanation_fr'], q['explanation_en']):
                self.assertNotRegex(e, r'\d+ × \d+/\d+ × \d+')

    def test_mass_story_plural(self):
        for level, q in _samples('g5-mass-convert', ('resolution',), 80):
            self.assertNotIn('**1** recettes', q['prompt_fr'])
            self.assertNotIn('**1** recipes', q['prompt_en'])
