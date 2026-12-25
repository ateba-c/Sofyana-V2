"""
game_views.py — the arcade: a games hub and the first game, Island Hop (Saute-Îles).

The page (quiz/game_leap.html + static/quiz/js/leap.js) draws the game on a canvas; questions come from
quiz/games.py in small batches and every answer is posted back, checked here and recorded as a practice answer
(ProblemInteraction, stars, skill ratings, parent assignments), so games count in Progress and the day review.
The correct answer is only sent after the child has picked, so it cannot be read from the page.

Every run is a GameRun (start → answers → end), so a run's score, level and time show in the scorecards
(quiz/scorecards.py). Two modes: ``challenge`` (3 hearts, the island sinks) and ``explore`` (no hearts, no clock).
The level adapts during a run: 8 right in a row, each fast, moves up a level; in explore mode, 3 misses in the
last 5 move down one.
"""
import secrets

from django.contrib.auth.decorators import login_required
from django.db.models import F, Max
from django.http import Http404, JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import activity, facts, games, plans
from .labels import resolve_lang
from .models import GameRun, ParentAssignment, ProblemInteraction, Student
from .views import MAX_QUESTION_SECONDS, _review_snapshot, _student_of

LEVEL_STARS = {'easy': 1, 'medium': 2, 'hard': 3}
SESSION_KEY = 'game_q'
RUN_KEY = 'game_run'
KEEP = 40                                   # questions kept in the session (a batch or two ahead)
MODES = ('challenge', 'explore')
UP_AFTER = 8                                # right answers in a row, each fast, before the level goes up
FAST_SHARE = 0.45                           # "fast" = within this share of the sinking time
DOWN_WINDOW, DOWN_MISSES = 5, 3             # explore mode: 3 misses in the last 5 → one level down
OUTCOMES = ('crossed', 'hearts', 'limit', 'quit')

GAMES = [
    # slug, emoji, fr, en, blurb fr, blurb en, live
    ('leap', '🏝️', 'Saute-Îles', 'Island Hop',
     'Saute sur l’île qui porte la bonne réponse. Trois cœurs, vingt sauts : jusqu’où iras-tu ?',
     'Jump onto the island with the right answer. Three hearts, twenty jumps: how far can you go?', True),
    ('tower', '🏰', 'La Tour des Nombres', 'Number Tower',
     'Construis le nombre demandé avec tes blocs : chaque bonne construction ajoute un étage à ta tour.',
     'Build the number with your blocks: every right build adds a floor to your tower.', True),
    ('garden', '🌱', 'Le Jardin des Fractions', 'Fraction Garden',
     'Coupe, partage et fais pousser ton jardin avec des fractions.', 'Cut, share and grow a garden with fractions.', False),
    ('market', '🛒', 'Le Marché', 'Market Day',
     'Tiens ton stand : rends la monnaie, gagne des pièces.', 'Run a market stall: give change, earn coins.', False),
]


def _records(user, game):
    """topic → {'best': record score, 'resume': the level the last run ended on}."""
    records = {}
    if user is None:
        return records
    for r in GameRun.objects.filter(user=user, game=game).values('topic').annotate(best=Max('stars')):
        records[r['topic']] = {'best': r['best']}
    for t, rec in records.items():
        last = GameRun.objects.filter(user=user, game=game, topic=t).order_by('-started_at').first()
        rec['resume'] = last.level_end if last else 'easy'
    return records


def skill_cards(skills, game, url, lang, user=None, grade=None):
    """The skills a game can be played on (tuples: slug, emoji, fr, en, grade, ...) for this child's grade,
    with their record and where to resume."""
    records = _records(user, game)
    cards = []
    for sk in skills:
        s, e, fr, en, g = sk[:5]
        if grade and g > grade:
            continue
        rec = records.get(s) or {}
        cards.append({'slug': s, 'emoji': e, 'label': fr if lang == 'fr' else en, 'grade': g,
                      'for_you': bool(grade) and grade - 2 <= g <= grade, 'url': url,
                      'best': rec.get('best'), 'resume': rec.get('resume')})
    cards.sort(key=lambda c: (not c['for_you'], c['grade']))
    return cards


