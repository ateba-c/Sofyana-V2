"""
Maths competitions.

The admin creates a Competition with a date (Django admin); the rest has defaults:
open 09:00–20:00 Toronto time (days=2: until Sunday 20:00), one 60-minute sitting per child,
40 questions. Open to every account, anywhere. No cash prizes: a leaderboard per grade, and the
top 5 of each grade get a free month (quiz/plans.py), given from the admin after checking.

Fairness
- Every child of a grade answers the same *paper*: slot by slot, the same skill at the same level
  (the blueprint, built once per grade on its first entry and stored on the competition).
- Each child gets different numbers: the question of a slot is drawn with a seed made of
  (competition, child, slot), so copying a friend's answers is useless, and the exact question
  can be drawn again.
- Problem-solving slots use a live word-problem story (Applications) of the grade, the same story
  for everyone, or a skill's 'resolution' level when the grade has no live stories.
- Mix: about 30 % easy, 30 % medium, 25 % hard, 15 % problem solving, getting harder along the paper.
- Score: easy 1, medium 2, hard 3, problem solving 4 points. Ties: less time used wins.

During the sitting there is no feedback, no hint and no going back; a question can be skipped.
The child's answers and the right answers open once the competition is closed (answers must not
circulate while others are still competing). Only usernames (pseudos) are ever shown.
"""
import hashlib
import random

from django.db import transaction
from django.utils import timezone

from . import applications
from .generators import GENERATORS, generator_for
from .taxonomy import skill_map, topic_groups

POINTS = {'easy': 1, 'medium': 2, 'hard': 3, 'resolution': 4, 'problem': 4}
MIX = (('easy', .30), ('medium', .30), ('hard', .25), ('problem', .15))
LEVEL_RANK = {'easy': 0, 'medium': 1, 'hard': 2, 'problem': 3}
LEADERBOARD_SIZE = 10


class Closed(Exception):
    pass


def _rng(*parts):
    return random.Random(int(hashlib.sha256(':'.join(map(str, parts)).encode()).hexdigest()[:12], 16))


def grade_skills(grade):
    """Practice skills of a grade (maths only, no word-problem mixes): [(slug, level_sequence)]."""
    out = []
    for g in topic_groups():
        if g.get('grade') != grade or g.get('subject', 'math') != 'math':
            continue
        for t in g['topics']:
            slug = t['slug']
            if slug in GENERATORS and not applications.is_template_skill(slug):
                out.append((slug, skill_map().get(slug, {}).get('level_sequence') or ['easy', 'medium', 'hard']))
    return out


def build_blueprint(comp, grade):
    """[{'topic', 'level', 'points', 'template'?}] for every child of this grade."""
    rng = _rng('blueprint', comp.pk, comp.seed, grade)
    n = comp.questions
    counts = {lv: round(n * share) for lv, share in MIX}
    counts['easy'] += n - sum(counts.values())
    skills = grade_skills(grade)
    rng.shuffle(skills)
    used, slots = {}, []

    def pick(level):
        # the least used skill offering this level, so the paper covers as many skills as possible
        pool = [s for s, seq in skills if level in seq]
        if not pool:
            pool = [s for s, _ in skills]
        return min(pool, key=lambda s: (used.get(s, 0), rng.random()))

    stories = []
    app_slug = f'applications-g{grade}'
    if app_slug in applications.SKILLS:
        live = applications.live_ids()
        stories = [t.id for t in applications.for_grade(grade, ids=live)]
        rng.shuffle(stories)
    for level in ('easy', 'medium', 'hard', 'problem'):
        for i in range(counts[level]):
            if level == 'problem' and stories:
                slots.append({'topic': app_slug, 'level': 'hard', 'template': stories[i % len(stories)],
                              'points': POINTS['problem'], 'kind': 'problem'})
                continue
            lv = 'resolution' if level == 'problem' else level
            s = pick(lv)
            used[s] = used.get(s, 0) + 1
            seq = dict(skills)[s]
            if lv not in seq:
                lv = seq[-1]
            slots.append({'topic': s, 'level': lv, 'points': POINTS[lv], 'kind': level})
    # harder along the paper, but mixed: each slot moves up to ~1.5 levels
    slots.sort(key=lambda sl: LEVEL_RANK[sl['kind']] + rng.uniform(0, 1.6))
    return slots


