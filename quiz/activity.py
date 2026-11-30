"""
Time spent and the day-by-day journal, shared by the parent dashboard and the child's progress page.

Time spent is measured from the answers' timestamps, not only from each question's own
timer: the timer runs from showing a question to submitting it, so the time spent reading
the feedback and the explanation (often longer than answering) was never counted.
For each answer:
  - it came within SESSION_GAP of the previous answer → the whole gap counts (answering,
    reading the feedback, moving on);
  - otherwise it starts a new sitting → only its own timer counts.
Past days are recomputed the same way, nothing to migrate.
"""
from datetime import timedelta

from django.db.models import Count, Q, Sum
from django.utils import timezone

SESSION_GAP = 300          # seconds; same cap as one question's timer (views.MAX_QUESTION_SECONDS)


def active_seconds(rows):
    """rows: (created_at, time_taken_seconds) in time order -> list of seconds counted for each."""
    out, prev = [], None
    for at, own in rows:
        gap = (at - prev).total_seconds() if prev else None
        out.append(int(gap) if gap is not None and 0 <= gap <= SESSION_GAP else int(own or 0))
        prev = at
    return out


def seconds_since_last(user, now=None):
    """Time to count for an answer given now (same rule as active_seconds), before it is saved."""
    from .models import ProblemInteraction
    last = ProblemInteraction.objects.filter(user=user).order_by('-created_at').values_list('created_at', flat=True).first()
    if not last:
        return None
    gap = ((now or timezone.now()) - last).total_seconds()
    return int(gap) if 0 <= gap <= SESSION_GAP else None


def _day_bounds(day):
    tz = timezone.get_current_timezone()
    start = timezone.make_aware(timezone.datetime.combine(day, timezone.datetime.min.time()), tz)
    return start, start + timedelta(days=1)


def minutes_by_day(user, since_day):
    """{local date: minutes} from since_day to today."""
    from .models import ProblemInteraction
    start, _ = _day_bounds(since_day)
    # one answer before the window, so the first answer of the window gets its real gap
    rows = list(ProblemInteraction.objects.filter(user=user, created_at__gte=start - timedelta(seconds=SESSION_GAP))
                .order_by('created_at').values_list('created_at', 'time_taken_seconds'))
    secs = {}
    for (at, _), s in zip(rows, active_seconds(rows)):
        if at >= start:
            d = timezone.localtime(at).date()
            secs[d] = secs.get(d, 0) + s
    return {d: round(s / 60) for d, s in secs.items()}


def daily_log(user, lang, topic_label, days=14):
    """Most recent day first, only days with answers: date, total, correct, pct, stars, minutes, topics."""
    from .models import ProblemInteraction
    today = timezone.localdate()
    first = today - timedelta(days=days - 1)
    qs = ProblemInteraction.objects.filter(user=user, created_at__date__gte=first)
    rows = {r['created_at__date']: r for r in qs.values('created_at__date').annotate(
        total=Count('id'), correct=Count('id', filter=Q(is_correct=True)), stars=Sum('points_earned'))}
    topics = {}
    for r in qs.values('created_at__date', 'topic').annotate(n=Count('id')).order_by('-n'):
        topics.setdefault(r['created_at__date'], []).append(topic_label(r['topic'], lang))
    minutes = minutes_by_day(user, first)
    out = []
    for i in range(days):
        d = today - timedelta(days=i)
        r = rows.get(d)
        if not r:
            continue
        out.append({'date': d, 'total': r['total'], 'correct': r['correct'],
                    'pct': round(r['correct'] / r['total'] * 100), 'stars': r['stars'] or 0,
                    'minutes': minutes.get(d, 0), 'topics': topics.get(d, [])[:4]})
    return out


