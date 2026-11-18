"""
Round-3 fixes (group 1): the defects the round-2 review found in divide, fraction-add,
fraction-divide, fraction-multiply, g4-clock-back, g6-choose-notation, g1-story-add-sub,
g2-add-sub-2digit, g1-clock-hour-half, g5-fraction-meanings, g5-number-line,
g6-fraction-order, money-change, squares and g3-story-meaning, plus the
« clock_time » answer type.
"""
import re
from fractions import Fraction

from django.test import SimpleTestCase

from qastudio import autocheck, lint, sampling
from quiz.answers import check_answer, input_spec, parse_clock_time

LEVELS = ('easy', 'medium', 'hard')
SEEDS = range(40)

SLUGS = ['divide', 'fraction-add', 'fraction-divide', 'fraction-multiply', 'g4-clock-back', 'g6-choose-notation',
         'g1-story-add-sub', 'g2-add-sub-2digit', 'g1-clock-hour-half', 'g5-fraction-meanings', 'g5-mass-convert',
         'g5-number-line', 'g6-fraction-order', 'money-change', 'squares', 'g3-story-meaning']


def samples(slug, levels=LEVELS, seeds=SEEDS):
    for level in levels:
        for seed in seeds:
            yield level, seed, sampling.generate(slug, level, seed)


def expl(q, lang='fr'):
    return q[f'explanation_{lang}'].splitlines()


class NoAutocheckOrLintErrors(SimpleTestCase):
    def test_all_round3_skills_are_clean(self):
        for slug in SLUGS:
            for level, seed, p in samples(slug, seeds=range(30)):
                errs = [f for f in autocheck.check_payload(p) + lint.lint_payload(p, slug) if f['severity'] == 'error']
                self.assertEqual(errs, [], f'{slug}/{level}/{seed}')


class ClockTimeAnswerType(SimpleTestCase):
    def test_parses_the_usual_ways_to_write_a_time(self):
        for typed in ('16 h 05', '16h05', '16:05', '16 h 05 min', '16 heures 05', '16 h 5', '4:05 pm', '4:05 PM'):
            self.assertEqual(parse_clock_time(typed), 16 * 60 + 5, typed)
        self.assertEqual(parse_clock_time('9 h'), 9 * 60)
        self.assertEqual(parse_clock_time('12:30 am'), 30)

    def test_refuses_durations_and_bare_numbers(self):
        for typed in ('965 min', '965', '1605', '16 h 75', 'seize heures'):
            self.assertIsNone(parse_clock_time(typed), typed)
        self.assertFalse(check_answer('965 min', ['16 h 05', '16:05'], 'clock_time'))
        self.assertFalse(check_answer('16 h 10', ['16 h 05'], 'clock_time'))

    def test_12h_reading_only_when_listed(self):
        self.assertTrue(check_answer('4 h 05', ['16 h 05', '4 h 05'], 'clock_time'))
        self.assertFalse(check_answer('4 h 05', ['16 h 05', '16:05'], 'clock_time'))

    def test_input_spec_asks_for_a_time_not_a_duration(self):
        fr, en = input_spec('clock_time', 'fr'), input_spec('clock_time', 'en')
        self.assertIn('16 h 05', fr['hint'])
        self.assertNotIn('min', fr['hint'] + fr['placeholder'])
        self.assertIn('16:05', en['hint'])


class ClockBack(SimpleTestCase):
    def test_answer_is_a_time_of_day(self):
        for level, seed, p in samples('g4-clock-back'):
            self.assertEqual(p['answer_type'], 'clock_time')
            q = sampling.render_question(p, 'g4-clock-back', 'fr')
            self.assertNotIn('90 min', q['input']['hint'])
            self.assertNotIn('ex. 9 h 15', q['prompt_fr'])
            first = p['correct_answers'][0]
            self.assertTrue(check_answer(first, p['correct_answers'], 'clock_time'))
            mins = parse_clock_time(first)
            h, m = divmod(mins, 60)
            for typed in (f'{h}h{m:02d}', f'{h}:{m:02d}'):
                self.assertTrue(check_answer(typed, p['correct_answers'], 'clock_time'), typed)
            self.assertFalse(check_answer(f'{mins} min', p['correct_answers'], 'clock_time'))

    def test_g6_planning_reads_the_clock_to_five_minutes(self):
        for level, seed, p in samples('g6-clock-planning', levels=('hard',)):
            self.assertEqual(p['shape_data'][0]['minutes'] % 5, 0)


