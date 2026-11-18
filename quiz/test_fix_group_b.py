"""
Regression tests for the review-round findings on the grade 1–4 number, space,
money, pattern and number-property generators (fix group B, 2026-11).

Each test pins one defect a reviewer found (a hint that gives the answer, two
defensible answers, grade-inappropriate numbers or symbols…) so it cannot come back.
"""
import random
import re
from fractions import Fraction

from django.test import SimpleTestCase

from .generators import GENERATORS, generator_for
from .labels import localize_problem

LEVELS = ('easy', 'medium', 'hard')
RUNS = 120


def _gen(slug, level):
    return (generator_for(slug, level) or GENERATORS[slug])(level)


def _samples(slug, levels=LEVELS, runs=RUNS):
    random.seed(f'{slug}-group-b')
    for lv in levels:
        for _ in range(runs):
            yield lv, _gen(slug, lv)


def _correct(q):
    return next(c for c in q['choices'] if c['correct'])


def _ints(text):
    return [int(x) for x in re.findall(r'(?<![\d,.])\d+(?![\d,.])', text.replace(' ', '').replace('\xa0', ''))]


class Grade1NumbersTests(SimpleTestCase):
    def test_equal_groups_hint_does_not_skip_count_to_the_total(self):
        for lv, q in _samples('g2-equal-groups', levels=('easy',)):
            total = int(q['correct_answers'][0])
            self.assertNotIn(total, _ints(q['hint_fr']), q['hint_fr'])
            self.assertNotIn(total, _ints(q['hint_en']), q['hint_en'])

    def test_equal_groups_no_division_sign(self):
        for lv, q in _samples('g2-equal-groups'):
            self.assertNotIn('÷', q['explanation_fr'] + q['explanation_en'])
            self.assertNotIn('dans 2 assiettes', q['prompt_fr'])

    def test_missing_number_hint_never_shows_the_hidden_number(self):
        for lv, q in _samples('g1-missing-number'):
            ans = int(q['correct_answers'][0])
            shown = _ints(q['prompt_fr'])
            if ans in shown:            # e.g. 3 + ? = 6 shows a 3 anyway
                continue
            self.assertNotIn(ans, _ints(q['hint_fr']), (q['prompt_fr'], q['hint_fr']))
            self.assertNotIn(ans, _ints(q['hint_en']), (q['prompt_en'], q['hint_en']))

    def test_compare_stays_within_grade_1_numbers(self):
        for lv, q in _samples('g1-compare'):
            values = [int(c['label']) for c in q['choices']]
            self.assertLessEqual(max(values), 100, values)
            want_big = 'grand' in q['prompt_fr']
            self.assertEqual(int(_correct(q)['label']), max(values) if want_big else min(values))
            self.assertTrue(all(c['feedback_fr'] for c in q['choices'] if not c['correct']))

    def test_order_hint_is_not_left_to_right_digits(self):
        for lv, q in _samples('g2-order'):
            self.assertNotIn('de gauche à droite', q['hint_fr'])
            lengths = {len(i['label']) for i in q['items']}
            if len(lengths) > 1:
                self.assertIn('plus de chiffres', q['hint_fr'])

    def test_story_pronoun_agrees_with_the_name(self):
        for lv, q in _samples('g1-story-add-sub', levels=('medium', 'hard')):
            for girl in ('Emma', 'Lily', 'Zoé', 'Rose'):
                self.assertNotIn(f'{girl} a-t-il', q['prompt_fr'])

    def test_story_hint_does_not_name_the_operation(self):
        for lv, q in _samples('g1-story-add-sub'):
            low = q['hint_fr'].lower() + q['hint_en'].lower()
            for word in ('addition', 'soustraction', 'subtraction'):
                self.assertNotIn(word, low)

    def test_story_join_picture_shows_two_groups_not_the_total(self):
        seen = 0
        for lv, q in _samples('g1-story-add-sub', levels=('easy',)):
            if 'de plus' not in q['prompt_fr']:
                continue
            seen += 1
            texts = [l['text'] for l in q['shape_data'][0]['labels']]
            self.assertIn('+', texts)
            a, b = _ints(q['prompt_fr'])[:2]
            self.assertEqual(len(texts) - 1, a + b)
        self.assertGreater(seen, 10)

    def test_count_objects_elision(self):
        for lv, q in _samples('g1-count-objects'):
            self.assertIsNone(re.search(r"\bde [aeiouéèêh]", q['prompt_fr']), q['prompt_fr'])
            self.assertNotIn('+ 0 =', q['explanation_fr'])