def _skill_cards(lang, user=None, grade=None):
    return skill_cards(games.GAME_SKILLS, 'leap', reverse('quiz:game_leap'), lang, user, grade)


def _label_of(topic, lang):
    return next((fr if lang == 'fr' else en) for s, e, fr, en, g in games.GAME_SKILLS if s == topic)


def _topic_level(request, source):
    topic = source.get('topic') or ''
    if topic not in games.GAME_SKILL_SLUGS:
        raise Http404
    level = source.get('level') or 'easy'
    if level not in games.LEVELS:
        level = 'easy'
    return topic, level


@login_required
def hub(request):
    lang = resolve_lang(request)
    student = _student_of(request.user)
    from . import tower
    skills = {'leap': _skill_cards(lang, request.user, student.grade),
              'tower': skill_cards(tower.TOWER_SKILLS, 'tower', reverse('quiz:game_tower'), lang, request.user,
                                   student.grade)}
    cards = [{'slug': s, 'emoji': e, 'name': fr if lang == 'fr' else en, 'blurb': bfr if lang == 'fr' else ben,
              'live': live, 'skills': skills.get(s, [])} for s, e, fr, en, bfr, ben, live in GAMES]
    return render(request, 'quiz/games.html', {
        'lang': lang, 'games': cards, 'student': student, 'level_names': LEVEL_NAMES[lang]})


LEVEL_NAMES = {'fr': {'easy': 'Facile', 'medium': 'Moyen', 'hard': 'Difficile'},
               'en': {'easy': 'Easy', 'medium': 'Medium', 'hard': 'Hard'}}


@login_required
def leap(request):
    lang = resolve_lang(request)
    topic, level = _topic_level(request, request.GET)
    student = _student_of(request.user)
    label = _label_of(topic, lang)
    best = GameRun.objects.filter(user=request.user, game='leap', topic=topic).aggregate(b=Max('stars'))['b'] or 0
    config = {
        'topic': topic, 'level': level, 'lang': lang, 'avatar': student.avatar_emoji(),
        'stars': student.total_stars, 'skill': label, 'best': best, 'levels': LEVEL_NAMES[lang],
        'sink': {lv: games.sink_seconds(topic, lv) for lv in games.LEVELS},
        'start_url': reverse('quiz:game_leap_start'), 'end_url': reverse('quiz:game_leap_end'),
        'batch_url': reverse('quiz:game_leap_batch'), 'answer_url': reverse('quiz:game_leap_answer'),
        'summary_url': reverse('quiz:game_leap_summary'), 'csrf': get_token(request),
        'practice_url': f'/practice/{topic}/?lang={lang}', 'hub_url': f'/games/?lang={lang}',
    }
    return render(request, 'quiz/game_leap.html', {
        'lang': lang, 'student': student, 'skill_label': label, 'level': level, 'topic': topic,
        'level_name': LEVEL_NAMES[lang][level], 'config': config})


def new_run(request, topic, level, mode, game='leap', key=RUN_KEY, store_key=SESSION_KEY):
    run = GameRun.objects.create(user=request.user, game=game, topic=topic, mode=mode,
                                 level_start=level, level_end=level)
    request.session[key] = {'id': run.pk, 'topic': topic, 'level': level, 'mode': mode,
                            'fast': 0, 'streak': 0, 'best_streak': 0, 'recent': [], 'mastered': False}
    request.session[store_key] = {}
    return request.session[key]


def _new_run(request, topic, level, mode):
    return new_run(request, topic, level, mode)


