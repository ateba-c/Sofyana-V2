"""Seed Phase 2 French subject domains and skills (Grades 3-6: Syntaxe, Ponctuation, Vocabulaire, Dictée)."""
from django.db import migrations


def seed(apps, schema_editor):
    from quiz.french import FRENCH_SKILL_MAP, PHASE2_DOMAINS, PHASE2_SKILLS

    SkillDomain = apps.get_model('quiz', 'SkillDomain')
    Skill = apps.get_model('quiz', 'Skill')

    dom_by_slug = {}
    for d in PHASE2_DOMAINS:
        dom, _ = SkillDomain.objects.get_or_create(
            slug=d['slug'],
            defaults={
                'subject': d['subject'],
                'name_fr': d['name_fr'],
                'name_en': d['name_en'],
                'icon': d['icon'],
                'grade': d['grade'],
                'order': d['order'],
            },
        )
        dom_by_slug[d['slug']] = dom

    per_domain_order = {}
    created_slugs = []
    for slug, dom_slug, name_fr, name_en, ref, ans_type, desc_fr, desc_en, kw_fr, kw_en, _ in PHASE2_SKILLS:
        ord_n = per_domain_order.get(dom_slug, 0) + 1
        per_domain_order[dom_slug] = ord_n
        Skill.objects.get_or_create(
            slug=slug,
            defaults={
                'domain': dom_by_slug[dom_slug],
                'name_fr': name_fr,
                'name_en': name_en,
                'description_fr': desc_fr,
                'description_en': desc_en,
                'keywords_fr': kw_fr,
                'keywords_en': kw_en,
                'curriculum_ref': ref,
                'answer_type': ans_type,
                'generator_slug': slug,
                'level_sequence': ['easy', 'medium', 'hard'],
                'is_active': True,
                'order': ord_n,
            },
        )
        created_slugs.append(slug)

    all_skills = {s.slug: s for s in Skill.objects.filter(domain__subject='fr')}
    for slug in created_slugs:
        sk = all_skills.get(slug)
        m = FRENCH_SKILL_MAP.get(slug) or {}
        if not sk:
            continue
        changed = False
        for field, key in (('prereq', 'prereq'), ('next_skill', 'next'),
                           ('mastery_next', 'mastery_next'), ('downgrade', 'downgrade')):
            target_slug = m.get(key)
            target = all_skills.get(target_slug) if target_slug else None
            if target and getattr(sk, f'{field}_id') is None:
                setattr(sk, field, target)
                changed = True
        if changed:
            sk.save(update_fields=['prereq', 'next_skill', 'mastery_next', 'downgrade'])


def unseed(apps, schema_editor):
    from quiz.french import PHASE2_DOMAINS, PHASE2_SKILLS
    Skill = apps.get_model('quiz', 'Skill')
    SkillDomain = apps.get_model('quiz', 'SkillDomain')
    Skill.objects.filter(slug__in=[r[0] for r in PHASE2_SKILLS]).delete()
    SkillDomain.objects.filter(slug__in=[d['slug'] for d in PHASE2_DOMAINS]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('quiz', '0039_seed_french_phase1'),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
