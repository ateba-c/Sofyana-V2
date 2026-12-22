"""Key-skill tracks as assignable skills (2026-12): ``rule3-g3`` … ``rule3-g6`` = the rule-of-three missions of a
grade (quiz/applications TRACK_SKILLS). Listed only once a mission of the track is live (quiz/taxonomy.py)."""
from django.db import migrations

GRADES = (3, 4, 5, 6)


def seed(apps, schema_editor):
    SkillDomain = apps.get_model('quiz', 'SkillDomain')
    Skill = apps.get_model('quiz', 'Skill')
    for g in GRADES:
        domain = SkillDomain.objects.filter(slug=f'g{g}-applications').first()
        if domain is None:
            continue
        Skill.objects.get_or_create(
            slug=f'rule3-g{g}',
            defaults={
                'domain': domain,
                'name_fr': 'Règle de trois (missions)',
                'name_en': 'Rule of three (missions)',
                'description_fr': ('Compétence clé : trouver l’unité, écrire ce que l’on sait et ce que l’on cherche, '
                                   'puis trouver le nombre manquant. Prix, vitesses, conversions, recettes.'),
                'description_en': ('Key skill: find the unit, write what you know and what you look for, then find '
                                   'the missing number. Prices, speeds, conversions, recipes.'),
                'keywords_fr': 'règle de trois, proportionnalité, taux unitaire, prix unitaire, conversion, mission',
                'keywords_en': 'rule of three, proportion, unit rate, unit price, conversion, mission',
                'generator_slug': f'rule3-g{g}',
                'level_sequence': ['easy', 'medium', 'hard'],
                'answer_type': '',
                'order': 2,
            })


def unseed(apps, schema_editor):
    apps.get_model('quiz', 'Skill').objects.filter(slug__in=[f'rule3-g{g}' for g in GRADES]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('quiz', '0040_missions_g3_g5'),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
