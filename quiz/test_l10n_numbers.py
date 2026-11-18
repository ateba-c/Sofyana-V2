import re

from django.template.loader import render_to_string
from django.test import TestCase
from django.utils import translation

from quiz.models import Student
from django.contrib.auth.models import User


class FrenchPagesKeepDotDecimalsTests(TestCase):
    """SVG coordinates rendered under the French UI must use a dot (cx="140.0", not "140,0")."""

    def test_shape_canvas_in_french(self):
        with translation.override('fr'):
            html = render_to_string('partials/shape_canvas.html',
                                    {'shapes': [], 'lang': 'fr'})
            from quiz.templatetags.quiz_extras import shape_canvas
            ctx = shape_canvas([{'type': 'clock', 'hours': 2, 'minutes': 30}], 'fr')
            html = render_to_string('partials/shape_canvas.html', ctx)
        self.assertIn('<circle', html)
        self.assertFalse(re.search(r'(?:cx|cy|r|x1|y1|x2|y2|stroke-width)="\d+,\d', html), html[:400])

    def test_practice_page_in_french(self):
        u = User.objects.create_user('kid', password='pw-123456'); Student.objects.create(user=u, grade=3)
        self.client.login(username='kid', password='pw-123456')
        html = self.client.get('/practice/read-clock/next/?lang=fr&level=easy').content.decode()
        self.assertIn('<circle', html)
        self.assertFalse(re.search(r'="\d+,\d+"', html))
