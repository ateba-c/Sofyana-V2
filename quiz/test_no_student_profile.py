"""An account without a Student row (admin, reviewer, parent) must not get a 500."""
from django.contrib.auth.models import User
from django.test import TestCase

from quiz.models import Student


class NoStudentProfileTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_superuser('admin1', 'a@example.com', 'pw-123456')
        self.client.force_login(self.u)

    def test_pages_work_without_profile(self):
        for url in ['/practice/subtract/?lang=fr', '/dashboard/', '/profile/', '/prizes/']:
            r = self.client.get(url)
            self.assertIn(r.status_code, (200, 302), url)
        self.assertTrue(Student.objects.filter(user=self.u).exists())
