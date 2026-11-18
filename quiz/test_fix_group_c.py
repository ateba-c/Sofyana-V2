"""
Regression tests for the review-round findings fixed by group C (2026-11):
operations, decimals, fractions, grade-6 strategies / multiplication / integers,
grade-5 measurement and the shared scenario data.

Each test pins one defect the reviewers found, so it cannot come back.
"""
import random
import re
from fractions import Fraction

from django.test import SimpleTestCase

from .generators import GENERATORS
from .generators import scenarios as sc
from .generators.operations_plus import _fr_number_words

LEVELS = ('easy', 'medium', 'hard')
RUNS = 120


def _samples(slug, levels=LEVELS, runs=RUNS):
    for lv in levels:
        for _ in range(runs):
            yield lv, GENERATORS[slug](lv)


def _correct(q):
    return next(c for c in q['choices'] if c['correct'])


def _last_line(text):
    return text.strip().split('\n')[-1]


def _int(s):
    return int(''.join(ch for ch in str(s) if ch.isdigit()))


class OperationsTests(SimpleTestCase):
    def test_story_meaning_elides_que_and_de(self):
        for _, q in _samples('g3-story-meaning'):
            text = q['prompt_fr'] + ' ' + q['explanation_fr'] + ' ' + q['hint_fr']
            self.assertNotRegex(text, r"\bque [AEIOUHÉÈÀÂÎÔÛaeiouhéèàâîôû]", text)
            self.assertNotRegex(text, r"\bde [aeiouhéè]\w", text)

    def test_story_meaning_hint_does_not_say_subtract_when_the_larger_amount_is_asked(self):
        found = 0
        for _, q in _samples('g3-story-meaning', ('medium', 'hard'), runs=300):
            if re.search(r'en a \d+ de plus', q['prompt_fr']):          # « Hugo en a 431 de plus que Léa »
                found += 1
                self.assertNotIn('différence', q['hint_fr'])
                self.assertNotIn('écart', q['hint_fr'])
        self.assertGreater(found, 0)

    def test_story_meaning_explanation_ends_with_a_sentence_giving_the_answer(self):
        for _, q in _samples('g3-story-meaning'):
            last = _last_line(q['explanation_fr'])
            self.assertIn(q['correct_answers'][0], last)
            self.assertGreater(len(q['explanation_fr'].split('\n')), 2)

    def test_expression_for_story_asks_the_question(self):
        for _, q in _samples('g5-expression-for-story'):
            self.assertRegex(q['prompt_fr'], r'\*\*Combien [^*]+\?\*\*')
            self.assertNotIn('que I', q['hint_fr'] + q['prompt_fr'])

    def test_arrays_strategy_explanation_ends_on_the_missing_factor(self):
        for _, q in _samples('g4-arrays', ('medium', 'hard')):
            if 'Léa fait' in q['prompt_fr']:
                self.assertEqual(_last_line(q['explanation_fr']), f"Il manque {q['correct_answers'][0]}.")

    def test_french_number_words_cent_before_mille(self):
        self.assertEqual(_fr_number_words(500_684), 'cinq cent mille six cent quatre-vingt-quatre')
        self.assertEqual(_fr_number_words(200_000), 'deux cent mille')
        self.assertEqual(_fr_number_words(300_200), 'trois cent mille deux cents')
        self.assertEqual(_fr_number_words(80_000), 'quatre-vingt mille')
        self.assertEqual(_fr_number_words(1_080), 'mille quatre-vingts')
        for _, q in _samples('g6-write-large-number'):
            self.assertNotRegex(q['prompt_fr'], r'(cents|vingts) mille')

    def test_times_tables_hint_never_states_the_zero_rule_and_hard_is_not_trivial(self):
        for lv, q in _samples('g4-times-tables', runs=200):
            self.assertNotIn('donne toujours 0', q['hint_fr'])
            self.assertNotIn('on ajoute un 0', q['hint_fr'])
            if lv == 'hard':
                nums = [int(x) for x in re.findall(r'\d+', q['prompt_fr'])]
                parts = nums[:2] if '×' in q['prompt_fr'] else [nums[1], int(q['correct_answers'][0])]
                self.assertFalse({0, 1, 10} & set(parts), q['prompt_fr'])

    def test_powers_hint_does_not_write_out_the_product(self):
        for _, q in _samples('g6-powers'):
            self.assertNotRegex(q['hint_fr'], r'\d+ × \d+')


