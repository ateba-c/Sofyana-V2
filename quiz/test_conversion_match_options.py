"""Conversion matching: each row has its own 4 options in the target unit (answer + slips),
so neither the unit nor the digits give the answer away; a picked slip explains itself."""
import copy
import json
import random

from django.contrib.auth.models import User
from django.test import TestCase

from quiz.generators import GENERATORS
from quiz.labels import localize_problem
from quiz.models import ProblemInteraction, Student


def _matches(slug, n=60):
    for seed in range(400):
        random.seed(seed)
        q = GENERATORS[slug](('easy', 'medium', 'hard')[seed % 3])
        if q['q_type'] == 'mix_match':
            yield q
            n -= 1
            if not n:
                return


class ConversionMatchOptionsTests(TestCase):
    def test_row_options(self):
        for slug in ('convert-mass', 'convert-length', 'convert-volume'):
            for q in _matches(slug):
                for lang in ('fr', 'en'):
                    loc = localize_problem(copy.deepcopy(q), lang)
                    for p in loc['pairs']:
                        opts = p['options']
                        self.assertEqual(len(opts), 4)
                        self.assertEqual(len(set(opts)), 4)
                        self.assertIn(p['right'], opts)
                        unit = p['right'].split()[-1]
                        self.assertTrue(all(o.split()[-1] == unit for o in opts), opts)
                        self.assertEqual(set(p['why']), set(opts) - {p['right']})

    def test_wrong_row_explains_and_tracks(self):
        u = User.objects.create_user('kid', password='pw-123456')
        Student.objects.create(user=u, grade=5)
        self.client.force_login(u)
        q = next(_matches('convert-mass', 1))
        loc = localize_problem(copy.deepcopy(q), 'fr')
        s = self.client.session
        s.save()
        from quiz import views
        p0 = loc['pairs'][0]
        slip = next(o for o in p0['options'] if o != p0['right'])
        answer = {p['left']: p['right'] for p in loc['pairs']}
        answer[p0['left']] = slip
        self.assertFalse(views._check_practice(loc, json.dumps(answer)))
        self.assertTrue(views._check_practice(loc, json.dumps({p['left']: p['right'] for p in loc['pairs']})))
        self.assertIn(p0['why'][slip][0], ('place_value_shift', 'wrong_conversion'))
