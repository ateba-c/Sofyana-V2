"""French subject (upgrades.md §5): the Grades 3–6 catalogue — 38 domains, 83 skills — frozen in
0039_seed_french.json so this migration never changes when quiz/french evolves (later catalogue changes get
their own migration). Seeding shows nothing to children: French stays behind SOFYANA_FRENCH and the always-on
French certification gate (quiz/taxonomy.py, qastudio/certification.py)."""
import json
from pathlib import Path

from django.db import migrations

DATA = Path(__file__).with_suffix('.json')
LINKS = (('prereq', 'prereq'), ('next_skill', 'next'), ('mastery_next', 'mastery_next'), ('downgrade', 'downgrade'))


def seed(apps, schema_editor):
    SkillDomain = apps.get_model('quiz', 'SkillDomain')
    Skill = apps.get_model('quiz', 'Skill')
    data = json.loads(DATA.read_text(encoding='utf-8'))
    domains = {}
    for d in data['domains']:
        domains[d['slug']], _ = SkillDomain.objects.get_or_create(slug=d['slug'], defaults={
            'subject': 'fr', 'name_fr': d['name_fr'], 'name_en': d['name_en'],
            'icon': d['icon'], 'grade': d['grade'], 'order': d['order']})
    order, skills = {}, {}
    for s in data['skills']:
        order[s['domain']] = order.get(s['domain'], 0) + 1
        skills[s['slug']], _ = Skill.objects.get_or_create(slug=s['slug'], defaults={
            'domain': domains[s['domain']], 'name_fr': s['name_fr'], 'name_en': s['name_en'],
            'description_fr': s['description_fr'], 'description_en': s['description_en'],
            'keywords_fr': s['keywords_fr'], 'keywords_en': s['keywords_en'],
            'curriculum_ref': s['curriculum_ref'], 'answer_type': s['answer_type'],
            'generator_slug': s['slug'], 'level_sequence': ['easy', 'medium', 'hard'],
            'is_active': True, 'order': order[s['domain']]})
    for s in data['skills']:
        sk = skills[s['slug']]
        for field, key in LINKS:
            if s.get(key):
                setattr(sk, field, skills[s[key]])
        sk.save(update_fields=[f for f, _ in LINKS])


def unseed(apps, schema_editor):
    data = json.loads(DATA.read_text(encoding='utf-8'))
    apps.get_model('quiz', 'Skill').objects.filter(slug__in=[s['slug'] for s in data['skills']]).delete()
    apps.get_model('quiz', 'SkillDomain').objects.filter(slug__in=[d['slug'] for d in data['domains']]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('quiz', '0038_skilldomain_subject'),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