class Divide(SimpleTestCase):
    def test_typed_levels_show_the_long_division(self):
        for level, seed, p in samples('divide', levels=('medium', 'hard')):
            q = int(p['correct_answers'][0])
            lines = expl(p)
            self.assertTrue(lines[-1].startswith('Réponse'))
            if q >= 10:
                self.assertTrue(any(l.startswith('On commence par') for l in lines), lines)
                self.assertTrue(any(l.startswith('On abaisse') for l in lines), lines)
                self.assertIn('Commence par', p['hint_fr'])
            self.assertNotEqual(p['hint_fr'], f'Combien de fois {p["prompt_fr"]}')

    def test_long_division_steps_are_right(self):
        from quiz.generators.arithmetic import _int_long_division
        fr, en, first, qd = _int_long_division(3528, 18)
        self.assertEqual(first, 35)
        self.assertEqual(qd, [1, 9, 6])
        self.assertIn('172 ÷ 18 = 9', fr[1])
        fr, en, first, qd = _int_long_division(2727, 27)
        self.assertEqual(qd, [1, 0, 1])
        self.assertIn('on écrit 0 au quotient', fr[1])


class Fractions(SimpleTestCase):
    def test_add_easy_offers_the_sum_the_hint_leads_to(self):
        seen_reducible = False
        for level, seed, p in samples('fraction-add', levels=('easy',), seeds=range(80)):
            a, b = re.findall(r'(\d+)/(\d+)', p['prompt_fr'])
            S, L = int(a[0]) + int(b[0]), int(a[1])
            key = next(c for c in p['choices'] if c['correct'])
            self.assertEqual(key['label'], f'{S}/{L}')
            self.assertTrue(check_answer(str(Fraction(S, L)), p['correct_answers'], 'fraction'))
            if Fraction(S, L).denominator != L:
                seen_reducible = True
                self.assertIn(str(Fraction(S, L)), p['correct_answers'])
            across = [c['label'] for c in p['choices'] if c.get('error_type') == 'add_across']
            if across:
                self.assertEqual(across[0], f'{S}/{2 * L}')     # written as the mistake is made: 6/16, not 3/8
        self.assertTrue(seen_reducible)

    def test_multiply_shows_the_simplification(self):
        for level, seed, p in samples('fraction-multiply'):
            step3 = [l for l in expl(p) if l.startswith('Étape 3')][0]
            self.assertNotIn('si possible', step3)
            m = re.search(r'se divisent tous les deux par (\d+)', step3)
            if m:
                self.assertGreater(int(m.group(1)), 1)
            else:
                self.assertIn('déjà simplifiée', step3)

    def test_divide_whole_answer_is_typed_as_an_integer(self):
        seen = set()
        for level, seed, p in samples('fraction-divide', levels=('medium', 'hard')):
            whole = '/' not in p['correct_answers'][0]
            seen.add(whole)
            self.assertEqual(p['q_type'], 'text_input')
            self.assertEqual(p['answer_type'], 'integer' if whole else 'fraction')
            q = sampling.render_question(p, 'fraction-divide', 'fr')
            if whole:
                self.assertNotIn('fraction', q['input']['hint'])
        self.assertEqual(seen, {True, False})

    def test_fraction_meanings_hint_does_not_state_the_rule(self):
        for level, seed, p in samples('g5-fraction-meanings'):
            self.assertNotIn('signe de division', p['hint_fr'])
            if 'Quelle opération' in p['prompt_fr']:
                self.assertIn('partag', p['explanation_fr'])

    def test_fraction_order_needs_a_real_comparison(self):
        for level, seed, p in samples('g6-fraction-order'):
            dens = {int(i['label'].split('/')[1]) for i in p['items']}
            self.assertGreaterEqual(len(dens), 2 if level == 'easy' else 3, p['items'])
            self.assertNotIn('numérateurs', p['hint_fr'])
            vals = [Fraction(i['label']) for i in sorted(p['items'], key=lambda i: i['order'])]
            self.assertIn(vals, (sorted(vals), sorted(vals, reverse=True)))
            self.assertEqual(len(set(vals)), len(vals))


