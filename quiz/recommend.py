"""
Adaptive level and home-page recommendations (Nov 2026).

A child's level on a skill comes from their own answers, not from a button they pick:
a level is *mastered* when the last answers at that level are mostly right
(at least MASTER_MIN answers, MASTER_RATE right). A skill opens at the first level
not mastered yet, so a child who breezes through Easy starts at Medium next time.

recommendations() picks a few skills for the home page so a child can start without
waiting for a parent's assignment: level-ups first (too easy), then what comes next
after a mastered skill, a skill to keep going, one to review, and new skills of their grade.
Competition answers are left out.
"""
from collections import Counter, defaultdict

from django.utils import timezone

from .taxonomy import skill_map, topic_meta

RECENT = 10          # answers per (skill, level) that count
MASTER_MIN = 5
MASTER_RATE = .8
REVIEW_RATE = .6
DEFAULT_LEVEL = 'medium'
RESOLUTION_UNLOCK_AT = 5


def level_seq(topic):
    return skill_map().get(topic, {}).get('level_sequence') or ['easy', 'medium', 'hard']


def history(user, topics=None):
    """{topic: {'levels': {level: [bool, ...] newest first}, 'last': datetime, 'n': int, 'hard_ok': int}}"""
    from .models import ProblemInteraction
    qs = ProblemInteraction.objects.filter(user=user, entry__isnull=True)
    if topics is not None:
        qs = qs.filter(topic__in=topics)
    out = defaultdict(lambda: {'levels': defaultdict(list), 'last': None, 'n': 0, 'hard_ok': 0})
    for topic, level, ok, at in qs.order_by('-created_at').values_list('topic', 'level', 'is_correct', 'created_at')[:3000]:
        h = out[topic]
        h['n'] += 1
        h['last'] = h['last'] or at
        if len(h['levels'][level]) < RECENT:
            h['levels'][level].append(ok)
        if level == 'hard' and ok:
            h['hard_ok'] += 1
    return out


def _rate(answers):
    return sum(answers) / len(answers) if answers else None


def mastered(answers):
    return len(answers) >= MASTER_MIN and _rate(answers) >= MASTER_RATE


def start_level(topic, h=None):
    """The level a skill should open at for this child (h = history(user)[topic])."""
    seq = level_seq(topic)
    if not h or not h['n']:
        return DEFAULT_LEVEL if DEFAULT_LEVEL in seq else seq[0]
    top = -1
    for i, lv in enumerate(seq):
        if mastered(h['levels'].get(lv, [])):
            top = i
    if top == -1:
        # nothing mastered: stay where they last practised (or the default)
        tried = [lv for lv in seq if h['levels'].get(lv)]
        return tried[-1] if tried else (DEFAULT_LEVEL if DEFAULT_LEVEL in seq else seq[0])
    nxt = seq[min(top + 1, len(seq) - 1)]
    if nxt == 'resolution' and h['hard_ok'] < RESOLUTION_UNLOCK_AT:
        return 'hard'
    return nxt


def level_for(user, topic):
    return start_level(topic, history(user, [topic]).get(topic))


def infer_grade(student, hist):
    """The child's grade, or the grade of the skills they practise most."""
    if student and student.grade:
        return student.grade
    meta = topic_meta()
    grades = Counter()
    for topic, h in hist.items():
        g = meta.get(topic, {}).get('grade')
        if g:
            grades[g] += h['n']
    return grades.most_common(1)[0][0] if grades else None


def recommendations(user, student, catalog, n=4):
    """[{'slug', 'level', 'reason', 'info'}] — catalog = {slug: card info} of skills the child can open."""
    from qastudio.certification import is_skill_live
    from . import applications

    def open_(slug):
        if slug not in catalog:
            return False
        return applications.has_live(slug) if applications.is_template_skill(slug) else is_skill_live(slug)

    hist = history(user)
    now = timezone.now()
    recent = sorted((t for t, h in hist.items() if h['last'] and (now - h['last']).days <= 30),
                    key=lambda t: hist[t]['last'], reverse=True)
    picked, seen = [], set()

    def add(slug, level, reason):
        if slug in seen or len(picked) >= n or not open_(slug):
            return False
        seen.add(slug)
        picked.append({'slug': slug, 'level': level, 'reason': reason, 'info': catalog[slug]})
        return True

    def usual_level(h):
        """The level the child played most in their recent answers on the skill."""
        return max(h['levels'], key=lambda lv: len(h['levels'][lv])) if h['levels'] else None

    # 1. too easy: the level they usually play is mastered, move them up (at most 2)
    ups = 0
    for t in recent:
        h = hist[t]
        lv, usual = start_level(t, h), usual_level(h)
        seq = level_seq(t)
        if usual in seq and lv in seq and seq.index(lv) > seq.index(usual) and ups < 2:
            ups += add(t, lv, 'level_up')
    # 2. next skill after one mastered at its top level
    for t in recent:
        seq = level_seq(t)
        top = 'hard' if 'hard' in seq else seq[-1]
        if mastered(hist[t]['levels'].get(top, [])):
            info = skill_map().get(t, {})
            for nxt in (info.get('next'), info.get('mastery_next')):
                if nxt and nxt not in hist and add(nxt, start_level(nxt), 'next'):
                    break
            else:
                continue
            break
    # 3. keep going: a recent skill that is not mastered yet but going fine
    for t in recent:
        h = hist[t]
        lv = start_level(t, h)
        r = _rate(h['levels'].get(lv, []))
        if r is not None and r >= REVIEW_RATE and add(t, lv, 'continue'):
            break
    # 4. review: a skill they struggle with, one level down
    for t in recent:
        h = hist[t]
        usual = usual_level(h)
        answers = h['levels'].get(usual, [])
        if len(answers) >= MASTER_MIN and _rate(answers) < REVIEW_RATE:
            seq = level_seq(t)
            down = seq[max(0, seq.index(usual) - 1)] if usual in seq else seq[0]
            if add(t, down, 'review'):
                break
    # 5. new skills of their grade, in curriculum order
    grade = infer_grade(student, hist)
    strong = _rate([ok for h in hist.values() for lv in h['levels'].values() for ok in lv])
    new_level = 'medium' if strong is not None and strong >= MASTER_RATE else 'easy'
    for slug, info in catalog.items():
        if len(picked) >= n:
            break
        if (grade is None or info.get('grade') == grade) and slug not in hist:
            seq = level_seq(slug)
            add(slug, new_level if new_level in seq else seq[0], 'new')
    return picked
