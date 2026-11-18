"""
Regression tests for the review fixes on the arithmetic / fraction / comparison /
conversion generators (decimal-*, multiply, fraction-*, compare-*, convert-*, g5-*).
"""
import random
import re
from fractions import Fraction

from django.test import SimpleTestCase

from quiz.answers import check_answer, parse_number
from quiz.generators import GENERATORS
from quiz.generators.g5_arithmetic import _long_division

SLUGS = ['decimal-add', 'decimal-subtract', 'decimal-multiply', 'decimal-divide', 'multiply',
         'fraction-add', 'fraction-subtract', 'fraction-multiply', 'fraction-divide',
         'compare-decimal', 'compare-fraction', 'compare-int', 'compare-mixed',
         'g5-decimal-div', 'g5-decimal-mult', 'g5-div-decimal',
         'convert-length', 'convert-mass', 'convert-volume']
LEVELS = ('easy', 'medium', 'hard')
DECIMAL_SLUGS = {'decimal-add', 'decimal-subtract', 'decimal-multiply', 'decimal-divide',
                 'compare-decimal', 'compare-mixed', 'convert-length', 'convert-mass', 'convert-volume'}

_VOUS = re.compile(r'\b(Calculez|Comparez|Choisissez|choisissez|Rangez|Convertissez|Donnez|Divisez|Multipliez|'
                   r'Associez|Pensez|Trouvez|Additionnez|Soustrayez|Écrivez|Alignez|vous)\b')


def _samples(slug, levels=LEVELS, n=40):
    for level in levels:
        for i in range(n):
            random.seed(1000 * i + len(level))
            yield level, GENERATORS[slug](level)


def _fr_texts(q):
    out = [q.get('prompt_fr', ''), q.get('hint_fr', ''), q.get('explanation_fr', '')]
    out += [c.get('label', '') for c in q.get('choices') or []]
    out += [i.get('label', '') for i in q.get('items') or []]
    out += [p.get(k, '') for p in q.get('pairs') or [] for k in ('left', 'right')]
    return out


def _en_texts(q):
    out = [q.get('prompt_en', ''), q.get('hint_en', ''), q.get('explanation_en', '')]
    out += [c.get('label_en', c.get('label', '')) for c in q.get('choices') or []]
    out += [i.get('label_en', i.get('label', '')) for i in q.get('items') or []]
    out += [p.get(k + '_en', p.get(k, '')) for p in q.get('pairs') or [] for k in ('left', 'right')]
    return out


class FrenchFormTests(SimpleTestCase):
    def test_french_uses_tu_never_vous(self):
        for slug in SLUGS:
            for level, q in _samples(slug, n=15):
                for t in _fr_texts(q):
                    self.assertIsNone(_VOUS.search(str(t)), (slug, level, t))

    def test_french_decimals_use_a_comma_and_english_a_point(self):
        for slug in DECIMAL_SLUGS | {'g5-decimal-div', 'g5-decimal-mult', 'g5-div-decimal'}:
            for level, q in _samples(slug):
                for t in _fr_texts(q):
                    self.assertIsNone(re.search(r'\d\.\d', str(t)), (slug, level, t))
                for t in _en_texts(q):
                    self.assertIsNone(re.search(r'\d,\d', str(t)), (slug, level, t))

    def test_no_python_number_formats(self):
        for slug in SLUGS:
            for level, q in _samples(slug, n=20):
                for t in _fr_texts(q) + _en_texts(q):
                    self.assertIsNone(re.search(r'\de[+-]\d', str(t)), (slug, level, t))
                # prompts and choices never pad with « ,0 » (explanations may show « 45,0 = 45 »)
                shown = [q['prompt_fr'], q['prompt_en']] + [c['label'] for c in q.get('choices') or []]
                for t in shown:
                    self.assertIsNone(re.search(r'\d[.,]0\b(?!\d)', str(t)), (slug, level, t))

    def test_thousands_are_grouped(self):
        for slug in ('convert-length', 'convert-mass', 'multiply', 'compare-int'):
            for level, q in _samples(slug, ('hard',)):
                for t in _fr_texts(q):
                    self.assertIsNone(re.search(r'(?<![\d,.])\d{4,}(?![\d,.])', str(t)), (slug, t))


