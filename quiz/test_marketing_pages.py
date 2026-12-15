"""Regression tests for the Dec 2026 marketing landing page, OG tags, and beautified competitions page."""
import datetime

from django.test import TestCase
from django.utils import timezone

from .models import Competition


class LandingAndCompetitionsMarketingTests(TestCase):
    def test_landing_fr_has_parent_positioning_dec2026_offer_and_og_tags(self):
        r = self.client.get('/?lang=fr')
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Gratuit jusqu'au 15 janvier 2027")
        self.assertContains(r, 'Aucune carte de crédit')
        self.assertContains(r, 'Programme du Québec (PFEQ)')
        self.assertContains(r, 'Prenez un devoir en photo')
        self.assertContains(r, "Ajoutez autant d'enfants que vous voulez")
        self.assertContains(r, 'property="og:image" content="https://www.sofyana.app/static/quiz/img/og-sofyana-fr.png"')
        self.assertNotContains(r, '60 jours gratuits')

    def test_landing_en_has_english_positioning_and_og_tags(self):
        r = self.client.get('/?lang=en')
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Free until January 15, 2027')
        self.assertContains(r, 'No credit card')
        self.assertContains(r, 'Snap a photo of class work')
        self.assertContains(r, 'Add as many kids as you want')
        self.assertContains(r, 'property="og:image" content="https://www.sofyana.app/static/quiz/img/og-sofyana-en.png"')

    def test_competitions_empty_state_and_active_render_cleanly(self):
        for lang in ('fr', 'en'):
            r = self.client.get(f'/competitions/?lang={lang}')
            self.assertEqual(r.status_code, 200)
            self.assertContains(r, 'Sofyana')
            self.assertNotContains(r, 'cartes-cadeaux')
            self.assertNotContains(r, 'gift cards')

        comp = Competition.objects.create(
            date=timezone.localdate() + datetime.timedelta(days=2),
            title_fr='Défi de décembre',
            title_en='December Challenge',
        )
        r = self.client.get(f'/competitions/{comp.pk}/?lang=fr')
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Défi de décembre')
        self.assertContains(r, '1 mois gratuit')
        self.assertNotContains(r, ' $')

    def test_parent_register_shows_dec2026_free_copy(self):
        r = self.client.get('/parent/register/?lang=fr')
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Gratuit jusqu'au 15 janvier 2027")
        self.assertContains(r, "autant d'enfants que vous voulez")