def blueprint(comp, grade):
    key = str(grade)
    if key not in (comp.blueprint or {}):
        with transaction.atomic():
            from .models import Competition
            fresh = Competition.objects.select_for_update().get(pk=comp.pk)
            if key not in fresh.blueprint:
                if not fresh.seed:
                    fresh.seed = random.SystemRandom().randrange(1, 2 ** 31)
                    comp.seed = fresh.seed
                fresh.blueprint[key] = build_blueprint(fresh, grade)
                fresh.save(update_fields=['blueprint', 'seed'])
            comp.blueprint = fresh.blueprint
    return comp.blueprint[key]


def question_seed(entry, slot):
    return _rng('question', entry.competition_id, entry.user_id, slot).randrange(1, 2 ** 31)


def draw(entry, slot, lang):
    """The question of this slot for this child, ready for the practice question partial."""
    from .answers import infer_answer_type, input_spec
    from .taxonomy import answer_type_for
    from .labels import localize_problem
    sl = blueprint(entry.competition, entry.grade)[slot]
    topic, level = sl['topic'], sl['level']
    seed = question_seed(entry, slot)
    gen = generator_for(topic, level) or GENERATORS[topic]
    state = random.getstate()
    try:
        random.seed(seed)
        if applications.is_app_skill(topic):
            template = sl.get('template')
            if template not in applications.live_ids():
                try:
                    template = applications.pick_live(topic, level, rng=random.Random(seed))
                except applications.NoTemplate:
                    template = None
            if template:
                q = gen(level, template=template)
            else:                                   # no live story left: a hard question of the grade instead
                topic, level = _fallback(entry.grade, seed)
                q = (generator_for(topic, level) or GENERATORS[topic])(level)
        else:
            q = gen(level)
        q = localize_problem(q, lang)
        if q.get('q_type') == 'text_input':
            q['answer_type'] = q.get('answer_type') or answer_type_for(topic) or infer_answer_type(q.get('correct_answers', []))
            q['input'] = input_spec(q['answer_type'], lang)
        if not q.get('show_illustration'):
            q['show_illustration'] = topic in ('geometry-area', 'geometry-perimeter') or random.random() < 0.30
    finally:
        random.setstate(state)
    for k in ('hint_en', 'hint_fr'):                 # no hints in a competition
        q.pop(k, None)
    q.update({'seed': seed, 'slot': slot, 'topic': topic, 'level': level, 'points': sl['points'],
              'served_at': timezone.now().timestamp()})
    return q


def _fallback(grade, seed):
    skills = [s for s, seq in grade_skills(grade) if 'hard' in seq] or [s for s, _ in grade_skills(grade)]
    return random.Random(seed).choice(skills), 'hard'


def start(comp, user, grade):
    """The child's entry, created on first start. Raises Closed outside opening hours."""
    from .models import CompetitionEntry, CompetitionSignup
    from datetime import timedelta
    now = timezone.now()
    entry = CompetitionEntry.objects.filter(competition=comp, user=user).first()
    if entry:
        return entry
    if comp.status(now) != 'open' or grade not in comp.grade_list():
        raise Closed
    blueprint(comp, grade)
    entry, _ = CompetitionEntry.objects.get_or_create(
        competition=comp, user=user,
        defaults={'grade': grade, 'deadline': min(now + timedelta(minutes=comp.duration_minutes), comp.closes_at)})
    CompetitionSignup.objects.get_or_create(competition=comp, user=user)
    return entry


def is_over(entry, now=None):
    now = now or timezone.now()
    return bool(entry.finished_at) or now >= entry.deadline or entry.next_slot >= len(blueprint(entry.competition, entry.grade))


def finish(entry, now=None):
    if not entry.finished_at:
        entry.finished_at = min(now or timezone.now(), entry.deadline)
        entry.save(update_fields=['finished_at'])


