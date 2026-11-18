import json
import re

from django.contrib.auth.models import User
from django.test import TestCase

from quiz.models import Student
from quiz.templatetags.quiz_extras import to_json


class WidgetDataTests(TestCase):
    def test_to_json_survives_a_single_quoted_attribute(self):
        v = [{'left': "J'ai 4 angles droits <b> & co", 'right': 'rectangle'}]
        out = str(to_json(v))
        self.assertNotIn("'", out)
        self.assertNotIn('<', out)
        self.assertEqual(json.loads(out), v)

    def test_ordering_question_shows_its_illustration(self):
        u = User.objects.create_user('kid', password='pw-123456'); Student.objects.create(user=u, grade=1)
        self.client.login(username='kid', password='pw-123456')
        for _ in range(15):     # hard level orders ribbons drawn on a canvas
            html = self.client.get('/practice/g1-compare-lengths/next/?lang=fr&level=hard').content.decode()
            if 'Range les rubans' in html:
                self.assertIn('<svg', html)
                return
        self.skipTest('no ribbon ordering sample drawn')
