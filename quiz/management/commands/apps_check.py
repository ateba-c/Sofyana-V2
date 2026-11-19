"""
Vet application templates before review:  python manage.py apps_check [ids…] [-n 300] [--show 2]

Runs the static checks and ``-n`` sampled draws per template (see quiz/applications/checks.py),
prints every finding, and optionally ``--show`` a few rendered problems per template so the
author can read them. Exits with status 1 when any template has an error.
"""
import random

from django.core.management.base import BaseCommand, CommandError

from quiz import applications as apps
from quiz.applications import checks, engine


class Command(BaseCommand):
    help = 'Check application templates (static rules + sampled draws).'

    def add_arguments(self, parser):
        parser.add_argument('ids', nargs='*', help='template ids (default: all)')
        parser.add_argument('-n', type=int, default=300, help='draws per template')
        parser.add_argument('--show', type=int, default=0, help='print this many sample problems per template')
        parser.add_argument('--lang', default='fr', choices=['fr', 'en', 'both'])

    def handle(self, *args, ids=None, n=300, show=0, lang='fr', **opts):
        apps.reload()
        templates = apps.templates()
        chosen = [templates[i] for i in ids] if ids else list(templates.values())
        unknown = set(ids or []) - set(templates)
        if unknown:
            raise CommandError(f'unknown template(s): {sorted(unknown)}')
        bad = 0
        for t in chosen:
            found = checks.check(t, n)
            errors = [f for f in found if f['level'] == 'error']
            bad += bool(errors)
            mark = self.style.ERROR('✗') if errors else (self.style.WARNING('!') if found else self.style.SUCCESS('✓'))
            self.stdout.write(f'{mark} {t.id:<22} {t.schema:<18} g{",".join(map(str, t.grades)):<5} {t.level:<6} {t.source}')
            for f in found:
                self.stdout.write(f"    {f['level']:<5} {f['rule']:<14} {f['message']}")
            if show and not errors:
                rnd = random.Random(7)
                for i in range(show):
                    random.seed(rnd.randrange(1, 2 ** 31))
                    p = engine.build(t)
                    for lg in (['fr', 'en'] if lang == 'both' else [lang]):
                        self.stdout.write(f'    — [{lg}] {p[f"prompt_{lg}"]}')
                        self.stdout.write(f'      réponse: {p["correct_answers"][0]} {p[f"unit_{lg}"]}'.rstrip())
                        self.stdout.write(f'      indice: {p[f"hint_{lg}"]}')
                        for line in p[f'explanation_{lg}'].split('\n'):
                            self.stdout.write(f'      {line}')
                        for m in p['misconceptions']:
                            self.stdout.write(f'      si {m["value"]} → {m[f"feedback_{lg}"]}')
        self.stdout.write(f'\n{len(chosen) - bad}/{len(chosen)} templates pass.')
        if bad:
            raise SystemExit(1)
