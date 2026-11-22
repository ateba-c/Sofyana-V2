"""
Adaptive level and home recommendations: see quiz/recommend.py.
"""
from django.contrib.auth.models import User
from django.test import TestCase

from . import recommend
from .models import ProblemInteraction, Student
from .taxonomy import skill_map, topic_groups


def _skills(grade=4, n=6):
    out = []
    for g in topic_groups():
        if g.get('grade') == grade:
            out += [t['slug'] for t in g['topics'] if 'hard' in (skill_map().get(t['slug'], {}).get('level_sequence') or [])]
    return out[:n]


class LevelTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_user('kid', password='abcd')
        self.student = Student.objects.create(user=self.u, grade=4)
        self.topic = _skills()[0]

    def _play(self, level, right, wrong=0, topic=None):
        for ok in [True] * right + [False] * wrong:
            ProblemInteraction.objects.create(user=self.u, topic=topic or self.topic, level=level, is_correct=ok)

    def test_new_skill_opens_at_the_default(self):
        self.assertEqual(recommend.level_for(self.u, self.topic), 'medium')

    def test_mastered_level_moves_the_child_up(self):
        self._play('easy', 6)
        self.assertEqual(recommend.level_for(self.u, self.topic), 'medium')
        self._play('medium', 5, 1)
        self.assertEqual(recommend.level_for(self.u, self.topic), 'hard')

    def test_struggling_stays_put(self):
        self._play('medium', 2, 4)
        self.assertEqual(recommend.level_for(self.u, self.topic), 'medium')

    def test_practice_page_opens_at_the_childs_level(self):
        self._play('easy', 6)
        self._play('medium', 6)
        self.client.login(username='kid', password='abcd')
        from qastudio import certification
        orig = certification.is_skill_live
        certification.is_skill_live = lambda slug: True
        try:
            r = self.client.get(f'/practice/{self.topic}/?lang=fr')
        finally:
            certification.is_skill_live = orig
        self.assertEqual(r.context['level'], 'hard')
        # asking for a level still works
        certification.is_skill_live = lambda slug: True
        try:
            r = self.client.get(f'/practice/{self.topic}/?lang=fr&level=easy')
        finally:
            certification.is_skill_live = orig
        self.assertEqual(r.context['level'], 'easy')


class RecommendationTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_user('kid', password='abcd')
        self.student = Student.objects.create(user=self.u)          # no grade, like many real accounts
        self.skills = _skills()
        meta = {}
        from .taxonomy import topic_meta
        for g in topic_groups():
            for t in g['topics']:
                meta[t['slug']] = {**t, 'icon': g.get('icon', ''), 'grade': g.get('grade')}
        self.catalog = meta
        from qastudio import certification
        self._orig = certification.is_skill_live
        certification.is_skill_live = lambda slug: True

    def tearDown(self):
        from qastudio import certification
        certification.is_skill_live = self._orig

    def test_easy_breezer_is_pushed_up(self):
        for t in self.skills[:2]:
            for _ in range(8):
                ProblemInteraction.objects.create(user=self.u, topic=t, level='easy', is_correct=True)
        recs = recommend.recommendations(self.u, self.student, self.catalog)
        ups = [r for r in recs if r['reason'] == 'level_up']
        self.assertEqual({r['slug'] for r in ups}, set(self.skills[:2]))
        self.assertTrue(all(r['level'] == 'medium' for r in ups))
        # the rest are new skills of the grade they practise (inferred: 4), at medium since they're strong
        new = [r for r in recs if r['reason'] == 'new']
        self.assertTrue(new)
        self.assertTrue(all(r['info']['grade'] == 4 and r['level'] == 'medium' for r in new))
        self.assertEqual(len(recs), 4)

    def test_beginner_gets_starter_skills(self):
        self.student.grade = 3
        self.student.save()
        recs = recommend.recommendations(self.u, self.student, self.catalog)
        self.assertEqual(len(recs), 4)
        self.assertTrue(all(r['reason'] == 'new' and r['info']['grade'] == 3 and r['level'] == 'easy' for r in recs))

    def test_struggling_skill_is_offered_for_review(self):
        t = self.skills[0]
        for ok in [False] * 4 + [True] * 2:
            ProblemInteraction.objects.create(user=self.u, topic=t, level='hard', is_correct=ok)
        recs = recommend.recommendations(self.u, self.student, self.catalog)
        review = [r for r in recs if r['reason'] == 'review']
        self.assertEqual([(r['slug'], r['level']) for r in review], [(t, 'medium')])

    def test_home_shows_the_section(self):
        self.student.grade = 4
        self.student.save()
        self.client.login(username='kid', password='abcd')
        r = self.client.get('/?lang=fr')
        self.assertContains(r, 'Recommandé pour toi')