def week_activity(user, lang, topic_label, days=14):
    """What the parent dashboard shows for a child, and the child sees on their own Progress page:
    this week's totals (Monday on), 7-day bars and the daily journal."""
    from .models import ProblemInteraction
    today = timezone.localdate()
    week_start = today - timedelta(days=today.weekday())
    week = ProblemInteraction.objects.filter(user=user, created_at__date__gte=week_start)
    agg = week.aggregate(total=Count('id'), correct=Count('id', filter=Q(is_correct=True)),
                         stars=Sum('points_earned'))
    log = daily_log(user, lang, topic_label, days=days)
    by_day = {e['date']: e for e in log}
    return {
        'week_minutes': sum(minutes_by_day(user, week_start).values()),
        'week_total': agg['total'],
        'week_correct': agg['correct'],
        'week_accuracy': round(agg['correct'] / agg['total'] * 100) if agg['total'] else 0,
        'stars_week': agg['stars'] or 0,
        'active_days': week.values('created_at__date').distinct().count(),
        'daily_bars': [by_day.get(today - timedelta(days=i), {'date': today - timedelta(days=i), 'total': 0})
                       for i in range(6, -1, -1)],
        'daily_log': log,
    }


def _preview(review, n=90):
    """First words of the question, plain text, for the collapsed row."""
    if not review:
        return ''
    q = review.get('q') or {}
    text = q.get(f"prompt_{review.get('lang', 'fr')}") or q.get('prompt_fr') or q.get('prompt_en') or ''
    text = ' '.join(text.replace('**', '').split())
    return text if len(text) <= n else text[:n - 1].rsplit(' ', 1)[0] + '…'


def explanation(review):
    if not review:
        return ''
    q = review.get('q') or {}
    return q.get('explanation_fr' if review.get('lang') == 'fr' else 'explanation_en') or q.get('explanation_en') or ''


def _reviewable(p):
    """Competition answers open once the competition is closed."""
    return not p.entry_id or p.entry.competition.status() == 'closed'


def day_detail(user, day, lang, topic_label):
    """The answers of one day, grouped into sittings and, inside a sitting, into runs of the same skill."""
    from .models import ProblemInteraction
    start, end = _day_bounds(day)
    items = list(ProblemInteraction.objects.filter(user=user, created_at__gte=start - timedelta(seconds=SESSION_GAP),
                                                   created_at__lt=end).select_related('entry__competition').order_by('created_at'))
    secs = active_seconds([(p.created_at, p.time_taken_seconds) for p in items])
    sittings, prev = [], None
    for p, s in zip(items, secs):
        if p.created_at < start:
            prev = p.created_at
            continue
        if prev is None or (p.created_at - prev).total_seconds() > SESSION_GAP or not sittings:
            sittings.append({'start': timezone.localtime(p.created_at), 'seconds': 0, 'total': 0, 'correct': 0, 'runs': []})
        cur = sittings[-1]
        cur['end'] = timezone.localtime(p.created_at)
        cur['seconds'] += s
        cur['total'] += 1
        cur['correct'] += p.is_correct
        if not cur['runs'] or cur['runs'][-1]['slug'] != p.topic:
            cur['runs'].append({'slug': p.topic, 'topic': topic_label(p.topic, lang), 'answers': [], 'correct': 0})
        run = cur['runs'][-1]
        run['answers'].append({'id': p.pk, 'at': timezone.localtime(p.created_at), 'level': p.level,
                               'is_correct': p.is_correct, 'seconds': p.time_taken_seconds,
                               'stars': p.points_earned, 'review': bool(p.review) and _reviewable(p), 'preview': _preview(p.review),
                               'competition': p.entry.competition if p.entry_id else None})
        run['correct'] += p.is_correct
        prev = p.created_at
    for s in sittings:
        s['minutes'] = round(s['seconds'] / 60)
        s['pct'] = round(s['correct'] / s['total'] * 100)
    total = sum(s['total'] for s in sittings)
    correct = sum(s['correct'] for s in sittings)
    return {'day': day, 'sittings': sittings, 'total': total, 'correct': correct, 'wrong': total - correct,
            'pct': round(correct / total * 100) if total else 0,
            'minutes': round(sum(s['seconds'] for s in sittings) / 60),
            'stars': sum(a['stars'] for s in sittings for r in s['runs'] for a in r['answers']),
            'has_reviews': any(a['review'] for s in sittings for r in s['runs'] for a in r['answers'])}