def record_game_answer(request, run_id, topic, level, correct, stars, seconds, error_type, item, review):
    """One game answer, recorded like a practice answer: interaction (tagged with its run), parent homework,
    stars, skill rating. Returns the student."""
    spent = activity.seconds_since_last(request.user) or seconds
    ProblemInteraction.objects.create(
        user=request.user, topic=topic, level=level, is_correct=correct, points_earned=stars,
        error_type=error_type[:60], time_taken_seconds=seconds, item=item[:20], source='game', game_run_id=run_id,
        review=review)
    for pa in ParentAssignment.objects.filter(student=request.user, topic_slug=topic, completed_at__isnull=True):
        pa.record_answer(correct, spent)
    student = _student_of(request.user)
    if stars:
        Student.objects.filter(pk=student.pk).update(total_stars=F('total_stars') + stars)
        student.refresh_from_db(fields=['total_stars'])
    sr = student.skill_ratings
    entry = sr.get(topic, {'correct': 0, 'total': 0})
    entry['total'] += 1
    entry['correct'] += 1 if correct else 0
    sr[topic] = entry
    student.save(update_fields=['skill_ratings'])
    return student


def _run_state(request, topic, level):
    """The current run for this skill; a run is opened if the page did not (an older page still open)."""
    st = request.session.get(RUN_KEY)
    if not st or st.get('topic') != topic:
        st = _new_run(request, topic, level, 'challenge')
    return st


@login_required
@require_POST
def leap_start(request):
    """Play! — opens a GameRun."""
    topic, level = _topic_level(request, request.POST)
    mode = request.POST.get('mode') if request.POST.get('mode') in MODES else 'challenge'
    st = _new_run(request, topic, level, mode)
    return JsonResponse({'run': st['id'], 'level': level, 'mode': mode, 'sink': games.sink_seconds(topic, level)})


@login_required
def leap_batch(request):
    """A few questions ahead: text and three choices, never the answer."""
    lang = resolve_lang(request)
    topic, level = _topic_level(request, request.GET)
    level = _run_state(request, topic, level)['level']        # the run's level: the game adapts it
    left = plans.questions_left(request.user)
    if left == 0:
        return JsonResponse({'questions': [], 'limit_reached': True})
    store = request.session.get(SESSION_KEY, {})
    weak = facts.weak_facts(request.user, topic)
    out = []
    for _ in range(games.BATCH if left is None else min(games.BATCH, left)):
        raw, shown = games.question(topic, level, weak, lang)
        qid = secrets.token_urlsafe(6)
        raw.update(topic=topic, level=level, lang=lang, answer_text=shown['answer_text'])
        store[qid] = raw
        out.append({'id': qid, 'text': shown['text'], 'choices': shown['choices']})
    request.session[SESSION_KEY] = dict(list(store.items())[-KEEP:])
    return JsonResponse({'questions': out, 'limit_reached': False, 'level': level})


@login_required
@require_POST
def leap_answer(request):
    """Check one pick, record it like a practice answer (tagged with its run), and tell the game the right answer."""
    store = request.session.get(SESSION_KEY, {})
    q = store.pop(request.POST.get('id', ''), None)
    if q is None:
        return JsonResponse({'error': 'unknown question'}, status=404)
    request.session[SESSION_KEY] = store
    topic, level, lang = q.pop('topic'), q.pop('level'), q.pop('lang')
    answer_text = q.pop('answer_text', '')
    picked = request.POST.get('choice', '')               # '' when the island sank before a pick
    answer_index = next((i for i, c in enumerate(q['choices']) if c['label'] == picked), None)
    correct = answer_index is not None and q['choices'][answer_index]['correct']
    right = next(c['label'] for c in q['choices'] if c['correct'])
    try:
        seconds = int(min(MAX_QUESTION_SECONDS, max(0, int(request.POST.get('ms', 0)) / 1000)))
        ms = max(0, int(request.POST.get('ms', 0)))
    except ValueError:
        seconds, ms = 0, 0
    stars = LEVEL_STARS[level] if correct else 0
    st = _run_state(request, topic, level)
    if correct:
        error_type = ''
    elif not picked:
        error_type = 'timeout'
    else:
        error_type = (q['choices'][answer_index].get('error_type') or '')[:60]
    student = record_game_answer(request, st['id'], topic, level, correct, stars, seconds, error_type,
                                 q.get('fact') or '', _review_snapshot(q, lang, picked, answer_index, None, None, ''))
    out = {'correct': correct, 'answer': right, 'fact': answer_text or right,
           'stars': stars, 'total_stars': student.total_stars}
    out.update(_adapt(st, topic, level, correct, ms))
    GameRun.objects.filter(pk=st['id']).update(
        answered=F('answered') + 1, correct=F('correct') + (1 if correct else 0), stars=F('stars') + stars,
        seconds=F('seconds') + seconds, best_streak=st['best_streak'], level_end=st['level'])
    request.session[RUN_KEY] = st
    return JsonResponse(out)


