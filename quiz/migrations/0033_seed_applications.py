"""Applications (2026-11): one « real-life problems » skill per grade 3–6, in its own domain.

The skills stay hidden from students until a story template of their grade is approved
in the QA Studio (see quiz/applications/__init__.py and quiz/taxonomy.py)."""
from django.db import migrations

GRADES = (3, 4, 5, 6)


def seed(apps, schema_editor):
    SkillDomain = apps.get_model('quiz', 'SkillDomain')
    Skill = apps.get_model('quiz', 'Skill')
    for g in GRADES:
        last = SkillDomain.objects.filter(grade=g).order_by('-order').first()
        domain, _ = SkillDomain.objects.get_or_create(
            slug=f'g{g}-applications',
            defaults={
                'name_fr': f'{g}e année — Problèmes de la vie courante',
                'name_en': f'Grade {g} — Real-Life Problems',
                'icon': '🌍', 'grade': g,
                'order': last.order if last else 999,     # after the grade's other domains (higher id)
            })
        Skill.objects.get_or_create(
            slug=f'applications-g{g}',
            defaults={
                'domain': domain,
                'name_fr': 'Problèmes mélangés',
                'name_en': 'Mixed problems',
                'description_fr': ('Des petites histoires de la vie de tous les jours : comparer, partager, '
                                   'payer, mesurer… Il faut choisir soi-même l’opération.'),
                'description_en': ('Short everyday stories: comparing, sharing, paying, measuring… '
                                   'The student chooses the operation.'),
                'keywords_fr': 'problème écrit, situation problème, histoire, vie courante, résolution de problèmes',
                'keywords_en': 'word problem, story problem, real life, problem solving, application',
                'generator_slug': f'applications-g{g}',
                'level_sequence': ['easy', 'medium', 'hard'],
                'answer_type': '',
                'order': 0,
            })


def unseed(apps, schema_editor):
    apps.get_model('quiz', 'Skill').objects.filter(slug__in=[f'applications-g{g}' for g in GRADES]).delete()
    apps.get_model('quiz', 'SkillDomain').objects.filter(slug__in=[f'g{g}-applications' for g in GRADES]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('quiz', '0032_interaction_item'),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
