"""
Build review packs: N fresh samples per skill (spread over its levels), with lint and
automatic checks, as JSON files a reviewer (human or AI) works through offline.

    python manage.py qa_review_pack --per-skill 10 --batches 8 --out review_pack/

Each sample is identified by (slug, level, seed, fingerprint): the same code regenerates
exactly the same question anywhere, so verdicts can be applied on another server with
``qa_apply_verdicts`` (which refuses any sample whose fingerprint differs).
"""
import inspect
import json
from pathlib import Path

from django.core.management.base import BaseCommand

from qastudio import ai_review, autocheck, services
from qastudio.lint import lint_payload
from qastudio.models import QuestionSample
from quiz.generators import GENERATORS, generator_for
from quiz.models import Skill


class Command(BaseCommand):
    help = 'Generate samples per skill and write JSON review packs.'

    def add_arguments(self, parser):
        parser.add_argument('--per-skill', type=int, default=10)
        parser.add_argument('--batches', type=int, default=8)
        parser.add_argument('--out', default='review_pack')
        parser.add_argument('--skills', nargs='*', help='only these slugs')

    def handle(self, *args, **o):
        out = Path(o['out']); out.mkdir(parents=True, exist_ok=True)
        skills = Skill.objects.select_related('domain').filter(slug__in=GENERATORS.keys()).order_by('domain__grade', 'slug')
        if o['skills']:
            skills = skills.filter(slug__in=o['skills'])
        packs = []
        for skill in skills:
            have = list(QuestionSample.objects.filter(skill=skill, status=QuestionSample.UNREVIEWED, stale=False))
            if len(have) < o['per_skill']:
                have += services.ingest(skill, o['per_skill'] - len(have))
            samples = []
            for s in have[:o['per_skill']]:
                desc = ai_review.describe(s, with_key=True)[0]
                desc['seed'], desc['fingerprint'] = s.seed, s.fingerprint
                desc['lint'] = [f"{f['severity']} {f['rule']} {f.get('lang', '')}: {f['message']}" for f in lint_payload(s.payload, skill.slug)]
                desc['autocheck'] = [f"{f['severity']} {f['rule']} {f.get('lang', '')}: {f['message']}"
                                     for f in autocheck.check_payload(s.payload)]
                samples.append(desc)
            gens = {lv: generator_for(skill.slug, lv) or GENERATORS[skill.slug] for lv in {s['level'] for s in samples}}
            src = sorted({f'{inspect.getsourcefile(g).split("quiz")[-1]}:{g.__name__}' for g in gens.values()})
            packs.append({'slug': skill.slug, 'name_fr': skill.name_fr, 'name_en': skill.name_en,
                          'grade': skill.domain.grade, 'domain': skill.domain.name_fr,
                          'levels': list(skill.level_sequence or []), 'generator': src, 'samples': samples})
            self.stdout.write(f'{skill.slug}: {len(samples)}')
        n = o['batches']
        for i in range(n):
            part = packs[i::n]
            (out / f'batch_{i + 1:02d}.json').write_text(json.dumps(part, ensure_ascii=False, indent=1), encoding='utf-8')
        self.stdout.write(self.style.SUCCESS(f'{len(packs)} skills, {sum(len(p["samples"]) for p in packs)} samples, {n} batches in {out}'))
