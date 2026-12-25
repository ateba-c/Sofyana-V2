"""
tower_views.py — La Tour des Nombres (quiz/tower.py): the page, a run (start → floors → end).

A floor is served without its solution; the child's construction is checked here (2 checks per floor), then
recorded once like a practice answer (source='game', its GameRun). Challenge mode: 3 hearts, the running total is
hidden (the child computes); explore mode: no hearts, the running total is shown. The level adapts: 5 floors in a
row built on the first check move up a level; in explore mode, 2 missed floors in the last 4 move down one.
"""
import secrets
import time

from django.contrib.auth.decorators import login_required
from django.db.models import F, Max
from django.http import Http404, JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import plans, tower
from .game_views import LEVEL_NAMES, LEVEL_STARS, MODES, OUTCOMES, new_run, record_game_answer
from .labels import resolve_lang
from .models import GameRun
from .views import MAX_QUESTION_SECONDS, _student_of

RUN_KEY = 'tower_run'
STORE_KEY = 'tower_q'
LEVELS = ('easy', 'medium', 'hard')
UP_AFTER = 5                                  # floors in a row built on the first check
DOWN_WINDOW, DOWN_MISSES = 4, 2               # explore mode


def _label_of(topic, lang):
    return next((fr if lang == 'fr' else en) for s, e, fr, en, g, k in tower.TOWER_SKILLS if s == topic)


def _topic_level(source):
    topic = source.get('topic') or ''
    if topic not in tower.TOWER_TOPICS:
        raise Http404
    level = source.get('level') if source.get('level') in LEVELS else 'easy'
    return topic, level


def _run(request, topic, level):
    st = request.session.get(RUN_KEY)
    if not st or st.get('topic') != topic:
        st = new_run(request, topic, level, 'challenge', game='tower', key=RUN_KEY, store_key=STORE_KEY)
    return st


@login_required
def page(request):
    lang = resolve_lang(request)
    topic, level = _topic_level(request.GET)
    student = _student_of(request.user)
    label = _label_of(topic, lang)
    best = GameRun.objects.filter(user=request.user, game='tower', topic=topic).aggregate(b=Max('stars'))['b'] or 0
    config = {
        'topic': topic, 'level': level, 'lang': lang, 'avatar': student.avatar_emoji(), 'kind': tower.TOWER_TOPICS[topic],
        'stars': student.total_stars, 'skill': label, 'best': best, 'levels': LEVEL_NAMES[lang], 'floors': tower.FLOORS,
        'start_url': reverse('quiz:game_tower_start'), 'floor_url': reverse('quiz:game_tower_floor'),
        'check_url': reverse('quiz:game_tower_check'), 'end_url': reverse('quiz:game_tower_end'),
        'csrf': get_token(request), 'hub_url': f'/games/?lang={lang}',
    }
    return render(request, 'quiz/game_tower.html', {
        'lang': lang, 'student': student, 'skill_label': label, 'level_name': LEVEL_NAMES[lang][level],
        'topic': topic, 'config': config})


@login_required
@require_POST
def start(request):
    topic, level = _topic_level(request.POST)
    mode = request.POST.get('mode') if request.POST.get('mode') in MODES else 'challenge'
    st = new_run(request, topic, level, mode, game='tower', key=RUN_KEY, store_key=STORE_KEY)
    return JsonResponse({'run': st['id'], 'level': level, 'mode': mode})


@login_required
def floor(request):
    """The next floor: target and blocks, never the solution."""
    lang = resolve_lang(request)
    topic, level = _topic_level(request.GET)
    st = _run(request, topic, level)
    if plans.questions_left(request.user) == 0:
        return JsonResponse({'limit_reached': True})
    c = tower.challenge(topic, st['level'])
    qid = secrets.token_urlsafe(6)
    c.update(topic=topic, level=st['level'], lang=lang, tries=0, served=time.time())
    store = request.session.get(STORE_KEY, {})
    store[qid] = c
    request.session[STORE_KEY] = dict(list(store.items())[-3:])
    values = [list(v) for v in c['values']] if c['kind'] == 'chain' else c['values']
    return JsonResponse({'id': qid, 'kind': c['kind'], 'target': c['target'], 'start': c.get('start'),
                         'labels': c['labels'], 'values': values, 'prompt': tower.prompt(c, lang),
                         'level': st['level'], 'limit_reached': False})


def _picks(raw):
    try:
        return [int(x) for x in (raw or '').split(',') if x.strip() != '']
    except ValueError:
        return None


