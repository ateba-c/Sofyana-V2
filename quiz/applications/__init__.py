"""
Applications — real-life word problems that mix the skills of a grade.

Each grade has one practice skill, ``applications-g3`` … ``applications-g6``.
A problem comes from a *template* (``templates/*.json``): the maths of a story
written as a small model, from which the text, answer, worked steps, hints and
mistake feedback are all computed (see ``engine.py``).

A template reaches students only when it is **live**:
  1. it passes the static checks (``checks.static_check``) — re-checked at load;
  2. at least ``APPLICATIONS_TEMPLATE_THRESHOLD`` of its samples *pass*: approved by a human
     in the QA Studio, or (``APPLICATIONS_AI_APPROVAL``, on by default) solved blind in French
     and English with a clean result at the sample's current fingerprint;
  3. none of its samples is blocked: rejected or flagged by a human, or a current blind solve
     that disagrees with the key or calls the text ambiguous ("major").
This gate does not depend on ``QA_GATE_ENABLED``: unreviewed stories are never served.
"""
import random
import time

from django.conf import settings

GRADES = (3, 4, 5, 6)
SKILLS = {f'applications-g{g}': g for g in GRADES}


def generator(slug):
    """The skill's entry in quiz.generators.GENERATORS.

    gen(level, template=id)  draws that template (QA ingest / refresh / reports, and the practice
                             page, which first picks an *approved* template with ``pick_live``).
    gen(level)               any template that passes the static checks — for tests and previews.
                             Students never reach this form: practice_next always passes a template.
    """
    def gen(level='medium', template=None):
        return build(template) if template else draft(slug, level)
    gen.__name__ = f'applications_g{SKILLS[slug]}'
    gen.is_applications = True
    return gen


# Defined before the engine import: quiz.generators (imported by the engine) registers these.
GENERATORS = {slug: generator(slug) for slug in SKILLS}

from . import checks, engine  # noqa: E402
LEVEL_FALLBACK = {'easy': ['easy', 'medium', 'hard'], 'medium': ['medium', 'easy', 'hard'],
                  'hard': ['hard', 'medium', 'easy']}

_templates = None
_valid = None
_live_cache = {'at': 0.0, 'ids': frozenset()}
LIVE_TTL = 30          # seconds; certifications change from the Studio, maybe in another worker


class NoTemplate(LookupError):
    """No live template for this grade yet: the mode shows 'coming soon'."""


def is_app_skill(slug):
    return slug in SKILLS


def templates():
    global _templates
    if _templates is None:
        _templates = engine.load_dir()
    return _templates


def reload():
    """Tests and the authoring command call this after changing template files."""
    global _templates, _valid
    _templates, _valid = None, None
    _live_cache['at'] = 0.0


def valid_ids():
    """Templates with no static error (the cheap checks, run once per process)."""
    global _valid
    if _valid is None:
        _valid = frozenset(tid for tid, t in templates().items()
                           if not any(f['level'] == 'error' for f in checks.static_check(t)))
    return _valid


def for_grade(grade, level=None, ids=None):
    pool = ids if ids is not None else valid_ids()
    return sorted((t for tid, t in templates().items()
                   if tid in pool and grade in t.grades and (level is None or t.level == level)),
                  key=lambda t: t.id)


def threshold():
    return getattr(settings, 'APPLICATIONS_TEMPLATE_THRESHOLD', 3)


def ai_approval():
    return getattr(settings, 'APPLICATIONS_AI_APPROVAL', True)


def live_ids():
    now = time.time()
    if now - _live_cache['at'] < LIVE_TTL:
        return _live_cache['ids']
    ids = frozenset()
    try:
        ids = frozenset(tid for tid, st in template_status().items() if st['live'])
    except Exception:              # tables missing (fresh checkout): nothing is live
        ids = frozenset()
    _live_cache.update(at=now, ids=ids)
    return ids


def template_status():
    """{template id: {'human': n approved, 'ai': n clean blind solves, 'blocked': bool, 'live': bool}}."""
    from qastudio.models import AIReview, QuestionSample
    from qastudio.management.commands.apps_blind_pack import BLIND_MODEL_PREFIX
    rows = list(QuestionSample.objects.filter(skill__slug__in=list(SKILLS))
                .values_list('pk', 'payload', 'status', 'stale', 'fingerprint'))
    blind = {}                     # sample pk -> verdict of its latest blind review at the current fingerprint
    fps = {pk: fp for pk, _, _, _, fp in rows}
    for pk, fp, verdict in AIReview.objects.filter(sample_id__in=list(fps), model__startswith=BLIND_MODEL_PREFIX)             .order_by('created_at', 'id').values_list('sample_id', 'fingerprint', 'verdict'):
        if fp == fps[pk]:
            blind[pk] = verdict
    out = {}
    for pk, payload, status, stale, _ in rows:
        tid = (payload or {}).get('template')
        if not tid:
            continue
        st = out.setdefault(tid, {'human': 0, 'ai': 0, 'blocked': False, 'live': False})
        if status in (QuestionSample.REJECTED, QuestionSample.FLAGGED) or blind.get(pk) == AIReview.MAJOR:
            st['blocked'] = True
        elif status == QuestionSample.APPROVED and not stale:
            st['human'] += 1
        elif blind.get(pk) == AIReview.CLEAN:
            st['ai'] += 1
    for tid, st in out.items():
        passed = st['human'] + (st['ai'] if ai_approval() else 0)
        st['live'] = passed >= threshold() and not st['blocked'] and tid in valid_ids()
    return out


def invalidate():
    _live_cache['at'] = 0.0


def has_live(slug):
    return bool(for_grade(SKILLS[slug], ids=live_ids())) if slug in SKILLS else False


def build(template_id):
    """One problem from a named template (QA: ingest, refresh, student reports)."""
    t = templates().get(template_id)
    if t is None:
        raise KeyError(f'no application template {template_id}')
    return engine.build(t)


def pick_live(slug, level, rng=random):
    """The id of a live template for this grade, at the closest level that has one."""
    grade = SKILLS[slug]
    live = live_ids()
    for lv in LEVEL_FALLBACK.get(level, LEVEL_FALLBACK['medium']):
        pool = for_grade(grade, lv, ids=live)
        if pool:
            return rng.choice(pool).id
    raise NoTemplate(slug)


def serve(slug, level):
    """A problem for a student: a live template of the grade, at the closest level available."""
    return build(pick_live(slug, level))


def match_mistake(q, answer):
    """If a typed answer is one of the template's known mistakes, the diagnosis for it
    (same shape as quiz.diagnose: error_type, feedback_fr, feedback_en)."""
    from quiz.answers import parse_number
    if not q.get('misconceptions'):
        return None
    given = parse_number(answer)
    if given is None:
        return None
    for m in q['misconceptions']:
        if parse_number(m.get('value')) == given:
            return {'error_type': m.get('error_type', 'application'),
                    'feedback_fr': m.get('feedback_fr', ''), 'feedback_en': m.get('feedback_en', '')}
    return None


def draft(slug, level):
    """Any statically valid template of the grade (not necessarily approved). Not for students."""
    grade = SKILLS[slug]
    for lv in LEVEL_FALLBACK.get(level, LEVEL_FALLBACK['medium']):
        pool = for_grade(grade, lv)
        if pool:
            return engine.build(random.choice(pool))
    raise NoTemplate(slug)