class AnswerKeyTests(SimpleTestCase):
    def test_explanation_ends_with_the_key(self):
        for slug in SLUGS:
            for level, q in _samples(slug):
                if q['q_type'] not in ('multiple_choice', 'text_input'):
                    continue
                key = q['correct_answers'][0]
                for lang in ('fr', 'en'):
                    last = q[f'explanation_{lang}'].strip().splitlines()[-1].replace('**', '')
                    kv = parse_number(key)
                    if kv is None:                              # comparison symbol
                        self.assertIn(f' {key} ', last, (slug, last))
                    else:
                        tail = last.split('=')[-1].strip()
                        self.assertEqual(parse_number(tail), kv, (slug, level, last, key))

    def test_no_two_choices_with_the_same_value_and_no_filler(self):
        for slug in SLUGS:
            for level, q in _samples(slug):
                labels = [c['label'] for c in q.get('choices') or []]
                if not labels or not all(parse_number(l) is not None for l in labels):
                    continue
                values = [parse_number(l) for l in labels]
                self.assertEqual(len(set(values)), len(values), (slug, level, labels))
                self.assertTrue(all(v > 0 for v in values), (slug, labels))
                self.assertFalse(any(c.get('error_type') == 'distractor' for c in q['choices']), (slug, labels))
                self.assertEqual(sum(c['correct'] for c in q['choices']), 1)

    def test_fraction_choices_are_fractions_near_the_answer(self):
        for slug in ('fraction-add', 'fraction-subtract', 'fraction-multiply'):
            for level, q in _samples(slug, ('easy',)):
                for c in q['choices']:
                    self.assertLessEqual(parse_number(c['label']), 4, (slug, c['label']))

    def test_typed_keys_are_accepted(self):
        for slug in SLUGS:
            for level, q in _samples(slug, n=15):
                if q['q_type'] == 'text_input':
                    self.assertTrue(check_answer(q['correct_answers'][0], q['correct_answers'], q.get('answer_type')))

    def test_decimal_answers_accept_both_separators(self):
        for slug in ('decimal-add', 'decimal-subtract', 'decimal-multiply', 'decimal-divide'):
            for level, q in _samples(slug):
                key = q['correct_answers'][0]
                for form in (key, key.replace(',', '.'), key.replace(' ', '')):
                    self.assertTrue(check_answer(form, q['correct_answers'], 'decimal'), (slug, form))


