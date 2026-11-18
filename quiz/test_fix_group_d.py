"""
Regression tests for the review fixes of group D (geometry, time, measurement,
probability and the « résolution » level): each test would have caught a defect
found by the 10-samples-per-skill review (review_pack/fix_worklist.json).
"""
import math
import random
import re

from django.test import SimpleTestCase

from .answers import check_answer, input_spec
from .generators import GENERATORS, generator_for
from .generators import clock, g4_geometry as G4
from .generators.resolution_plus import signed_story, powers_story
from .generators.resolution_g35 import decimal_shopping, fraction_of
from .generators.resolution import schedule

LEVELS = ('easy', 'medium', 'hard')
RUNS = 80


def samples(slug, levels=LEVELS, runs=RUNS):
    for level in levels:
        for _ in range(runs):
            yield level, GENERATORS[slug](level)


def texts(q):
    out = [q.get(k, '') for k in ('prompt_fr', 'prompt_en', 'hint_fr', 'hint_en', 'explanation_fr', 'explanation_en')]
    for c in q.get('choices') or []:
        out += [c.get('label', ''), c.get('label_en', ''), c.get('feedback_fr', ''), c.get('feedback_en', '')]
    return ' '.join(str(t) for t in out)


def correct_choice(q):
    right = [c for c in q['choices'] if c['correct']]
    assert len(right) == 1, q['choices']
    return right[0]


# ── geometry ─────────────────────────────────────────────────────────────────

class AreaPerimeterTests(SimpleTestCase):
    def test_no_circle_and_no_pi(self):
        """π r² / 2 π r are secondary-school content (PFEQ): primary polygons only, « tu » not « vous »."""
        for slug in ('geometry-area', 'geometry-perimeter'):
            for level, q in samples(slug):
                t = texts(q)
                self.assertNotIn('π', t, f'{slug}/{level}')
                self.assertNotIn('Exprimez', t)
                self.assertNotIn('cercle', q['prompt_fr'])
                self.assertNotEqual(q['shape_data'][0]['type'], 'circle')

    def test_units_and_complete_steps(self):
        for level, q in samples('geometry-area'):
            self.assertIn(' cm', q['prompt_fr'])
            self.assertTrue(all(c['label'].endswith('cm²') for c in q['choices']), q['choices'])
            self.assertIn('cm²', q['explanation_fr'].splitlines()[-1])
            if 'triangle' in q['prompt_fr']:
                self.assertIn('côtés de l’angle droit', q['prompt_fr'])
                self.assertRegex(q['explanation_fr'], r'÷ 2 = \d')
        for level, q in samples('geometry-perimeter'):
            self.assertTrue(all(c['label'].endswith(' cm') for c in q['choices']), q['choices'])
            if 'rectangle' in q['prompt_fr']:
                self.assertRegex(q['explanation_fr'], r'2 × \d+ = \d+')

    def test_key_is_accepted_and_unique(self):
        for slug in ('geometry-area', 'geometry-perimeter'):
            for level, q in samples(slug, runs=40):
                right = correct_choice(q)
                labels = [c['label'] for c in q['choices']]
                self.assertEqual(len(labels), len(set(labels)))
                self.assertEqual(right['label'], q['correct_answers'][0])

    def test_count_sides_difficulty_is_monotonic(self):
        ranges = {'easy': (3, 4), 'medium': (5, 6), 'hard': (7, 10)}
        for level, q in samples('count-sides'):
            lo, hi = ranges[level]
            self.assertTrue(lo <= int(q['correct_answers'][0]) <= hi, level)


class TriangleCircleTests(SimpleTestCase):
    def test_equilateral_never_offers_isosceles(self):
        """An equilateral triangle is also isosceles: two defensible answers otherwise."""
        seen = False
        for level, q in samples('g6-triangle-type', runs=150):
            if correct_choice(q)['label'] == 'équilatéral':
                seen = True
                self.assertNotIn('isocèle, non rectangle', [c['label'] for c in q['choices']])
            for c in q['choices']:
                if not c['correct']:
                    self.assertTrue(c['feedback_fr'], c)
        self.assertTrue(seen)

    def test_scalene_drawings_are_clearly_not_right(self):
        from .generators.geometry_plus import _triangle_of
        for kind in ('scal', 'iso', 'equi'):
            for _ in range(60):
                pts = _triangle_of(kind)[0]
                for i in range(3):
                    a, b, c = pts[i], pts[(i + 1) % 3], pts[(i + 2) % 3]
                    v1, v2 = (b[0] - a[0], b[1] - a[1]), (c[0] - a[0], c[1] - a[1])
                    cos = (v1[0] * v2[0] + v1[1] * v2[1]) / (math.hypot(*v1) * math.hypot(*v2))
                    self.assertGreaterEqual(abs(math.degrees(math.acos(cos)) - 90), 15, (kind, pts))

    def test_diameter_is_never_contrasted_with_chord(self):
        seen = False
        for level, q in samples('g6-circle-parts', levels=('easy',), runs=200):
            right = correct_choice(q)
            if right['label'] == 'diamètre':
                seen = True
                self.assertNotIn('corde', [c['label'] for c in q['choices']])
            self.assertNotIn('sans passer par le centre', q['explanation_fr'])
            self.assertTrue(all(c['feedback_fr'] for c in q['choices'] if not c['correct']))
        self.assertTrue(seen)


