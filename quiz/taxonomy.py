"""
Read-side helpers for the skill taxonomy.

Views and templates ask these functions instead of importing the hardcoded
lists from ``quiz.generators``.  Results come from the database (SkillDomain /
Skill) and are cached in-process; the cache is dropped whenever a Skill or
SkillDomain is saved or deleted.  If the tables are empty (fresh checkout
before the seed migration ran) we fall back to the legacy lists so nothing
breaks.
"""
import time

from django.conf import settings
from django.db.models.signals import post_save, post_delete

_cache = {}
# With the QA gate on, certifications change from the Studio (maybe in another gunicorn
# worker), so the gated lists are rebuilt at most this many seconds after a change.
GATE_TTL = 30


def invalidate(**kwargs):
    _cache.clear()


def _load():
    flags = (
        bool(getattr(settings, 'SHOW_EARLY_GRADES', False)),
        bool(getattr(settings, 'QA_GATE_ENABLED', False)),
        bool(getattr(settings, 'FRENCH_ENABLED', False)),
    )
    if 'groups' in _cache and _cache.get('flags') == flags:
        # Applications appear once a story is approved in the Studio (maybe from another worker),
        # so the lists are rebuilt every GATE_TTL seconds, like with the QA gate on.
        if time.time() - _cache['loaded_at'] < GATE_TTL:
            return
        _cache.clear()
    elif 'groups' in _cache:
        _cache.clear()
    _cache['loaded_at'] = time.time()
    _cache['flags'] = flags
    from .models import Skill
    try:
        all_subjects = dict(Skill.objects.select_related('domain').values_list('slug', 'domain__subject'))
        skills = list(
            Skill.objects.filter(is_active=True)
            .select_related('domain', 'prereq', 'next_skill', 'mastery_next', 'downgrade')
            .order_by('domain__order', 'domain_id', 'order', 'id')
        )
    except Exception:            # table missing (pre-migration) → legacy fallback
        all_subjects = {}
        skills = []
    _cache['subjects'] = all_subjects
    if not skills:
        from .generators import TOPIC_GROUPS, SKILL_MAP
        _cache['groups'] = [dict(g, subject=g.get('subject', 'math'), topics=[dict(t) for t in g['topics']])
                            for g in TOPIC_GROUPS]
        _cache['skill_map'] = dict(SKILL_MAP)
        _cache['answer_types'] = {}
    else:
        groups, by_domain = [], {}
        skill_map, answer_types = {}, {}
        for s in skills:
            d = s.domain
            if d.id not in by_domain:
                by_domain[d.id] = {
                    'slug': d.slug, 'subject': d.subject,
                    'name_en': d.name_en, 'name_fr': d.name_fr or d.name_en,
                    'icon': d.icon, 'grade': d.grade, 'topics': [],
                }
                groups.append(by_domain[d.id])
            by_domain[d.id]['topics'].append({
                'slug': s.slug, 'name_en': s.name_en, 'name_fr': s.name_fr or s.name_en,
            })
            skill_map[s.slug] = {
                'prereq':         s.prereq.slug if s.prereq else None,
                'next':           s.next_skill.slug if s.next_skill else None,
                'mastery_next':   s.mastery_next.slug if s.mastery_next else None,
                'downgrade':      s.downgrade.slug if s.downgrade else None,
                'level_sequence': s.level_sequence or ['easy', 'medium', 'hard'],
            }
            if s.answer_type:
                answer_types[s.slug] = s.answer_type
        _cache['groups'] = groups
        _cache['skill_map'] = skill_map
        _cache['answer_types'] = answer_types

    if not getattr(settings, 'SHOW_EARLY_GRADES', False):
        # D1: grades 1–2 are built but not shown yet (direct practice URLs still work)
        _cache['groups'] = [g for g in _cache['groups'] if not g.get('grade') or g['grade'] >= 3]

    # Applications: listed only once a story template of that grade is live (always on, see quiz/applications)
    from . import applications
    _cache['groups'] = [dict(g, topics=[t for t in g['topics']
                                        if not applications.is_template_skill(t['slug']) or applications.has_live(t['slug'])])
                        for g in _cache['groups']]
    _cache['groups'] = [g for g in _cache['groups'] if g['topics']]

    # French subject (upgrades.md §5): off by default (kill switch); when on, always QA-gated
    # independent of QA_GATE_ENABLED so uncertified French skills never appear to students.
    live = None
    if not getattr(settings, 'FRENCH_ENABLED', False):
        _cache['groups'] = [g for g in _cache['groups'] if g.get('subject', 'math') != 'fr']
    else:
        from qastudio.certification import live_slugs
        live = live_slugs()
        fr_gated = []
        for g in _cache['groups']:
            if g.get('subject', 'math') == 'fr':
                topics = [t for t in g['topics'] if t['slug'] in live]
                if topics:
                    fr_gated.append(dict(g, topics=topics))
            else:
                fr_gated.append(g)
        _cache['groups'] = fr_gated

    if getattr(settings, 'QA_GATE_ENABLED', False):
        # QA Studio gate: only skills certified by reviewers (or force-unlocked) are listed.
        if live is None:
            from qastudio.certification import live_slugs
            live = live_slugs()
        gated = []
        for g in _cache['groups']:
            topics = [t for t in g['topics'] if t['slug'] in live]
            if topics:
                gated.append(dict(g, topics=topics))
        _cache['groups'] = gated

    meta = {}
    for g in _cache['groups']:
        subj = g.get('subject', 'math')
        for t in g['topics']:
            meta[t['slug']] = {
                'slug': t['slug'],
                'subject': subj,
                'group_en': g['name_en'], 'group_fr': g['name_fr'], 'group_icon': g['icon'],
                'grade': g.get('grade'),
                'name_en': t['name_en'], 'name_fr': t['name_fr'],
            }
    _cache['meta'] = meta
    _cache['index'] = [
        {'slug': t['slug'], 'subject': g.get('subject', 'math'),
         'en': t['name_en'], 'fr': t['name_fr'], 'icon': g['icon'],
         'gen': g['name_en'], 'gen_fr': g['name_fr'], 'grade': g.get('grade')}
        for g in _cache['groups'] for t in g['topics']
    ]