class DecimalsTests(SimpleTestCase):
    def test_round_decimal_stays_within_hundredths_and_never_truncates(self):
        for _, q in _samples('g4-round-decimal'):
            self.assertNotIn('Tronque', q['prompt_fr'])
            for num in re.findall(r'\d+,(\d+)', q['prompt_fr']):
                self.assertLessEqual(len(num), 2, q['prompt_fr'])
            self.assertRegex(q['explanation_fr'], r'Le chiffre des (dixièmes|centièmes) est \d')

    def test_decimal_grid_agreement(self):
        for _, q in _samples('g4-decimal-grid'):
            text = q['explanation_fr']
            self.assertNotRegex(text, r'\b1 (lignes|carrés|dixièmes|centièmes)\b', text)
            self.assertNotRegex(text, r'\b0 (ligne|carré)', text)
            self.assertEqual(len(q['correct_answers']), len(set(q['correct_answers'])))

    def test_decimal_equivalence_hint_does_not_give_the_zero_rule(self):
        for _, q in _samples('g4-decimal-equivalence'):
            self.assertNotIn('ne change pas la valeur', q['hint_fr'])
            self.assertNotRegex(q['explanation_fr'], r'\b1 dixièmes')

    def test_choose_notation_has_one_situation_and_no_mapping_in_hint(self):
        for _, q in _samples('g6-choose-notation'):
            self.assertEqual(q['q_type'], 'multiple_choice')
            self.assertEqual(sum(c['correct'] for c in q['choices']), 1)
            self.assertNotIn('→', q['hint_fr'])
            labels = [c['label'] for c in q['choices']]
            self.assertEqual(len(labels), len(set(labels)))

    def test_decimal_properties_commutativity_is_not_a_copy_task(self):
        for _, q in _samples('g5-decimal-properties', ('easy',)):
            self.assertNotRegex(q['prompt_fr'], r'= \d+ × \?')


class FractionsTests(SimpleTestCase):
    def test_benchmark_never_asks_about_one_half_itself_and_mixes_categories(self):
        seen = set()
        for lv, q in _samples('g4-fraction-benchmark'):
            self.assertNotIn('**1/2**', q['prompt_fr'])
            self.assertTrue(all(c['feedback_fr'] for c in q['choices'] if not c['correct']))
            if lv == 'easy':
                seen.add(_correct(q)['label'])
        self.assertTrue({'entre 0 et ½', 'entre ½ et 1'} <= seen)

    def test_fraction_meanings_hint_and_agreement(self):
        for _, q in _samples('g5-fraction-meanings'):
            self.assertNotIn('n/d', q['hint_fr'])
            self.assertNotRegex(q['prompt_fr'], r'\*\*1\*\* \w+s\b')
            self.assertNotIn('Quelle division', q['prompt_fr'])


