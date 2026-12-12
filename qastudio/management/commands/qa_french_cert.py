"""
Inspect or revoke AI-only certifications for French skills (upgrades.md §5.7.1).

    python manage.py qa_french_cert --list
    python manage.py qa_french_cert --revoke
    python manage.py qa_french_cert --revoke-skill fr-g3-present-er
"""
from django.core.management.base import BaseCommand

from qastudio import certification
from qastudio.models import QuestionSample, SkillCertification
from quiz.models import Skill


class Command(BaseCommand):
    help = 'List or revoke AI-only certifications on French-subject skills.'

    def add_arguments(self, parser):
        parser.add_argument('--list', action='store_true', help='List French skills and their certification source')
        parser.add_argument('--revoke', action='store_true', help='Revoke ALL AI-only sample approvals')
        parser.add_argument('--revoke-skill', action='append', default=[], help='Revoke AI approvals for specific slug(s)')

    def handle(self, *args, **opts):
        if opts['revoke'] or opts['revoke_skill']:
            slugs = opts['revoke_skill'] or None
            changed = certification.revoke_ai_certifications(skill_slugs=slugs)
            if not changed:
                self.stdout.write('No AI-approved samples found.')
                return
            for slug, state in changed:
                self.stdout.write(f'  revoked {slug} → {state}')
            self.stdout.write(self.style.SUCCESS(f'Revoked AI approvals on {len(changed)} skill(s).'))
            return

        skills = Skill.objects.filter(domain__subject='fr').select_related('domain').order_by('domain__grade', 'slug')
        certs = {c.skill_id: c for c in SkillCertification.objects.filter(skill__in=skills)}
        if not skills:
            self.stdout.write('No French skills in database.')
            return
        for sk in skills:
            c = certs.get(sk.pk)
            h = certification.human_approved_count(sk)
            a = certification.ai_approved_count(sk)
            models = list(QuestionSample.objects.filter(skill=sk, ai_approved=True)
                          .values_list('ai_approved_model', 'ai_approved_prompt_version').distinct()[:2])
            meta = ', '.join(f'{m}/{v}' for m, v in models) if models else '—'
            state = c.state if c else 'LOCKED'
            by = (c.certified_by or '—') if c else '—'
            self.stdout.write(f'{sk.slug:<32} {state:<10} by={by:<6} human={h} ai={a} [{meta}]')
