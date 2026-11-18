from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase

from quiz.models import ParentProfile, Student


class ParentLinkSecurityTests(TestCase):
    """A parent account must not be able to take over a child it does not know the password of."""

    def setUp(self):
        cache.clear()
        self.kid = User.objects.create_user('lea', password='kid-pass-42')
        Student.objects.create(user=self.kid, grade=3)
        self.stranger = User.objects.create_user('stranger', password='pw-123456', email='s@example.invalid')
        ParentProfile.objects.create(user=self.stranger)
        self.client.login(username='stranger', password='pw-123456')

    def test_username_alone_does_not_link(self):
        self.client.post('/parent/?lang=fr', {'child_username': 'lea'})
        self.assertFalse(self.stranger.parent_profile.children.filter(pk=self.kid.pk).exists())

    def test_wrong_password_does_not_link_and_cannot_reset(self):
        self.client.post('/parent/?lang=fr', {'child_username': 'lea', 'child_password': 'guess'})
        self.assertFalse(self.stranger.parent_profile.children.exists())
        self.client.post('/parent/reset-child-password/?lang=fr',
                         {'child_username': 'lea', 'new_password': 'owned', 'confirm_password': 'owned'})
        self.kid.refresh_from_db()
        self.assertTrue(self.kid.check_password('kid-pass-42'))

    def test_child_password_links(self):
        self.client.post('/parent/?lang=fr', {'child_username': 'Lea', 'child_password': 'kid-pass-42'})
        self.assertTrue(self.stranger.parent_profile.children.filter(pk=self.kid.pk).exists())

    def test_link_attempts_are_throttled(self):
        for _ in range(5):
            self.client.post('/parent/?lang=fr', {'child_username': 'lea', 'child_password': 'nope'})
        self.client.post('/parent/?lang=fr', {'child_username': 'lea', 'child_password': 'kid-pass-42'})
        self.assertFalse(self.stranger.parent_profile.children.exists())

    def test_parent_cannot_be_linked_as_child(self):
        other = User.objects.create_user('otherparent', password='pw-999999')
        ParentProfile.objects.create(user=other)
        self.client.post('/parent/?lang=fr', {'child_username': 'otherparent', 'child_password': 'pw-999999'})
        self.assertFalse(self.stranger.parent_profile.children.exists())


class LoginThrottleTests(TestCase):
    def setUp(self):
        cache.clear()
        User.objects.create_user('lea', password='kid-pass-42')

    def test_many_failures_lock_the_username_for_a_while(self):
        for _ in range(8):
            self.client.post('/login/', {'username': 'lea', 'password': 'nope'})
        r = self.client.post('/login/', {'username': 'lea', 'password': 'kid-pass-42'})
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertEqual(r.status_code, 200)

    def test_normal_login_still_works(self):
        self.client.post('/login/', {'username': 'lea', 'password': 'nope'})
        self.client.post('/login/', {'username': 'lea', 'password': 'kid-pass-42'})
        self.assertIn('_auth_user_id', self.client.session)


class LoginRedirectTests(TestCase):
    def setUp(self):
        cache.clear()
        User.objects.create_user('lea', password='kid-pass-42')

    def test_next_cannot_send_a_child_to_another_site(self):
        r = self.client.post('/login/?next=https://evil.example/', {'username': 'lea', 'password': 'kid-pass-42'})
        self.assertEqual(r['Location'], '/')

    def test_next_inside_the_site_is_kept(self):
        r = self.client.post('/login/?next=/progress/', {'username': 'lea', 'password': 'kid-pass-42'})
        self.assertEqual(r['Location'], '/progress/')