class Wording(SimpleTestCase):
    def test_que_is_elided(self):
        for slug in ('g1-story-add-sub', 'g3-story-meaning'):
            for level, seed, p in samples(slug):
                for k in ('prompt_fr', 'explanation_fr'):
                    self.assertIsNone(re.search(r'\bque [AEIOUÉ]', p[k]), p[k])

    def test_quelques_unes_agrees_and_tenses_match(self):
        for level, seed, p in samples('g3-story-meaning', levels=('medium', 'hard'), seeds=range(80)):
            t = p['prompt_fr']
            if 'quelques-un' in t:
                fem = any(w in t for w in ('billes', 'cartes'))
                self.assertIn('quelques-unes' if fem else 'quelques-uns.', t)
            self.assertNotIn('On lui en donne', t)


class WorkedExplanations(SimpleTestCase):
    def test_add_sub_2digit_redoes_each_jump(self):
        for level, seed, p in samples('g2-add-sub-2digit'):
            lines = expl(p)
            a, op, b = re.search(r'(\d+)\s([+−])\s(\d+)\s=\s\?', p['prompt_fr']).groups()
            hops = [l for l in lines if re.fullmatch(r'\d+ [+−] \d+ = \d+', l)]
            self.assertEqual(len(hops), int(b) // 10 + (1 if int(b) % 10 else 0), lines)   # one line per jump
            self.assertEqual(hops[0].split(' ')[0], a)
            self.assertEqual(int(hops[-1].split(' = ')[1]), int(p['correct_answers'][0]))
            self.assertEqual(sum(int(h.split(' ')[2]) for h in hops), int(b))
            self.assertTrue(all(int(h.split(' ')[2]) >= 3 for h in hops))     # no tiny jump of 1 or 2

    def test_money_change_counts_up_and_prices_are_cash(self):
        for level, seed, p in samples('money-change'):
            price = re.search(r'coûte \*\*([\d,]+) \$', p['prompt_fr']).group(1)
            cents = round(float(price.replace(',', '.')) * 100)
            self.assertEqual(cents % 5, 0, price)
            lines = expl(p)
            self.assertTrue(lines[0].startswith('Compte à partir du prix'))
            self.assertTrue(any('→' in l for l in lines))
            self.assertTrue(lines[-1].startswith('Réponse'))

    def test_clock_hour_half_says_where_the_hands_point(self):
        for level, seed, p in samples('g1-clock-hour-half'):
            self.assertIn('aiguille', p['explanation_fr'])
            if level == 'hard':
                self.assertEqual([c['label'] for c in p['choices']], list('ABCDE'))
            wrong = [c for c in p['choices'] if not c['correct']]
            self.assertTrue(all(c.get('feedback_fr') for c in wrong))

    def test_number_line_computes_the_step(self):
        for level, seed, p in samples('g5-number-line'):
            sd = p['shape_data'][0]
            step = sd['nl_step']
            if level == 'hard':
                n = (sd['nl_end'] - sd['nl_start']) // step
                self.assertIn(f'({sd["nl_end"]} − {sd["nl_start"]}) ÷ {n}', p['explanation_fr'])
                self.assertIn(f'({sd["nl_end"]} − {sd["nl_start"]}) ÷ {n}', p['explanation_en'])
            self.assertIn(f'= {step}.', expl(p)[0])

    def test_squares_hint_does_not_translate_the_question(self):
        for level, seed, p in samples('squares', levels=('hard',), seeds=range(80)):
            m = re.search(r'Combien vaut (\d+)²', p['prompt_fr'])
            if m:
                r = m.group(1)
                self.assertNotIn(f'{r} × {r}', p['hint_fr'])
                self.assertGreaterEqual(int(r), 11)

    def test_choose_notation_choices_all_have_the_same_value(self):
        for level, seed, p in samples('g6-choose-notation'):
            for c in p['choices']:
                if not c['correct'] and c['error_type'] in ('place', 'scale'):
                    self.fail(f'different-value distractor {c["label"]} although the quantity is not stated')