class Grade1SpaceTests(SimpleTestCase):
    def _picture(self, q):
        """emoji → (x, y) centre in the grid picture."""
        return {l['text']: (l['x'], l['y']) for l in q['shape_data'][0]['labels']}

    def test_position_words_one_defensible_answer(self):
        directions = {'à gauche': (-1, 0), 'à droite': (1, 0), 'au-dessus': (0, -1), 'en dessous': (0, 1)}
        for lv, q in _samples('g1-position-words', levels=('easy', 'medium')):
            pic = self._picture(q)
            rel = next(r for r in directions if f'**{r}**' in q['prompt_fr'])
            dx, dy = directions[rel]
            ref = q['prompt_fr'].rstrip(' ?').split(' ')[-1]
            rx, ry = pic[ref]
            for c in q['choices']:
                emoji = c['label'].split(' ')[0]
                if c['correct'] or emoji not in pic:
                    continue
                x, y = pic[emoji]
                on_that_side = (dx and (x - rx) * dx > 0) or (dy and (y - ry) * dy > 0)
                self.assertFalse(on_that_side, (q['prompt_fr'], c['label']))

    def test_position_words_hint_fits_the_relation(self):
        for lv, q in _samples('g1-position-words', levels=('medium',)):
            if 'dessus' in q['prompt_fr'] or 'dessous' in q['prompt_fr']:
                self.assertNotIn('main gauche', q['hint_fr'])

    def test_fraction_of_a_set_does_not_colour_the_answer(self):
        for lv, q in _samples('g1-half-third-quarter', levels=('hard',)):
            fills = [m.get('fill') for m in q['shape_data'][0]['marks'] if m['type'] == 'circle']
            self.assertTrue(fills and all(f == '#FFFFFF' for f in fills), fills)
            self.assertNotIn('÷', q['explanation_fr'] + q['explanation_en'])
            self.assertNotIn('Combien font', q['prompt_fr'])

    def test_measure_units_no_multiplication_and_a_picture(self):
        for lv, q in _samples('g1-measure-units', levels=('hard',)):
            self.assertNotIn('×', q['explanation_fr'] + q['explanation_en'])
            self.assertTrue(q['shape_data'])

    def test_solids_never_offer_both_cube_and_prism(self):
        for lv, q in _samples('g1-solid-objects', levels=('easy', 'medium')):
            labels = {c['label'] for c in q['choices']}
            if _correct(q)['label'] in ('cube', 'prisme'):      # a cube is a prism too
                self.assertFalse({'cube', 'prisme'} <= labels, labels)
            self.assertNotIn('boîte en carton', q['prompt_fr'])

    def test_no_square_next_to_where_is_the_rhombus(self):
        for lv, q in _samples('g1-name-shape', levels=('medium',)):
            if 'losange' in q['prompt_fr']:
                self.assertFalse(any('carré' in c['feedback_fr'] for c in q['choices']), q['choices'])

    def test_name_shape_hint_covers_the_circle(self):
        for lv, q in _samples('g1-name-shape', levels=('easy',), runs=20):
            self.assertIn('ronde', q['hint_fr'])


