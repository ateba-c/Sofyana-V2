"""
Export Applications samples for a *blind* solve:  python manage.py apps_blind_pack OUT.json

Each item carries only what a student sees — the story and question, in one language —
never the answer, the worked steps, the hints or the mistakes. Both languages are exported
separately, so a meaning that drifts between French and English shows up as a disagreement.

Solvers (AI reviewers, or people) return, per item:
    {"id": "<sample pk>:<lang>", "answer": "24", "unit": "billes",
     "confident": true, "ambiguous": false, "note": "…", "issues": ["…"]}
A mission item (``"kind": "mission"``) lists its checkpoints in order; the solver answers every one:
    {"id": …, "answers": ["104", "284", 1, "16"], …}   (a number as text, or the option number from 1)
and ``apps_blind_apply`` records the comparison with the key on each sample.
"""
import json
import re

from django.core.management.base import BaseCommand

from qastudio.models import AIReview, QuestionSample
from quiz import applications
from quiz.applications import missions

BLIND_MODEL_PREFIX = 'blind:'


def plain(text):
    from quiz.applications.missions import plain as flat
    return flat(re.sub(r'\*\*', '', text or '')).strip()


class Command(BaseCommand):
    help = 'Export student-visible text of Applications samples for an independent blind solve.'

    def add_arguments(self, parser):
        parser.add_argument('out')
        parser.add_argument('--all', action='store_true', help='include samples already blind-solved at this version')
        parser.add_argument('--status', default='UNREVIEWED', help='sample status to export (default UNREVIEWED)')

    def handle(self, out, all=False, status='UNREVIEWED', **opts):
        # regenerated samples (stale=True) are included: their current text is what needs solving
        qs = QuestionSample.objects.filter(skill__slug__in=list(applications.ALL_SKILLS), status=status) \
            .select_related('skill').order_by('id')
        items = []
        for s in qs:
            done = AIReview.objects.filter(sample=s, fingerprint=s.fingerprint,
                                           model__startswith=BLIND_MODEL_PREFIX).exists()
            if done and not all:
                continue
            for lang in ('fr', 'en'):
                item = {'id': f'{s.pk}:{lang}', 'lang': lang, 'grade': applications.ALL_SKILLS[s.skill.slug],
                        'text': plain(s.payload.get(f'prompt_{lang}'))}
                if s.payload.get('q_type') == 'mission':
                    item.update(kind='mission', goal=s.payload.get(f'goal_{lang}', ''), checkpoints=[
                        dict({'n': i + 1, 'type': c['type'], 'ask': plain(c[f'ask_{lang}'])},
                             **({'helper': True} if c.get('sub') else {}),
                             **({'unit': c.get(f'unit_{lang}', ''), 'answer_type': c.get('answer_type')} if c['type'] == 'number' else
                                {'options': [plain(o[f'label_{lang}']) for o in c['choices']]}),
                             **({'a': plain(c[f'a_{lang}']), 'b': plain(c[f'b_{lang}'])} if c['type'] == 'enough' else {}))
                        for i, c in enumerate(missions.flat_steps(s.payload))])
                items.append(item)
        with open(out, 'w', encoding='utf-8') as f:
            json.dump(items, f, ensure_ascii=False, indent=1)
        self.stdout.write(f'{len(items)} items ({len(items) // 2} samples) -> {out}')