def topic_groups():
    """[{name_en, name_fr, icon, grade, topics: [{slug, name_en, name_fr}]}] — same shape as legacy TOPIC_GROUPS."""
    _load()
    return _cache['groups']


def topic_meta():
    """{slug: {slug, group_en, group_fr, group_icon, grade, name_en, name_fr}}"""
    _load()
    return _cache['meta']


def skill_map():
    """{slug: {prereq, next, mastery_next, downgrade, level_sequence}} — same shape as legacy SKILL_MAP."""
    _load()
    return _cache['skill_map']


def skill_index():
    """Flat list for the search widget: [{slug, en, fr, icon, gen, gen_fr, grade}]"""
    _load()
    return _cache['index']


def answer_type_for(slug):
    """Editor-declared answer type for a skill, or '' to infer from the problem."""
    _load()
    return _cache['answer_types'].get(slug, '')


def available_grades():
    return sorted({g['grade'] for g in topic_groups() if g.get('grade')})


def french_available():
    """French is on (SOFYANA_FRENCH) and at least one French skill is live: only then is the subject offered."""
    if not getattr(settings, 'FRENCH_ENABLED', False):
        return False
    return any(g.get('subject') == 'fr' for g in topic_groups())


def _code_french_slugs():
    """French skills declared in code (quiz/french): French even before their Skill rows are seeded."""
    from .french import FRENCH_GENERATORS
    return frozenset(FRENCH_GENERATORS)


def subject_of(slug):
    """'math' or 'fr' for any skill slug (works even when the skill is hidden, uncertified or not seeded)."""
    if slug in _code_french_slugs():
        return 'fr'
    _load()
    return _cache.get('subjects', {}).get(slug, 'math')


def french_slugs():
    """All skill slugs belonging to the French subject (including hidden / uncertified)."""
    _load()
    db = frozenset(slug for slug, subj in _cache.get('subjects', {}).items() if subj == 'fr')
    return db | _code_french_slugs()


def connect_signals():
    from .models import Skill, SkillDomain
    for model in (Skill, SkillDomain):
        post_save.connect(invalidate, sender=model, weak=False, dispatch_uid=f'taxonomy_save_{model.__name__}')
        post_delete.connect(invalidate, sender=model, weak=False, dispatch_uid=f'taxonomy_del_{model.__name__}')