class SkillSpecificTests(SimpleTestCase):
    def test_compare_decimal_hard_keeps_trailing_zeros(self):
        seen_equal = False
        for level, q in _samples('compare-decimal', ('hard',), n=80):
            if q['q_type'] != 'multiple_choice':
                continue
            m = re.search(r'Compare : (\S+) __ (\S+) ', q['prompt_fr'])
            self.assertNotEqual(m.group(1), m.group(2), q['prompt_fr'])
            seen_equal |= q['correct_answers'] == ['=']
        self.assertTrue(seen_equal)

    def test_compare_symbol_is_right(self):
        for slug in ('compare-decimal', 'compare-fraction', 'compare-int', 'compare-mixed'):
            for level, q in _samples(slug):
                if q['q_type'] != 'multiple_choice':
                    continue
                m = re.search(r'Compare: (.+?) __ (.+?) —', q['prompt_en'])
                a, b = (parse_number(x) for x in m.groups())
                sym = '<' if a < b else '>' if a > b else '='
                self.assertEqual(q['correct_answers'], [sym], q['prompt_en'])

    def test_orderings_have_distinct_values_and_no_negatives(self):
        for slug in ('compare-decimal', 'compare-fraction', 'compare-int', 'compare-mixed'):
            for level, q in _samples(slug, n=60):
                if q['q_type'] != 'ordering':
                    continue
                vals = [parse_number(i.get('label_en', i['label'])) for i in q['items']]
                self.assertEqual(len(set(vals)), len(vals), q['items'])
                self.assertTrue(all(v > 0 for v in vals), q['items'])
                order = [parse_number(i.get('label_en', i['label'])) for i in sorted(q['items'], key=lambda i: i['order'])]
                self.assertIn(order, (sorted(order), sorted(order, reverse=True)))

    def test_fraction_add_subtract_denominators_are_multiples(self):
        for slug in ('fraction-add', 'fraction-subtract'):
            for level, q in _samples(slug):
                d1, d2 = sorted(int(d) for d in re.findall(r'/(\d+)', q['prompt_en']))
                self.assertEqual(d2 % d1, 0, q['prompt_en'])

    def test_fraction_explanations_show_the_conversion(self):
        for level, q in _samples('fraction-add', ('medium', 'hard')):
            self.assertIn(' = (', q['explanation_fr'])
            self.assertNotIn('dénominateur commun pour', q['explanation_fr'])

    def test_fraction_divide_stays_in_primary_scope(self):
        for level, q in _samples('fraction-divide'):
            a, b = re.search(r'Calculate: (\S+) ÷ (\S+)', q['prompt_en']).groups()
            self.assertFalse('/' in a and '/' in b, q['prompt_en'])       # never fraction ÷ fraction
            self.assertNotIn('inverse', q['explanation_fr'])

    def test_conversion_explanation_divides_when_hint_divides(self):
        for slug in ('convert-length', 'convert-mass', 'convert-volume'):
            for level, q in _samples(slug):
                if q['q_type'] != 'text_input':
                    continue
                self.assertNotIn('0,001', q['explanation_fr'])
                if 'divise' in q['explanation_fr']:
                    self.assertIn('÷', q['explanation_fr'])

    def test_conversion_match_hint_does_not_list_the_pairs(self):
        for slug in ('convert-length', 'convert-mass', 'convert-volume'):
            for level, q in _samples(slug):
                if q['q_type'] == 'mix_match':
                    for p in q['pairs']:
                        self.assertNotIn(p['right'], q['hint_fr'])

    def test_multiply_explanation_uses_these_numbers(self):
        for level, q in _samples('multiply', ('easy',)):
            self.assertNotIn('dizaines', q['explanation_fr'].split('\n')[0])
            self.assertNotIn('produits partiels', q['explanation_fr'])
        for level, q in _samples('multiply', ('hard',)):
            a, b = re.search(r'(\d+) × (\d+)', q['prompt_en']).groups()
            self.assertNotEqual(q['hint_fr'], f'Multiplie {a} par {b}.')

    def test_long_division_agreement_and_zero_only_when_needed(self):
        fr, en, _, _ = _long_division(195, 1, 5)          # 19,5 ÷ 5 = 3,9
        self.assertNotIn('(on ajoute un 0)', '\n'.join(fr))
        fr, en, _, _ = _long_division(76, 1, 4)           # 7,6 ÷ 4 = 1,9 : « 1 dixième », not « 1 dixièmes »
        text = '\n'.join(fr)
        self.assertIsNone(re.search(r'\b1 (dixièmes|centièmes)', text), text)
        self.assertIsNone(re.search(r'\b1 (tenths|hundredths)', '\n'.join(en)))
        fr, _, _, _ = _long_division(7, 0, 5)             # 7 ÷ 5 = 1,4 : a 0 is written once, then it stops
        self.assertEqual(sum('on ajoute un 0' in l for l in fr), 1)
        self.assertIn('terminée', fr[-1])

    def test_g5_decimal_mult_accepts_the_unsimplified_product(self):
        for level, q in _samples('g5-decimal-mult'):
            m = re.search(r'Place la virgule .*: (\S+)\.', q['explanation_fr'])
            self.assertTrue(check_answer(m.group(1), q['correct_answers'], 'decimal'))

    def test_decimal_operands_are_true_decimals(self):
        for slug in ('decimal-multiply', 'decimal-divide'):
            for level, q in _samples(slug):
                a = re.search(r'What is (\S+) ', q['prompt_en']).group(1)
                self.assertIn('.', a, q['prompt_en'])
                self.assertNotEqual(parse_number(a).denominator, 1)
