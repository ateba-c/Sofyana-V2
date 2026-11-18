"""g6-order names what is compared and says the direction in plain words, with the right gender."""
import random
import re

from django.test import SimpleTestCase

from quiz.generators import GENERATORS


def _num(label):
    return int(re.sub(r'\D', '', label))


class G6OrderWordingTests(SimpleTestCase):
    def test_direction_matches_items_and_agreement(self):
        for seed in range(300):
            random.seed(seed)
            q = GENERATORS['g6-order'](('easy', 'medium', 'hard')[seed % 3])
            fr = q['prompt_fr']
            self.assertNotIn('ordre croissant', fr)
            desc = fr.split('**')[-2].startswith('plus grand')
            vals = [_num(i['label']) for i in sorted(q['items'], key=lambda i: i['order'])]
            self.assertEqual(vals, sorted(vals, reverse=desc), fr)
            feminine = any(w in fr for w in ('populations', 'longueurs', 'masses', 'altitudes'))
            self.assertEqual('plus petite' in fr, feminine, fr)
            self.assertNotIn('Range les nombres du', fr)