def _adapt(st, topic, level, correct, ms):
    """Move the run's level: up after UP_AFTER fast right answers in a row; down (explore) after misses."""
    st['streak'] = st['streak'] + 1 if correct else 0
    st['best_streak'] = max(st['best_streak'], st['streak'])
    st['recent'] = (st['recent'] + [bool(correct)])[-DOWN_WINDOW:]
    if level != st['level']:                       # an answer to a question drawn before the last change
        return {}
    fast = ms <= FAST_SHARE * games.sink_seconds(topic, level) * 1000
    if not correct:
        st['fast'] = 0
    elif fast:
        st['fast'] += 1
    i = games.LEVELS.index(st['level'])
    if st['fast'] >= UP_AFTER:
        st['fast'] = 0
        if i + 1 < len(games.LEVELS):
            st['level'], st['recent'] = games.LEVELS[i + 1], []
            return {'level': st['level'], 'level_change': 'up', 'sink': games.sink_seconds(topic, st['level'])}
        st['mastered'] = True
        return {'mastered': True}
    if st['mode'] == 'explore' and i > 0 and st['recent'].count(False) >= DOWN_MISSES:
        st['level'], st['recent'], st['fast'] = games.LEVELS[i - 1], [], 0
        return {'level': st['level'], 'level_change': 'down', 'sink': games.sink_seconds(topic, st['level'])}
    return {}


@login_required
@require_POST
def leap_end(request):
    """End of a run: close the GameRun; the record to beat and what to play next."""
    lang = resolve_lang(request)
    st = request.session.get(RUN_KEY)
    if not st:
        return JsonResponse({'error': 'no-run'}, status=409)
    outcome = request.POST.get('outcome') if request.POST.get('outcome') in OUTCOMES else 'quit'
    GameRun.objects.filter(pk=st['id'], user=request.user, ended_at__isnull=True).update(
        ended_at=timezone.now(), outcome=outcome)
    run = GameRun.objects.get(pk=st['id'])
    before = (GameRun.objects.filter(user=request.user, game='leap', topic=run.topic).exclude(pk=run.pk)
              .aggregate(b=Max('stars'))['b'] or 0)
    out = {'score': run.stars, 'best_before': before, 'new_best': run.stars > before and run.answered > 0,
           'level': run.level_end, 'level_name': LEVEL_NAMES[lang][run.level_end],
           'review': [facts.label(k) for k in facts.weak_facts(request.user, run.topic)[:6]]}
    nxt = games.NEXT_SKILL.get(run.topic)
    if st.get('mastered') and nxt:
        out['next'] = {'label': _label_of(nxt, lang), 'url': f"{reverse('quiz:game_leap')}?topic={nxt}&level=easy&lang={lang}"}
    request.session.pop(RUN_KEY, None)
    return JsonResponse(out)


@login_required
def leap_summary(request):
    """End of a run: the facts still to review on this skill."""
    topic, _ = _topic_level(request, request.GET)
    return JsonResponse({'review': [facts.label(k) for k in facts.weak_facts(request.user, topic)[:6]]})
