"""
Free tier and free months (Nov 2026).

- Free tier: a child can answer FREE_DAILY_QUESTIONS practice questions a day (settings, env
  SOFYANA_FREE_DAILY_QUESTIONS). 0 = no limit, which is the default until the premium
  subscription exists. Competition answers never count.
- Free month: the top `Competition.winners` of each grade get FREE_MONTH_DAYS of unlimited access
  (Student.free_until), given from the admin once the competition is closed and checked.
"""
import datetime

from django.conf import settings
from django.utils import timezone

FREE_MONTH_DAYS = 30


def daily_limit():
    return getattr(settings, 'FREE_DAILY_QUESTIONS', 0)


def is_unlimited(user):
    """No daily limit: limit off, staff, parent accounts, or a child with a free month running."""
    if not daily_limit() or user.is_staff or hasattr(user, 'parent_profile'):
        return True
    student = getattr(user, 'student', None)
    return bool(student and student.free_until and student.free_until >= timezone.localdate())


def counts_toward_limit(topic):
    """French practice never counts toward the free daily limit (upgrades.md §5.4 decision 6)."""
    from .taxonomy import subject_of
    return subject_of(topic) != 'fr'


def answered_today(user):
    from .models import ProblemInteraction
    from .taxonomy import french_slugs
    start = timezone.make_aware(datetime.datetime.combine(timezone.localdate(), datetime.time.min))
    qs = ProblemInteraction.objects.filter(user=user, entry__isnull=True, created_at__gte=start)
    fr = french_slugs()
    if fr:
        qs = qs.exclude(topic__in=fr)
    return qs.count()


def questions_left(user):
    """Practice questions left today, or None when unlimited."""
    if is_unlimited(user):
        return None
    return max(0, daily_limit() - answered_today(user))


def give_free_month(student, days=FREE_MONTH_DAYS):
    """Adds `days` to the free access, after the current free period if one is running."""
    today = timezone.localdate()
    base = student.free_until if student.free_until and student.free_until >= today else today - datetime.timedelta(days=1)
    student.free_until = base + datetime.timedelta(days=days)
    student.save(update_fields=['free_until'])
    return student.free_until
