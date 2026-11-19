"""
Apply review verdicts produced offline (qa_review_pack -> reviewer -> verdict JSON).

    python manage.py qa_apply_verdicts verdicts/*.json --reviewer claude_reviewer [--dry-run]

Verdict file: a JSON list of
    {"slug", "level", "seed", "fingerprint", "verdict": "approve"|"rework"|"reject",
     "criteria": {rendering, clarity, structure, accuracy, ambiguity, hint_quality: bool}, "note": "..."}

For each verdict the sample is regenerated HERE from (slug, level, seed). If its fingerprint
differs from the reviewed one (different code), the verdict is skipped: nobody approves a
question they did not see. Votes go through services.vote, so the audit trail, the
6-criteria rule and certification work exactly as for a human reviewer.
"""
import json

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError

from qastudio import sampling, services
from qastudio.models import QuestionSample, ReviewerProfile
from quiz.models import Skill


class Command(BaseCommand):
    help = 'Apply offline review verdicts as a named reviewer (fingerprint-checked).'

    def add_arguments(self, parser):
        parser.add_argument('files', nargs='+')
        parser.add_argument('--reviewer', required=True, help='username; created as a pedagogical reviewer if missing')
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **o):
        user, created = User.objects.get_or_create(username=o['reviewer'])
        if created:
            user.set_unusable_password()          # an audit identity, not a login
            user.save()
        ReviewerProfile.objects.get_or_create(user=user, defaults={'role': ReviewerProfile.REVIEWER, 'all_skills': True})
        verdicts = []
        for f in o['files']:
            verdicts += json.load(open(f, encoding='utf-8'))
        stats = {'approve': 0, 'rework': 0, 'reject': 0, 'skipped_changed': 0, 'skipped_unknown': 0, 'already': 0, 'refused': 0}
        skills = {s.slug: s for s in Skill.objects.all()}
        for v in verdicts:
            skill = skills.get(v['slug'])
            if skill is None:
                stats['skipped_unknown'] += 1
                continue
            try:
                payload = sampling.generate(v['slug'], v['level'], int(v['seed']), template=v.get('template'))
            except Exception:
                stats['skipped_unknown'] += 1
                continue
            fp = sampling.fingerprint(payload)
            if fp != v['fingerprint']:
                stats['skipped_changed'] += 1
                self.stdout.write(f"changed since review, skipped: {v['slug']} {v['level']} {v['seed']}")
                continue
            # The exact sample (same seed): an older sample with the same content but another
            # seed would regenerate differently once the generator changes, and lose the approval.
            sample = QuestionSample.objects.filter(skill=skill, seed=int(v['seed']), level=v['level']).first()
            if sample is not None and sample.fingerprint != fp:
                # Same seed, older content (the generator changed since): regenerate it in place,
                # so the vote applies to exactly the question that was reviewed.
                services.refresh(sample)
                sample.refresh_from_db()
                if sample.fingerprint != fp:
                    stats['skipped_changed'] += 1
                    continue
            if sample and sample.status != QuestionSample.UNREVIEWED and sample.reviewed_by_id and sample.reviewed_by_id != user.pk:
                stats['already'] += 1              # a human already decided: never overwrite
                continue
            if o['dry_run']:
                stats[v['verdict']] += 1
                continue
            if sample is None:
                sample = services._store(skill, v['level'], int(v['seed']), payload, fp, user)
            action = {'approve': services.APPROVE, 'rework': services.REWORK, 'reject': services.REJECT}[v['verdict']]
            note = ('[revue IA Claude] ' + (v.get('note') or '')).strip()
            try:
                services.vote(sample, user, action, checklist=v.get('criteria') or {}, note=note)
                stats[v['verdict']] += 1
            except services.QAError as e:
                stats['refused'] += 1
                self.stdout.write(f"refused {v['slug']} {v['seed']}: {e}")
        self.stdout.write(self.style.SUCCESS(json.dumps(stats)))