def record(entry, q, answer, correct, review):
    """Saves the answer of the current slot (once) and moves to the next one."""
    from .models import CompetitionEntry, ProblemInteraction, Student
    from django.db.models import F
    now = timezone.now()
    with transaction.atomic():
        e = CompetitionEntry.objects.select_for_update().get(pk=entry.pk)
        if e.next_slot != q['slot'] or is_over(e, now):
            return e
        pts = q['points'] if correct else 0
        own = int(max(0, min(300, now.timestamp() - q.get('served_at', now.timestamp()))))
        ProblemInteraction.objects.create(
            user=e.user, topic=q['topic'], level=q['level'], is_correct=correct, points_earned=pts,
            time_taken_seconds=own, item=(q.get('template') or '')[:20], review=review, entry=e, slot=q['slot'], source='competition')
        e.next_slot += 1
        e.score += pts
        e.correct += correct
        e.last_answer_at = now
        e.save(update_fields=['next_slot', 'score', 'correct', 'last_answer_at'])
        if pts:
            Student.objects.filter(user=e.user).update(total_stars=F('total_stars') + pts)
        if is_over(e, now):
            finish(e, now)
    return e


def leaderboard(comp, grade, limit=LEADERBOARD_SIZE):
    """Ranked entries of a grade: [{'rank', 'username', 'avatar', 'score', 'correct', 'seconds', 'user_id'}]."""
    from .models import CompetitionEntry
    rows = list(CompetitionEntry.objects.filter(competition=comp, grade=grade, disqualified=False, next_slot__gt=0)
                .select_related('user__student'))
    rows.sort(key=lambda e: (-e.score, e.seconds_used, e.started_at))
    out = []
    for i, e in enumerate(rows):
        student = getattr(e.user, 'student', None)
        out.append({'rank': i + 1, 'username': e.user.username, 'avatar': student.avatar_emoji() if student else '🧒',
                    'score': e.score, 'correct': e.correct, 'answered': e.next_slot,
                    'minutes': round(e.seconds_used / 60), 'user_id': e.user_id,
                    'winner': i < comp.winners and e.score > 0})
    return out[:limit] if limit else out


def max_score(comp, grade):
    bp = (comp.blueprint or {}).get(str(grade))
    return sum(s['points'] for s in bp) if bp else None


def signup(comp, user):
    """Signs a child up ahead of the competition. False when it is already closed."""
    from .models import CompetitionSignup
    if comp.status() == 'closed':
        return False
    CompetitionSignup.objects.get_or_create(competition=comp, user=user)
    return True


def signup_count(comp):
    """Children signed up or already competing."""
    from .models import CompetitionEntry, CompetitionSignup
    users = set(CompetitionSignup.objects.filter(competition=comp).values_list('user_id', flat=True))
    users |= set(CompetitionEntry.objects.filter(competition=comp).values_list('user_id', flat=True))
    return len(users)


def winners(comp, grade):
    """The rows of the leaderboard that win the free month: top `comp.winners`, at least 1 point."""
    return [r for r in leaderboard(comp, grade, limit=comp.winners) if r['score'] > 0]


def give_rewards(comp):
    """Free month for the winners of every grade, once the competition is closed. Safe to run
    again after a disqualification: entries already rewarded are skipped. Returns the usernames."""
    from .models import CompetitionEntry, Student
    from .plans import give_free_month
    if comp.status() != 'closed':
        return []
    done = []
    for g in comp.grade_list():
        for r in winners(comp, g):
            with transaction.atomic():
                e = CompetitionEntry.objects.select_for_update().get(competition=comp, user_id=r['user_id'])
                if e.rewarded:
                    continue
                student = Student.objects.filter(user_id=r['user_id']).first()
                if student:
                    give_free_month(student)
                e.rewarded = True
                e.save(update_fields=['rewarded'])
                done.append(r['username'])
    comp.rewards_given_at = timezone.now()
    comp.save(update_fields=['rewards_given_at'])
    return done


def current():
    """The competition to announce: the one open now, else the next one, else None."""
    from datetime import timedelta
    from .models import Competition
    today = timezone.localdate()
    for c in Competition.objects.filter(published=True, date__gte=today - timedelta(days=7)).order_by('date'):
        if c.status() != 'closed':
            return c
    return None