class Grade3Tests(SimpleTestCase):
    def test_money_uses_coins_in_circulation_and_readable_labels(self):
        for lv, q in _samples('money-match'):
            for p in q['pairs']:
                amount = Fraction(p['left'].replace(' $', '').replace(',', '.'))
                self.assertEqual(amount * 100 % 5, 0, p)
                if lv == 'hard':
                    self.assertLessEqual(amount, 10)
                self.assertNotIn('1\xa0¢', p['right'])
                self.assertNotRegex(p['right'], r'(?<!\d)1 ?¢')
                self.assertNotIn('×', p['right'] + p['right_en'])
                self.assertLessEqual(p['right'].count('+') + 1, 5, p['right'])
                # the combination adds up to the amount
                total = sum(int(n) * int(v) * (1 if u == '¢' else 100)
                            for n, v, u in re.findall(r'(\d+) \w+ de (\d+)\xa0([$¢])', p['right']))
                self.assertEqual(total, amount * 100, p)

    def test_build_number_is_not_an_ordering_task(self):
        for lv, q in _samples('build-number'):
            self.assertNotEqual(q['q_type'], 'ordering')
            if q['q_type'] == 'multiple_choice':
                target = int(re.search(r'\*\*([\d\s\xa0]+)\*\*', q['prompt_fr']).group(1).replace('\xa0', '').replace(' ', ''))
                sums = [sum(int(t.replace('\xa0', '')) for t in c['label'].split(' + ')) for c in q['choices']]
                self.assertEqual([s == target for s in sums], [c['correct'] for c in q['choices']], q['choices'])

    def test_sequence_hint_does_not_state_the_rule(self):
        for lv, q in _samples('number-sequence'):
            for word in ('augmente de', 'diminue de', 'raison'):
                self.assertNotIn(word, q['hint_fr'] + q['explanation_fr'])
            self.assertNotRegex(q['explanation_fr'], r'\d - \d')

    def test_measure_unit_hint_has_no_coin_pun(self):
        for lv, q in _samples('measure-unit', runs=20):
            self.assertNotIn('pièce', q['hint_fr'])

    def test_choose_operation_hint_is_neutral(self):
        hints = set()
        for lv, q in _samples('choose-operation'):
            hints.add(q['hint_fr'])
            for word in ('ajoute', 'enlève', 'partage', 'addition', 'soustraction', 'multiplication', 'division'):
                self.assertNotIn(word, q['hint_fr'].lower())
        self.assertEqual(len(hints), 1)

    def test_number_classify_shows_a_divisor(self):
        for lv, q in _samples('number-classify'):
            n = int(re.search(r'\d+', q['prompt_fr']).group())
            if 'pas premier' in q['correct_answers'][0]:
                d = next(k for k in range(2, n) if n % k == 0)
                self.assertIn(f'{n} = {d} × {n // d}', q['explanation_fr'])

    def test_read_decimal_stays_at_hundredths_and_reads_zeros(self):
        for lv, q in _samples('read-decimal'):
            ans = q['correct_answers'][0]
            self.assertLessEqual(len(ans.split('.')[1]), 2, ans)
            if re.search(r'\.0\d$', ans) and 'virgule' in q['prompt_fr']:
                self.assertIn('virgule zéro', q['prompt_fr'])


class NumberPropertyTests(SimpleTestCase):
    def test_which_is_odd_or_even_has_exactly_one_answer(self):
        for lv, q in _samples('even-odd', levels=('medium',), runs=300):
            if q['q_type'] != 'multiple_choice':
                continue
            want = 1 if 'impair' in q['prompt_fr'] else 0
            matching = [c['label'] for c in q['choices'] if int(c['label']) % 2 == want]
            self.assertEqual(len(matching), 1, q['choices'])

    def test_french_texts_are_in_french_and_use_tu(self):
        for slug in ('even-odd', 'primes', 'squares'):
            for lv, q in _samples(slug):
                fr = localize_problem(dict(q), 'fr')
                text = fr['prompt_fr'] + fr['hint_fr'] + fr['explanation_fr']
                self.assertIsNone(re.search(r'\b(Associez|Essayez|Testez)\b', text), (slug, text))
                self.assertIsNone(re.search(r'\b(Even|Odd|Prime|Composite)\b', q['explanation_fr']), (slug, q['explanation_fr']))
                self.assertNotIn('√', text + q['hint_en'])

    def test_primes_explanations_factor_the_composites(self):
        for lv, q in _samples('primes', levels=('medium', 'hard')):
            if q['q_type'] != 'multiple_choice':
                continue
            for c in q['choices']:
                n = int(c['label'])
                if c['correct'] and 'PAS' not in q['prompt_fr']:
                    continue
                if any(n % p == 0 for p in range(2, n)):
                    d = next(p for p in range(2, n) if n % p == 0)
                    self.assertIn(f'{n} = {d} × {n // d}', q['explanation_fr'] + c['feedback_fr'])

    def test_squares_hint_does_not_list_the_squares(self):
        for lv, q in _samples('squares', levels=('easy',)):
            self.assertNotIn('Carrés parfaits :', q['hint_fr'])
            self.assertIn('×', q['explanation_fr'])

    def test_squares_hard_root_stays_in_the_tables(self):
        for lv, q in _samples('squares', levels=('hard',)):
            if q['q_type'] == 'text_input':
                self.assertLessEqual(int(q['correct_answers'][0]), 10)
                self.assertNotIn(int(q['correct_answers'][0]), _ints(q['hint_fr']), q['hint_fr'])

    def test_digit_value_hint_does_not_name_the_position(self):
        for lv, q in _samples('g4-digit-value'):
            self.assertNotIn('est à la position', q['hint_fr'])
            self.assertIn('tableau de numération', q['hint_fr'])


class Grade4Tests(SimpleTestCase):
    def test_before_after_no_huge_page_numbers(self):
        for lv, q in _samples('g4-before-after', levels=('medium', 'hard')):
            if 'page' in q['prompt_fr']:
                n = int(re.search(r'\*\*([\d\s \xa0]+)\*\*', q['prompt_fr']).group(1).replace(' ', '').replace('\xa0', '').replace(' ', ''))
                self.assertLessEqual(n, 999, q['prompt_fr'])
