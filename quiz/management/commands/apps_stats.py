"""
How live story templates do with real students:  python manage.py apps_stats [--days 30] [--min 20]

Per template: attempts, success rate, the most frequent known mistakes. A template whose success
rate is far below the other stories of its grade (with enough attempts) is flagged: its wording
is the first suspect. Take it offline by rejecting one of its samples in the QA Studio.
"""
from collections import Counter, defaultdict
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from quiz import applications
from quiz.models import ProblemInteraction


class Command(BaseCommand):
    help = 'Success rate and frequent mistakes per Applications template.'

    def add_arguments(self, parser):
        parser.add_argument('--days', type=int, default=30)
        parser.add_argument('--min', type=int, default=20, help='attempts needed before a template can be flagged')
        parser.add_argument('--gap', type=int, default=25, help='flag when this many points below the grade average')

    def handle(self, days=30, min=20, gap=25, **opts):
        since = timezone.now() - timedelta(days=days)
        rows = ProblemInteraction.objects.filter(topic__in=list(applications.SKILLS), created_at__gte=since) \
            .values_list('topic', 'item', 'is_correct', 'error_type')
        per = defaultdict(lambda: {'n': 0, 'ok': 0, 'errors': Counter()})
        grade = defaultdict(lambda: [0, 0])
        for topic, item, ok, err in rows:
            p = per[(topic, item or '?')]
            p['n'] += 1
            p['ok'] += ok
            if not ok and err:
                p['errors'][err] += 1
            grade[topic][0] += 1
            grade[topic][1] += ok
        if not per:
            self.stdout.write(f'No Applications attempts in the last {days} days.')
            return
        for topic in sorted(grade):
            n, ok = grade[topic]
            avg = 100 * ok / n
            self.stdout.write(f'{topic}: {n} attempts, {avg:.0f}% right')
            for (t, item), p in sorted(per.items(), key=lambda kv: kv[0]):
                if t != topic:
                    continue
                rate = 100 * p['ok'] / p['n']
                flag = 'CHECK' if p['n'] >= min and rate < avg - gap else '     '
                top = ', '.join(f'{e} x{c}' for e, c in p['errors'].most_common(3))
                self.stdout.write(f'  {flag} {item:<22} {p["n"]:>5} attempts {rate:>4.0f}% right   {top}')