class Grade6Tests(SimpleTestCase):
    def test_partial_product_explanation_ends_on_the_partial_product(self):
        for _, q in _samples('g6-partial-products'):
            self.assertEqual(_int(_last_line(q['explanation_fr']).split('=')[-1]), int(q['correct_answers'][0]))

    def test_rate_estimate_is_close_to_the_exact_value(self):
        for _ in range(400):
            random.seed(_)
            q = GENERATORS['g6-rate-problem']('easy')
            nums = [int(x) for x in re.findall(r'\*\*([\d  ]+)', q['prompt_fr'].replace(' ', ''))[:1]]
            rate = nums[0]
            per = re.search(r'en \*\*(.+?)\*\*', q['prompt_fr']).group(1)
            count = {'1 semaine': 7, '2 semaines': 14, '3 semaines': 21, '1 heure': 60, '1 jour': 24, '1 minute': 60,
                     '1 h 30 min': 90}.get(per) or int(per.split()[0])
            exact, key = rate * count, _int(_correct(q)['label'])
            self.assertLess(abs(key - exact) / exact, 0.35, q['prompt_fr'])
            for c in q['choices']:
                if not c['correct']:
                    v = _int(c['label'])
                    self.assertFalse(key / 3 < v < key * 3, (q['prompt_fr'], c['label']))

    def test_rate_hard_extra_fact_comes_from_the_same_story(self):
        generic = {f[0].split('{')[0] for f in sc.DISTRACTOR_FACTS}
        for _, q in _samples('g6-rate-problem', ('hard',)):
            for g in generic:
                self.assertNotIn(g, q['prompt_fr'])

    def test_scenarios_are_realistic(self):
        for c in sc.COMPARATIVES:
            self.assertNotIn('m/h', c['unit'])
            self.assertNotIn('m/h', c['fact_fr'])
        for f in sc.DISTRACTOR_FACTS:
            self.assertNotRegex(f[0], r'\bm/h')
        animals = ('éléphant', 'baleine', 'rhinocéros', 'hippopotame')
        mass = next(c for c in sc.COMPARATIVES if c['attr_fr'] == 'masse')
        self.assertFalse(any(a in s for s, _ in mass['subjects'] for a in animals))

    def test_comparative_explanation_names_the_key_phrase_and_the_unused_fact(self):
        for lv, q in _samples('g6-comparative-phrase'):
            # round 3: no « keyword → operation » rule; the first line says who has the larger value
            self.assertRegex(q['explanation_fr'].split('\n')[0], r' est (\d+ fois )?plus (grande?|petite?) pour ')
            if lv == 'hard':
                self.assertIn('ne sert pas', q['explanation_fr'])
            self.assertNotIn('m/h', q['prompt_fr'])

    def test_relevant_info_hard_uses_a_same_topic_fact(self):
        generic = [f[0].split('{')[0] for f in sc.DISTRACTOR_FACTS]
        for _, q in _samples('g6-relevant-info', ('hard',)):
            self.assertFalse(any(_correct(q)['label'].startswith(g) for g in generic), _correct(q)['label'])

    def test_extreme_choices_are_not_sorted(self):
        sorted_runs = 0
        for _, q in _samples('g6-extreme', runs=100):
            vals = [_int(c['label']) for c in q['choices']]
            sorted_runs += vals in (sorted(vals), sorted(vals, reverse=True))
            self.assertNotIn('les nombres de', q['prompt_fr'])
        self.assertLess(sorted_runs, 30)

    def test_who_is_right_data_explanation_concludes(self):
        for _, q in _samples('g5-who-is-right-data'):
            self.assertTrue(_last_line(q['explanation_fr']).startswith('Donc : '))
            self.assertNotIn('Dans le diagramme, la bande', q['prompt_fr'])


class IntegerTests(SimpleTestCase):
    def test_integer_compare_offers_only_lt_eq_gt(self):
        for _, q in _samples('g6-integer-compare'):
            self.assertEqual([c['label'] for c in q['choices']], ['<', '=', '>'])
            self.assertEqual(sum(c['correct'] for c in q['choices']), 1)
            self.assertNotRegex(q['prompt_fr'], r'plongeur est à \d')        # no diver above the sea

    def test_integer_read_hint_and_contexts(self):
        for _, q in _samples('g6-integer-read'):
            self.assertNotIn('se lit', q['hint_fr'])
            m = re.search(r'un avion à ([\d  ]+) m', q['prompt_fr'] + ' ' + ' '.join(c['label'] for c in q['choices']))
            if m:
                self.assertGreaterEqual(_int(m.group(1)), 1000)
            m = re.search(r'un plongeur à (\d+) m', q['prompt_fr'] + ' ' + ' '.join(c['label'] for c in q['choices']))
            if m:
                self.assertLessEqual(int(m.group(1)), 40)
            self.assertNotIn('Un nombre décimal', [c['label'] for c in q['choices']])

    def test_thermometer_reading_is_never_on_the_end_of_the_scale(self):
        for lv, q in _samples('g6-integer-thermometer'):
            for sh in q['shape_data']:
                if sh.get('type') == 'thermometer':
                    self.assertTrue(sh['min_temp'] < sh['temp'] < sh['max_temp'], sh)
                    if sh.get('minor'):
                        self.assertEqual(sh['temp'] % sh['minor'], 0, sh)


class MeasurementTests(SimpleTestCase):
    def test_temperature_hint_has_no_fixed_example(self):
        for _, q in _samples('g5-temperature', ('hard',)):
            self.assertNotRegex(q['hint_fr'], r'−\d')

    def test_mass_convert_hint_is_not_the_answer_and_numbers_are_grouped(self):
        for _, q in _samples('g5-mass-convert'):
            self.assertNotIn('Convertis **1 kg**', q['prompt_fr'])
            self.assertNotRegex(q['hint_fr'], r'\d')
            self.assertNotRegex(q['prompt_fr'] + q['explanation_fr'], r'\d{4}')
