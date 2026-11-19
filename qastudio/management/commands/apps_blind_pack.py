"""
Export Applications samples for a *blind* solve:  python manage.py apps_blind_pack OUT.json

Each item carries only what a student sees — the story and question, in one language —
never the answer, the worked steps, the hints or the mistakes. Both languages are exported
separately, so a meaning that drifts between French and English shows up as a disagreement.

Solvers (AI reviewers, or people) return, per item:
    {"id": "<sample pk>:<lang>", "answer": "24", "unit": "billes",
     "confident": true, "ambiguous": false, "note": "…", "issues": ["…"]}
and ``apps_blind_apply`` records the comparison with the key on each sample.
"""
import json
import re

from django.core.management.base import BaseCommand

from qastudio.models import AIReview, QuestionSample
from quiz import applications

BLIND_MODEL_PREFIX = 'blind:'


def plain(text):
    return re.sub(r'\*\*', '', text or '').strip()


class Command(BaseCommand):
    help = 'Export student-visible text of Applications samples for an independent blind solve.'

    def add_arguments(self, parser):
        parser.add_argument('out')
        parser.add_argument('--all', action='store_true', help='include samples already blind-solved at this version')
        parser.add_argument('--status', default='UNREVIEWED', help='sample status to export (default UNREVIEWED)')

    def handle(self, out, all=False, status='UNREVIEWED', **opts):
        # regenerated samples (stale=True) are included: their current text is what needs solving
        qs = QuestionSample.objects.filter(skill__slug__in=list(applications.SKILLS), status=status) \
            .select_related('skill').order_by('id')
        items = []
        for s in qs:
            done = AIReview.objects.filter(sample=s, fingerprint=s.fingerprint,
                                           model__startswith=BLIND_MODEL_PREFIX).exists()
            if done and not all:
                continue
            for lang in ('fr', 'en'):
                items.append({'id': f'{s.pk}:{lang}', 'lang': lang, 'grade': applications.SKILLS[s.skill.slug],
                              'text': plain(s.payload.get(f'prompt_{lang}'))})
        with open(out, 'w', encoding='utf-8') as f:
            json.dump(items, f, ensure_ascii=False, indent=1)
        self.stdout.write(f'{len(items)} items ({len(items) // 2} samples) -> {out}')
