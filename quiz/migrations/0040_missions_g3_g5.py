"""Missions for grades 3 and 5 (2026-12, « Unit bridges » / rule of three): the same « Missions » skill as 0037,
for the two grades that now have missions."""
from django.db import migrations

GRADES = (3, 5)


def seed(apps, schema_editor):
    SkillDomain = apps.get_model('quiz', 'SkillDomain')
    Skill = apps.get_model('quiz', 'Skill')
    for g in GRADES:
        last = SkillDomain.objects.filter(grade=g).order_by('-order').first()
        domain, _ = SkillDomain.objects.get_or_create(
            slug=f'g{g}-applications',
            defaults={'name_fr': f'{g}e année — Problèmes de la vie courante',
                      'name_en': f'Grade {g} — Real-Life Problems',
                      'icon': '🌍', 'grade': g, 'order': last.order if last else 999})
        Skill.objects.get_or_create(
            slug=f'missions-g{g}',
            defaults={
                'domain': domain,
                'name_fr': 'Missions',
                'name_en': 'Missions',
                'description_fr': ('Un vrai problème en plusieurs étapes : chaque étape est vérifiée et mène au but. '
                                   'Comprendre, choisir les données utiles, calculer, vérifier.'),
                'description_en': ('A real problem in several steps: each step is checked and leads to the goal. '
                                   'Understand, pick the useful data, compute, check.'),
                'keywords_fr': 'mission, problème en plusieurs étapes, règle de trois, résolution de problèmes',
                'keywords_en': 'mission, multi-step problem, rule of three, unit rate, problem solving',
                'generator_slug': f'missions-g{g}',
                'level_sequence': ['easy', 'medium', 'hard'],
                'answer_type': '',
                'order': 1,
            })


def unseed(apps, schema_editor):
    apps.get_model('quiz', 'Skill').objects.filter(slug__in=[f'missions-g{g}' for g in GRADES]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('quiz', '0039_seed_french'),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
