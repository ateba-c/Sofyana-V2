"""
The student home page lists every skill of the grade picked at the top (the same catalogue a
parent assigns from), in an "All skills" tab next to the parent's homework and recent skills.
"""
from django.contrib.auth.models import User
from django.test import TestCase

from .models import ParentAssignment, ParentProfile, Student
from .taxonomy import topic_groups


def grade_slugs(grade):
    return [t['slug'] for g in topic_groups() if g.get('grade') == grade for t in g['topics']]


class HomeCatalogueTests(TestCase):
    def setUp(self):
        self.kid = User.objects.create_user('kid', password='abcd')
        Student.objects.create(user=self.kid, grade=4)
        self.client.login(username='kid', password='abcd')

    def test_every_skill_of_the_grade_is_listed(self):
        r = self.client.get('/?lang=fr')
        self.assertEqual(r.context['home_tab'], 'all')
        html = r.content.decode()
        slugs = grade_slugs(4)
        self.assertTrue(slugs)
        self.assertEqual(r.context['skill_count'], len(slugs))
        for slug in slugs:
            self.assertIn(f'/practice/{slug}/', html)
        self.assertContains(r, 'Toutes les compétences')

    def test_picking_another_grade_lists_that_grade(self):
        r = self.client.get('/?lang=en&grade=6&tab=all')
        html = r.content.decode()
        for slug in grade_slugs(6):
            self.assertIn(f'/practice/{slug}/', html)
        self.assertEqual(r.context['skill_count'], len(grade_slugs(6)))
        r = self.client.get('/?lang=en&grade=0')
        self.assertEqual(r.context['skill_count'], sum(len(g['topics']) for g in topic_groups()))

    def test_catalogue_is_there_with_homework_too(self):
        parent_user = User.objects.create_user('mum', password='abcd')
        parent = ParentProfile.objects.create(user=parent_user)
        slug = grade_slugs(4)[0]
        ParentAssignment.objects.create(parent=parent, student=self.kid, topic_slug=slug)
        r = self.client.get('/?lang=en')
        self.assertEqual(r.context['home_tab'], 'parent')     # open homework comes first
        self.assertContains(r, 'From your parent')
        self.assertContains(r, 'All skills')
        html = r.content.decode()
        for s in grade_slugs(4):
            self.assertIn(f'/practice/{s}/', html)
        self.assertEqual(self.client.get('/?lang=en&tab=all').context['home_tab'], 'all')