class LinesTests(SimpleTestCase):
    @staticmethod
    def _slopes(q):
        lines = [m for m in q['shape_data'][0]['marks'] if m['type'] == 'line']
        return [(m['y2'] - m['y1'], m['x2'] - m['x1']) for m in lines]

    def test_parallel_lines_are_never_both_horizontal(self):
        """« horizontales » is a distractor: the drawing must never make it true."""
        seen = 0
        for level, q in samples('g4-lines', runs=150):
            if not q['shape_data']:
                continue
            self.assertEqual(q['shape_data'][0]['type'], 'canvas')
            slopes = self._slopes(q)
            self.assertEqual(len(slopes), 2)
            self.assertFalse(all(abs(dy) < 1 for dy, dx in slopes), f'{level}: both lines horizontal')
            if correct_choice(q)['label'] == 'parallèles':
                seen += 1
                (dy1, dx1), (dy2, dx2) = slopes
                self.assertAlmostEqual(math.atan2(dy1, dx1) % math.pi, math.atan2(dy2, dx2) % math.pi, places=1)
        self.assertGreater(seen, 20)

    def test_hard_has_varied_orientations(self):
        angles = set()
        for level, q in samples('g4-lines', levels=('hard',), runs=100):
            if q['shape_data']:
                dy, dx = self._slopes(q)[0]
                angles.add(round(math.degrees(math.atan2(dy, dx))) // 10)
        self.assertGreater(len(angles), 4)


class QuadrilateralTests(SimpleTestCase):
    def test_every_riddle_describes_exactly_one_kind(self):
        """« Donne le nom le plus précis » is only fair when no more precise name fits the clues."""
        for kind, q in G4.QUADS.items():
            for d_fr, d_en, satisfying in q['defs']:
                self.assertEqual(len(satisfying), 1, d_fr)

    def test_trapezoid_definition_is_inclusive(self):
        self.assertEqual(G4.QUADS['trapezoid']['covers'], {G4.SQ, G4.RECT, G4.RHO, G4.PARA, G4.TRAP})
        for slug in ('g4-quadrilateral-match', 'g4-quadrilateral-riddle', 'g4-quadrilateral-name'):
            for level, q in samples(slug, runs=40):
                t = texts(q) + ' '.join(p['left'] for p in q.get('pairs') or [])
                self.assertNotIn('une seule paire de côtés parallèles', t, slug)
                self.assertNotIn('exactly one pair of parallel sides', t, slug)

    def test_match_explains_by_elimination(self):
        for level, q in samples('g4-quadrilateral-match', runs=40):
            if 'trapèze' in [p['right'] for p in q['pairs']]:
                self.assertIn('au moins une paire', q['explanation_fr'])

    def test_riddle_explanation_does_not_copy_the_riddle(self):
        for level, q in samples('g4-quadrilateral-riddle', levels=('easy', 'medium'), runs=40):
            riddle = q['prompt_fr'].split(' Qui suis-je')[0]
            self.assertNotIn(riddle, q['explanation_fr'])


# ── time ─────────────────────────────────────────────────────────────────────

class TimeOfDayAnswerTests(SimpleTestCase):
    def test_end_time_is_not_a_duration(self):
        for level, q in samples('g4-end-time'):
            self.assertNotEqual(q['answer_type'], 'duration')
            spec = input_spec(q['answer_type'], 'fr')
            self.assertNotIn('min', spec['placeholder'] + spec['hint'])
            h, m = re.match(r'(\d+) h (\d\d)$', q['correct_answers'][0]).groups()
            for typed in (f'{h} h {m}', f'{h}h{m}', f'{h}:{m}', f'{h} h {m} min'):
                self.assertTrue(check_answer(typed, q['correct_answers'], q['answer_type']), typed)
            self.assertFalse(check_answer(f'{int(h) * 60 + int(m)} min', q['correct_answers'], q['answer_type']))
            self.assertIn('60 minutes ou plus', q['hint_fr'])

    def test_clock_schedule_states_the_period_and_types_times(self):
        for level, q in samples('g5-clock-schedule'):
            self.assertRegex(q['prompt_fr'], r"c'est (le matin|l'après-midi|le soir)")
            if 'À quelle heure' in q['prompt_fr']:
                self.assertEqual(q['answer_type'], 'text')
            else:          # time left: computed from the clock reading and a given end time
                self.assertRegex(q['prompt_fr'], r'se terminera à \*\*\d+ h \d\d\*\*')
            first = q['explanation_fr'].splitlines()[0]
            if re.search(r'→ (1[89]|2\d) h', first):
                self.assertIn('du soir', first)
                self.assertNotIn("de l'après-midi", first)

    def test_planning_accepts_only_24h(self):
        for level, q in samples('g6-clock-planning'):
            if q['answer_type'] == 'duration':
                self.assertNotIn('il y a', q['prompt_fr'])        # time left: from a given end time
                continue
            self.assertEqual(q['answer_type'], 'text')
            h, m = re.match(r'(\d+) h (\d\d)$', q['correct_answers'][0]).groups()
            self.assertTrue(check_answer(f'{h}:{m}', q['correct_answers'], 'text'))
            if int(h) > 12:
                self.assertFalse(check_answer(f'{int(h) - 12} h {m}', q['correct_answers'], 'text'))

    def test_planning_hard_schedule_is_a_list(self):
        for level, q in samples('g6-clock-planning', levels=('hard', 'medium')):
            if 'pause' in q['prompt_fr']:
                self.assertEqual(len(q['bullets']), 3)

    def test_clock_24h_period_labels(self):
        for level, q in samples('g4-clock-24h', runs=150):
            h = int(q['correct_answers'][0].split(' h ')[0])
            p = q['prompt_fr']
            if h >= 18:
                self.assertIn('du soir', p)
            elif h >= 12:
                self.assertIn("de l'après-midi", p)
            elif h >= 5:
                self.assertIn('du matin', p)
            else:
                self.assertIn('de la nuit', p)
            self.assertNotIn('avant-midi', p)
            if h != 0:
                self.assertNotIn('minuit', q['hint_fr'])

    def test_time_units_state_the_year_and_keep_the_hard_step(self):
        for level, q in samples('g4-time-units'):
            if re.search(r'\*\*\d+ ans\*\*', q['prompt_fr']) and 'jours' in q['prompt_fr']:
                self.assertIn('365 jours par année', q['prompt_fr'])
            for big in ('168', '1440', '1 440'):
                self.assertNotIn(big, q['hint_fr'])


# ── measurement ──────────────────────────────────────────────────────────────

class MeasurementTests(SimpleTestCase):
    def test_jug_hint_never_gives_the_mark_value(self):
        for level, q in samples('g3-capacity-estimate', levels=('medium',), runs=150):
            ans = int(q['correct_answers'][1])
            self.assertNotIn('vaut', q['hint_fr'].split('?')[0])
            self.assertNotRegex(q['hint_fr'], r'\b\d+ mL\.')
            self.assertNotIn(str(ans), q['hint_fr'])
            self.assertIn('pichet gradué', q['prompt_fr'])

    def test_capacity_typography(self):
        for level, q in samples('g3-capacity-estimate', levels=('easy',)):
            self.assertNotRegex(q['prompt_fr'] + q['explanation_fr'], r'\b\d{4,} mL')
            self.assertNotIn('verre contient 500', q['prompt_fr'])

    def test_volume_hint_never_states_the_tested_equivalence(self):
        for level, q in samples('g6-volume-units', levels=('hard',), runs=150):
            for fact in ('1 cm³ contient 1 mL', '1 dm³ contient', '= 1 L', '1000 cm³', '1 000 cm³'):
                self.assertNotIn(fact, q['hint_fr'])
            m = re.search(r'\*\*([\d  ,]+) (?:dm³|cm³|L) = \?', q['prompt_fr'])
            if m:
                self.assertNotEqual(m.group(1).replace(' ', ''), q['correct_answers'][0])
            self.assertTrue(check_answer(q['correct_answers'][0], q['correct_answers'], q['answer_type']))


# ── probability ──────────────────────────────────────────────────────────────

class ProbabilityTests(SimpleTestCase):
    def test_simulation_explanation_fits_the_gap(self):
        for level, q in samples('g5-simulation', levels=('easy',), runs=150):
            t, got = map(int, re.search(r'pièce (\d+) fois.*obtient (\d+) piles', q['prompt_fr']).groups())
            gap = abs(got - t // 2)
            self.assertLessEqual(gap, 2 if t == 10 else 3)
            if gap > 1:
                self.assertNotIn('petit écart', q['explanation_fr'])
            self.assertTrue(all(c['feedback_fr'] for c in q['choices'] if not c['correct']))

    def test_spinner_colours_agree_with_parts(self):
        bad = re.compile(r'\b(?:1 part (?:bleu|vert)\b|[2-9] parts (?:rouge|bleu|vert|jaune|bleue|verte)\b)')
        for level, q in samples('g4-compare-likelihood', levels=('easy',), runs=150):
            self.assertIsNone(bad.search(q['explanation_fr']), q['explanation_fr'])

    def test_compare_bags_has_no_duplicate_option(self):
        for level, q in samples('g4-compare-likelihood', levels=('hard',), runs=60):
            self.assertNotIn('Le sac qui a le plus de billes', [c['label'] for c in q['choices']])
            self.assertTrue(all(c['feedback_fr'] for c in q['choices'] if not c['correct']))

    def test_independence_hint_does_not_state_the_principle(self):
        seen_compare = False
        for level, q in samples('g4-independence', runs=120):
            for give_away in ('ne se souvient pas', 'comme au début', 'toujours 6 faces', 'toujours 2 côtés'):
                self.assertNotIn(give_away, q['hint_fr'])
            seen_compare |= 'changent-elles' in q['prompt_fr']
        self.assertTrue(seen_compare)

    def test_list_outcomes_hints_and_explanations(self):
        for level, q in samples('g3-list-outcomes', levels=('hard',), runs=100):
            self.assertNotIn('PF et FP', q['hint_fr'])
            self.assertNotIn('double', q['hint_fr'])
            if 'trois pièces' in q['prompt_fr']:
                for o in ('PPP', 'PPF', 'PFP', 'PFF', 'FPP', 'FPF', 'FFP', 'FFF'):
                    self.assertIn(o, q['explanation_fr'])

    def test_tree_uses_quebec_clothing_words(self):
        for level, q in samples('g5-tree-diagram', runs=100):
            self.assertNotRegex(q['prompt_fr'], r'\bun bas\b')


# ── résolution level ─────────────────────────────────────────────────────────

class ResolutionTests(SimpleTestCase):
    def test_diver_stays_under_water(self):
        for _ in range(400):
            q = signed_story(6)
            if 'plongeur' in q['prompt_fr']:
                self.assertTrue(q['correct_answers'][0].startswith(('−', '-')), q['correct_answers'])

    def test_fraction_steps_are_true_equalities(self):
        for _ in range(300):
            q = fraction_of(3)
            self.assertNotRegex(q['explanation_fr'], r'\d+/\d+ = \d+ × ')

    def test_fraction_to_decimal_practises_decimals(self):
        for _ in range(100):
            q = generator_for('fraction-to-decimal', 'resolution')('resolution')
            self.assertEqual(q['answer_type'], 'decimal')
            self.assertTrue(check_answer(q['correct_answers'][0], q['correct_answers'], 'decimal'))

    def test_money_answers_accept_the_suggested_format(self):
        for _ in range(200):
            q = decimal_shopping(5)
            if q['answer_type'] == 'money':
                fr = q['correct_answers'][0].replace(' $', '')
                self.assertIn(fr, q['correct_answers'])
                for typed in (fr, fr + ' $', fr.replace(',', '.')):
                    self.assertTrue(check_answer(typed, q['correct_answers'], 'money'), typed)

    def test_powers_accept_units(self):
        for _ in range(100):
            q = powers_story(6)
            unit_answers = [a for a in q['correct_answers'] if not a.isdigit()]
            self.assertTrue(unit_answers)
            for a in unit_answers:
                self.assertTrue(check_answer(a, q['correct_answers'], 'integer'), a)

    def test_schedule_end_times_are_times_of_day(self):
        random.seed(3)
        for _ in range(200):
            q = schedule(4)
            if 'À quelle heure' in q['prompt_fr']:
                self.assertEqual(q['answer_type'], 'text')
                self.assertIn('(ex. 14 h 30)', q['prompt_fr'])
                h, m = re.match(r'(\d+) h (\d\d)$', q['correct_answers'][0]).groups()
                self.assertTrue(check_answer(f'{h}h{m}', q['correct_answers'], 'text'))
                self.assertFalse(check_answer(f'{int(h) * 60 + int(m)} min', q['correct_answers'], 'text'))

    def test_time_of_day_helper(self):
        ans = clock.time_of_day_answers(9 * 60 + 5)
        for typed in ('9 h 05', '09 h 05', '9h05', '9:05', '9 h 5', '09:05'):
            self.assertTrue(check_answer(typed, ans, 'text'), typed)
        self.assertFalse(check_answer('545 min', ans, 'text'))
        self.assertFalse(check_answer('21 h 05', ans, 'text'))
        self.assertTrue(check_answer('9 h 05', clock.time_of_day_answers(21 * 60 + 5, also_12h=True), 'text'))
