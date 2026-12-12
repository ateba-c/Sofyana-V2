"""Parent ↔ child links and look-alike names (quiz/accounts.py)."""
from unittest import mock

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from . import accounts
from .models import ParentLinkRequest, ParentProfile, Student


def _parent(name, email='', verified=False):
    u = User.objects.create_user(name, password='pw-123456', email=email)
    return ParentProfile.objects.create(user=u, email_verified_at=timezone.now() if verified else None)


def _kid(name, pw='kid-pass-42'):
    u = User.objects.create_user(name, password=pw)
    Student.objects.create(user=u, grade=4)
    return u


class UsernameKeyTests(TestCase):
    def test_look_alikes_share_a_key(self):
        k = accounts.username_key
        self.assertEqual(k('Gaiana intelligente'), k('Gaiana-intelligente'))
        self.assertEqual(k('  Gaïana_Intelligente '), k('gaiana.intelligente'))
        self.assertNotEqual(k('lea2'), k('lea'))

    def test_clash(self):
        _kid('Gaiana-intelligente')
        for name in ('Gaiana intelligente', 'gaiana-INTELLIGENTE', 'Gaïana_intelligente', 'Gaiana-intelligente'):
            self.assertTrue(accounts.username_clash(name), name)
        self.assertFalse(accounts.username_clash('Gaiana-intelligente2'))


class CreateAndRegisterTests(TestCase):
    def setUp(self):
        cache.clear()
        _kid('Gaiana-intelligente')
        self.parent = _parent('dad')
        self.client.login(username='dad', password='pw-123456')

    def test_parent_cannot_create_a_look_alike_and_is_sent_to_linking(self):
        r = self.client.post('/parent/create-child/?lang=fr',
                             {'child_username': 'Gaiana intelligente', 'child_password': 'abcd', 'child_grade': '4'})
        self.assertEqual(r.status_code, 302)
        self.assertIn('add=link', r['Location'])
        self.assertFalse(User.objects.filter(username='Gaiana intelligente').exists())
        page = self.client.get(r['Location'])
        self.assertContains(page, 'ressemble trop')
        self.assertContains(page, "mode: 'link'")

    def test_parent_can_still_create_a_new_name(self):
        self.client.post('/parent/create-child/?lang=fr', {'child_username': 'Noa', 'child_password': 'abcd', 'child_grade': '3'})
        self.assertTrue(self.parent.children.filter(username='Noa').exists())

    def test_child_and_parent_signup_refuse_look_alikes(self):
        self.client.logout()
        r = self.client.post('/register/?lang=en', {'username': 'gaiana_intelligente', 'password1': 'abcd', 'password2': 'abcd'})
        self.assertContains(r, 'too close to an existing account')
        r = self.client.post('/parent/register/?lang=fr', {'username': 'Gaiana Intelligente', 'email': 'x@example.invalid',
                                                         'password1': 'abcdef', 'password2': 'abcdef'})
        self.assertContains(r, 'ressemble trop')
        self.assertEqual(User.objects.filter(username__icontains='intelligente').count(), 1)

    def test_add_child_asks_first(self):
        page = self.client.get('/parent/?lang=en')
        self.assertContains(page, 'Does your child already have a Sofyana account?')


