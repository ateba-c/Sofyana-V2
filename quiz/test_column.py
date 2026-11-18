import random
import re

from django.test import SimpleTestCase

from quiz.generators import column
from quiz.generators.arithmetic import add_gen, subtract_gen


def _written(steps_fr):
    """Digits written per column (ones first), read back from the French steps."""
    out = []
    for line in steps_fr:
        if 'je ne peux pas' in line:
            continue                                   # exchange line: nothing written yet
        m = re.search(r"j’écris (\d+)", line) or re.search(r"= (\d+)\.$", line)
        out.append(int(m.group(1)))
    return out


class ColumnStepsTests(SimpleTestCase):
    def test_steps_rebuild_the_exact_result(self):
        rng = random.Random(1)
        for _ in range(3000):
            a = rng.randint(0, 99999)
            b = rng.randint(0, 99999)
            digits = _written(column.add_steps(a, b)[0])
            self.assertEqual(sum(d * 10 ** i for i, d in enumerate(digits)), a + b, (a, b))
            hi, lo = max(a, b), min(a, b)
            digits = _written(column.sub_steps(hi, lo)[0])
            self.assertEqual(sum(d * 10 ** i for i, d in enumerate(digits)), hi - lo, (hi, lo))

    def test_borrow_across_zeros_is_spelled_out(self):
        fr, en = column.sub_steps(500, 13)
        self.assertIn('1 centaine contre 10 dizaines, puis 1 dizaine contre 10 unités', fr[0])
        self.assertIn('1 hundred for 10 tens, then 1 ten for 10 ones', en[0])


class HonestDistractorTests(SimpleTestCase):
    def _codes(self, q):
        return {c['error_type'] for c in q['choices'] if not c['correct']}

    def test_carry_and_borrow_mistakes_only_when_possible(self):
        for seed in range(400):
            for level in ('easy', 'medium', 'hard'):
                random.seed(seed)
                q = add_gen(level)
                a, b = map(int, re.findall(r'\d+', q['prompt_en'])[:2])
                if not column.has_carry(a, b):
                    self.assertFalse(self._codes(q) & {'forgot_carry', 'extra_carry'}, q['prompt_en'])
                random.seed(seed)
                q = subtract_gen(level)
                a, b = map(int, re.findall(r'\d+', q['prompt_en'])[:2])
                if not column.has_borrow(a, b):
                    self.assertFalse(self._codes(q) & {'smaller_from_larger', 'forgot_borrow'}, q['prompt_en'])
                self.assertTrue(q['explanation_fr'].startswith('Unités'))