@login_required
@require_POST
def check(request):
    """Check a construction. Right, or the second miss, settles the floor: recorded once, run updated."""
    store = request.session.get(STORE_KEY, {})
    qid = request.POST.get('id', '')
    c = store.get(qid)
    if c is None:
        return JsonResponse({'error': 'unknown floor'}, status=404)
    picks = _picks(request.POST.get('picks'))
    if picks is None:
        return JsonResponse({'error': 'picks'}, status=400)
    lang = c['lang']
    correct, value, reason = tower.check(c, picks)
    if reason in ('invalid', 'too_few'):
        return JsonResponse({'error': reason}, status=400)      # not a real try: the page prevents it
    c['tries'] += 1
    built = tower.expression(c, picks, lang)
    out = {'correct': correct, 'value': value, 'reason': reason, 'built': built}
    if not correct and c['tries'] < tower.MAX_CHECKS:
        store[qid] = c
        request.session[STORE_KEY] = store
        out.update(settled=False, tries_left=tower.MAX_CHECKS - c['tries'])
        return JsonResponse(out)

    store.pop(qid, None)
    request.session[STORE_KEY] = store
    topic, level = c['topic'], c['level']
    first = correct and c['tries'] == 1
    stars = (LEVEL_STARS[level] if first else max(1, LEVEL_STARS[level] - 1)) if correct else 0
    seconds = int(min(MAX_QUESTION_SECONDS, max(0, time.time() - c['served'])))
    solution = tower.expression(c, None, lang)
    review_q = {'q_type': 'text_input', 'correct_answers': [solution], 'blocks': c['labels'], 'tower': c['kind'],
                'prompt_fr': tower.prompt(c, 'fr') + ' : ' + ', '.join(c['labels']),
                'prompt_en': tower.prompt(c, 'en') + ': ' + ', '.join(c['labels'])}
    review = {'q': review_q, 'lang': lang, 'answer': built[:500], 'answer_index': None, 'answer_data': None,
              'widget_shape': None, 'feedback': ''}
    st = _run(request, topic, level)
    student = record_game_answer(request, st['id'], topic, level, correct, stars, seconds,
                                 '' if correct else reason, '', review)
    out.update(settled=True, solution=solution, stars=stars, total_stars=student.total_stars, first=first)
    out.update(_adapt(st, topic, level, first, correct))
    GameRun.objects.filter(pk=st['id']).update(
        answered=F('answered') + 1, correct=F('correct') + (1 if correct else 0), stars=F('stars') + stars,
        seconds=F('seconds') + seconds, best_streak=st['best_streak'], level_end=st['level'])
    request.session[RUN_KEY] = st
    return JsonResponse(out)


def _adapt(st, topic, level, first, correct):
    st['streak'] = st['streak'] + 1 if correct else 0
    st['best_streak'] = max(st['best_streak'], st['streak'])
    st['recent'] = (st['recent'] + [bool(correct)])[-DOWN_WINDOW:]
    if level != st['level']:
        return {}
    st['fast'] = st['fast'] + 1 if first else 0          # here: floors in a row built on the first check
    i = LEVELS.index(level)
    if st['fast'] >= UP_AFTER:
        st['fast'] = 0
        if i + 1 < len(LEVELS):
            st['level'], st['recent'] = LEVELS[i + 1], []
            return {'level': st['level'], 'level_change': 'up'}
        st['mastered'] = True
        return {'mastered': True}
    if st['mode'] == 'explore' and i > 0 and st['recent'].count(False) >= DOWN_MISSES:
        st['level'], st['recent'], st['fast'] = LEVELS[i - 1], [], 0
        return {'level': st['level'], 'level_change': 'down'}
    return {}


@login_required
@require_POST
def end(request):
    lang = resolve_lang(request)
    st = request.session.get(RUN_KEY)
    if not st:
        return JsonResponse({'error': 'no-run'}, status=409)
    outcome = request.POST.get('outcome') if request.POST.get('outcome') in OUTCOMES else 'quit'
    GameRun.objects.filter(pk=st['id'], user=request.user, ended_at__isnull=True).update(
        ended_at=timezone.now(), outcome=outcome)
    run = GameRun.objects.get(pk=st['id'])
    before = (GameRun.objects.filter(user=request.user, game='tower', topic=run.topic).exclude(pk=run.pk)
              .aggregate(b=Max('stars'))['b'] or 0)
    out = {'score': run.stars, 'best_before': before, 'new_best': run.stars > before and run.answered > 0,
           'floors': run.answered, 'correct': run.correct,
           'level': run.level_end, 'level_name': LEVEL_NAMES[lang][run.level_end]}
    nxt = tower.NEXT_SKILL.get(run.topic)
    if st.get('mastered') and nxt:
        out['next'] = {'label': _label_of(nxt, lang),
                       'url': f"{reverse('quiz:game_tower')}?topic={nxt}&level=easy&lang={lang}"}
    request.session.pop(RUN_KEY, None)
    return JsonResponse(out)