class LinkTests(TestCase):
    def setUp(self):
        cache.clear()
        self.kid = _kid('lea')
        self.mum = _parent('mum', 'mum@example.invalid', verified=True)
        self.dad = _parent('dad')

    def _link(self, who, pw='kid-pass-42', username='lea'):
        self.client.login(username=who, password='pw-123456')
        r = self.client.post('/parent/?lang=en', {'child_username': username, 'child_password': pw}, follow=True)
        self.client.logout()
        return r

    def test_first_parent_links_with_the_password(self):
        self._link('mum')
        self.assertTrue(self.mum.children.filter(pk=self.kid.pk).exists())
        self.assertFalse(ParentLinkRequest.objects.exists())

    def test_wrong_password_or_lookalike_username_links_nothing(self):
        self._link('mum', pw='nope')
        self._link('mum', username='Lea ', pw='nope')   # the right account still needs the right password
        self._link('mum', username='l-e-a')             # a look-alike name with the right password is another account
        self.assertFalse(self.mum.children.exists())

    def test_second_parent_only_gets_a_request(self):
        self._link('mum')
        r = self._link('dad')
        self.assertContains(r, 'asked them to approve')
        self.assertFalse(self.dad.children.exists())
        req = ParentLinkRequest.objects.get()
        self.assertIsNone(req.approved)
        self.assertEqual(len(mail.outbox), 1)                   # mum's confirmed address
        self.assertIn('dad', mail.outbox[0].body)
        # dad sees nothing of lea and cannot reset her password
        self.client.login(username='dad', password='pw-123456')
        page = self.client.get('/parent/?lang=en')
        self.assertContains(page, 'must approve it')
        self.assertNotContains(page, '/parent/child/%d/day/' % self.kid.pk)
        self.client.post('/parent/reset-child-password/?lang=en',
                         {'child_username': 'lea', 'new_password': 'taken', 'confirm_password': 'taken'})
        self.kid.refresh_from_db()
        self.assertTrue(self.kid.check_password('kid-pass-42'))
        self.assertEqual(self.client.get(f'/parent/child/{self.kid.pk}/day/2026-12-01/').status_code, 404)
        # asking again does not pile up requests
        self.client.logout()
        self.assertContains(self._link('dad'), 'still waiting')
        self.assertEqual(ParentLinkRequest.objects.count(), 1)

    def test_existing_parent_approves(self):
        self._link('mum')
        self._link('dad')
        req = ParentLinkRequest.objects.get()
        self.client.login(username='mum', password='pw-123456')
        self.assertContains(self.client.get('/parent/?lang=en'), 'asks to follow')
        self.client.post(f'/parent/link-request/{req.pk}/?lang=en', {'decision': 'approve'})
        self.assertTrue(self.dad.children.filter(pk=self.kid.pk).exists())
        req.refresh_from_db()
        self.assertTrue(req.approved)
        self.assertEqual(req.decided_by, self.mum.user)

    def test_existing_parent_refuses_and_the_request_cannot_be_repeated(self):
        self._link('mum')
        self._link('dad')
        req = ParentLinkRequest.objects.get()
        self.client.login(username='mum', password='pw-123456')
        self.client.post(f'/parent/link-request/{req.pk}/?lang=en', {'decision': 'refuse'})
        self.client.logout()
        self.assertFalse(self.dad.children.exists())
        self.assertContains(self._link('dad'), 'refused your request')
        self.assertEqual(ParentLinkRequest.objects.count(), 1)

    def test_only_a_linked_parent_can_decide(self):
        self._link('mum')
        self._link('dad')
        req = ParentLinkRequest.objects.get()
        stranger = _parent('stranger')
        self.client.login(username='stranger', password='pw-123456')
        self.client.post(f'/parent/link-request/{req.pk}/?lang=en', {'decision': 'approve'})
        self.client.logout()
        self.client.login(username='dad', password='pw-123456')                 # the requester cannot self-approve
        self.client.post(f'/parent/link-request/{req.pk}/?lang=en', {'decision': 'approve'})
        req.refresh_from_db()
        self.assertIsNone(req.approved)
        self.assertFalse(self.dad.children.exists())
        self.assertFalse(stranger.children.exists())

    def test_a_parent_cannot_spray_passwords_over_many_children(self):
        for i in range(12):
            _kid(f'kid{i}', pw='secret-pw')
        self.client.login(username='dad', password='pw-123456')
        for i in range(accounts.PARENT_LINK_LIMIT):
            self.client.post('/parent/?lang=en', {'child_username': f'kid{i}', 'child_password': '1234'})
        r = self.client.post('/parent/?lang=en', {'child_username': 'kid11', 'child_password': 'secret-pw'}, follow=True)
        self.assertContains(r, 'Too many attempts')
        self.assertFalse(self.dad.children.exists())

    def test_child_profile_lists_who_follows(self):
        self._link('mum')
        self.client.login(username='lea', password='kid-pass-42')
        page = self.client.get('/profile/?lang=en')
        self.assertContains(page, 'Who follows my progress')
        self.assertContains(page, '<strong class="text-ink">mum</strong>', html=False)
