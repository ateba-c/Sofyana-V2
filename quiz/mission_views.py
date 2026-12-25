"""
Missions — the Problem Solver (docs/problem-solver/UPGRADE.md).

A mission is one real-life problem with a goal reached through 3–5 checkpoints. The browser only ever gets
what the child reads (``missions.public``); every answer is checked here against the mission kept in the
session, two tries per checkpoint, then the right value is shown and the mission goes on.

    hub      /missions/            the concepts of a grade that have a live mission + a mixed mission
    page     /mission/<topic>/     a mission for a concept (or ``missions-g4`` = any concept of grade 4)
    answer   POST /mission/answer/ one checkpoint
    guide    POST /mission/guide/  guided mode: "what are we looking for?", "which numbers do you need?",
                                   and the step-by-step sub-questions of a checkpoint ("sub")
A key-skill track serves only the missions of that track: its own skill ``rule3-g6`` (assignable by a parent),
or ``?track=rule3`` on a grade's mixed missions.

Two ways to solve (``mode``): ``steps`` (the checkpoints one by one) or ``expert`` (the child reads the situation and
gives only the final answer; two misses and the mission continues step by step, without the perfect bonus).
    mode     POST /mission/mode/   choose expert / steps before the first answer (or leave expert for steps)
"""
import json
import random
import time

from django.contrib.auth.decorators import login_required
from django.db.models import F
from django.http import Http404, JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_POST

from . import activity, applications, plans, recommend
from .applications import missions
from .labels import resolve_lang
from .models import ParentAssignment, ProblemInteraction, Student
from .taxonomy import topic_meta
from .views import _student_of

SESSION_KEY = 'mission'
MAX_SECONDS = 1800
STARS_PER_STEP = 1
PERFECT_BONUS = 2           # every checkpoint right the first time, without the guide
EXPERT_BONUS = 2            # the whole mission solved alone: only the final answer
EXPERT_SUGGEST_AFTER = 3    # missions solved on this topic before expert mode is the suggested choice


def _label(slug, lang):
    m = topic_meta().get(slug, {})
    return m.get('name_fr' if lang == 'fr' else 'name_en') or slug


def _grade_for(request, student):
    try:
        g = int(request.GET.get('grade') or 0)
    except ValueError:
        g = 0
    if g in applications.MISSION_GRADES:
        return g
    if student.grade in applications.MISSION_GRADES:
        return student.grade
    return 4


@login_required
def hub(request):
    lang = resolve_lang(request)
    student = _student_of(request.user)
    grade = _grade_for(request, student)
    concepts = applications.mission_concepts(grade)
    tracks = []
    for key, tr in missions.TRACKS.items():
        n = len(applications.live_missions(grade=grade, track=key))
        if n:
            tracks.append({'key': key, 'slug': f'{key}-g{grade}', 'count': n, 'label': tr[lang],
                           'sub': tr[f'sub_{lang}']})
    cards = sorted(({'slug': s, 'label': _label(s, lang), 'count': n, 'grade': topic_meta().get(s, {}).get('grade')}
                    for s, n in concepts.items()), key=lambda c: c['label'].lower())
    grades = [g for g in applications.MISSION_GRADES if applications.live_missions(grade=g)]
    done = (ProblemInteraction.objects.filter(user=request.user, level='mission')
            .values_list('is_correct', flat=True))
    return render(request, 'quiz/missions.html', {
        'lang': lang, 'grade': grade, 'grades': grades, 'cards': cards,
        'any_live': bool(applications.live_missions(grade=grade)),
        'mixed_slug': f'missions-g{grade}', 'done': len(done), 'solved': sum(done), 'tracks': tracks})


def _new_state(topic, q, lang, level, track=''):
    return {'topic': topic, 'q': q, 'lang': lang, 'level': level, 'i': 0, 'started': time.time(),
            'tries': [0] * len(q['checkpoints']), 'results': [None] * len(q['checkpoints']),
            'answers': [[] for _ in q['checkpoints']], 'guided': False, 'done': False, 'track': track,
            'sub': {}, 'mode': None, 'expert_tries': 0, 'expert_failed': False, 'expert_ok': False}


def _progress(state, lang):
    """Checkpoints already settled, for a page reload: result + the value the child now has."""
    q = state['q']
    return [{'n': i, 'result': r, 'value': missions.revealed(q['checkpoints'][i], lang),
             'explain': q['checkpoints'][i][f'explain_{lang}']}
            for i, r in enumerate(state['results']) if r]


@login_required
def page(request, topic):
    lang = resolve_lang(request)
    student = _student_of(request.user)
    meta = topic_meta()
    if not (applications.is_mission_skill(topic) or topic in meta):
        raise Http404
    track = applications.track_of(topic) or request.GET.get('track') or ''
    if track not in missions.TRACKS:
        track = ''
    state = request.session.get(SESSION_KEY)
    resume = (state and state.get('topic') == topic and state.get('track', '') == track
              and not state.get('done') and not request.GET.get('new')
              and state.get('q', {}).get('template') in applications.live_ids())
    if not resume:
        if plans.questions_left(request.user) == 0:
            return render(request, 'quiz/missions.html', {'lang': lang, 'limit_reached': True, 'grade': student.grade or 4,
                                                          'grades': [], 'cards': [], 'any_live': False})
        if applications.is_mission_skill(topic):
            skill, grade = None, applications.MISSION_SKILLS[topic]
            level = request.GET.get('level') or (_track_level(request.user, topic) if track else 'medium')
        else:
            skill, grade = topic, None
            level = request.GET.get('level') or recommend.level_for(request.user, topic)
            if level not in ('easy', 'medium', 'hard'):
                level = 'hard' if level == 'resolution' else 'medium'
        try:
            tid = applications.pick_mission(level, skill=skill, grade=grade, track=track or None)
        except applications.NoTemplate:
            return render(request, 'quiz/skill_locked.html', {'lang': lang, 'topic_name': _label(topic, lang)}, status=403)
        seed = random.SystemRandom().randrange(1, 2 ** 31)
        rnd_state = random.getstate()
        try:
            random.seed(seed)
            q = applications.build(tid)
        finally:
            random.setstate(rnd_state)
        q['seed'] = seed
        state = _new_state(topic, q, lang, level, track)
        request.session[SESSION_KEY] = state
    q = state['q']
    back = (f"{reverse('quiz:missions')}?lang={lang}&grade={applications.MISSION_SKILLS[topic]}"
            if applications.is_mission_skill(topic) else f"{reverse('quiz:practice_page', args=[topic])}?lang={lang}")
    config = dict(missions.public(q, lang), lang=lang, csrf=get_token(request), current=state['i'],
                  progress=_progress(state, lang), guided=state['guided'], subs=_sub_progress(state, lang),
                  answer_url=reverse('quiz:mission_answer'), guide_url=reverse('quiz:mission_guide'),
                  again_url=f"{reverse('quiz:mission', args=[topic])}?lang={lang}&new=1"
                            + (f'&track={track}' if track else ''), back_url=back,
                  hub_url=f"{reverse('quiz:missions')}?lang={lang}", mode=state.get('mode'),
                  mode_url=reverse('quiz:mission_mode'),
                  can_expert=_solo_ok(q) and not any(state['tries']) and not state.get('expert_failed'),
                  suggest_expert=_solved_on(request.user, topic) >= EXPERT_SUGGEST_AFTER,
                  expert_tries_left=missions.MAX_TRIES - state.get('expert_tries', 0))
    return render(request, 'quiz/mission.html', {
        'lang': lang, 'config': config, 'topic': topic, 'student': student,
        'topic_label': (_label(topic, lang) if not applications.is_mission_skill(topic)
                        else missions.TRACKS[track][lang] if track
                        else ('Mission mélangée' if lang == 'fr' else 'Mixed mission')),
        'level': q.get('level'), 'back_url': back})


def _solo_ok(q):
    """Solo mode needs a final question that stands on its own (a template marks "solo": false otherwise) and that
    cannot be guessed: a number, never a choice (with 2 tries a 3-way choice is right 2 times out of 3 by luck)."""
    t = applications.templates().get(q.get('template'))
    return len(q['checkpoints']) > 1 and q['checkpoints'][-1].get('type') == 'number' \
        and (t is None or t.data.get('solo', True) is not False)


def _solved_on(user, topic):
    return ProblemInteraction.objects.filter(user=user, topic=topic, level='mission', is_correct=True).count()


def _track_level(user, topic):
    """A key-skill track climbs with the child: easy missions first, then medium, then hard."""
    n = _solved_on(user, topic)
    return 'easy' if n < 3 else 'medium' if n < 7 else 'hard'


def _sub_progress(state, lang):
    """Guide sub-steps of the current checkpoint already settled (a page reload keeps them)."""
    i = state['i']
    q = state['q']
    if i >= len(q['checkpoints']):
        return []
    subs = q['checkpoints'][i].get('guide') or []
    done = (state.get('sub') or {}).get(str(i)) or {}
    return [{'k': int(k), 'result': r['result'], 'value': missions.revealed(subs[int(k)], lang),
             'explain': subs[int(k)][f'explain_{lang}']}
            for k, r in sorted(done.items(), key=lambda kv: int(kv[0])) if r.get('result')]


def _payload(request):
    try:
        return json.loads(request.body or b'{}')
    except ValueError:
        return {}


@login_required
@require_POST
def answer(request):
    state = request.session.get(SESSION_KEY)
    if not state or state.get('done'):
        return JsonResponse({'error': 'no-mission'}, status=409)
    data = _payload(request)
    lang = state['lang']
    q = state['q']
    i = state['i']
    try:
        n = int(data.get('n', -1))
    except (TypeError, ValueError):
        n = -1
    if state.get('mode') == 'expert':
        return _answer_expert(request, state, n, data)
    if n != i:
        return JsonResponse({'error': 'stale', 'current': i}, status=409)
    cp = q['checkpoints'][i]
    given = str(data.get('answer', ''))[:60].strip()
    if given == '':
        return JsonResponse({'error': 'empty'}, status=400)
    correct, diag = missions.grade(cp, given)
    state['tries'][i] += 1
    shown_given = given
    if cp['type'] != 'number':
        try:
            shown_given = cp['choices'][int(given)][f'label_{lang}']
        except (ValueError, IndexError):
            shown_given = given
    state['answers'][i].append(shown_given)
    max_tries = 1 if cp['type'] != 'number' and len(cp.get('choices') or []) <= 2 else missions.MAX_TRIES
    out = {'correct': correct, 'n': i}
    if correct or state['tries'][i] >= max_tries:
        state['results'][i] = ('first' if state['tries'][i] == 1 else 'second') if correct else 'shown'
        out.update(settled=True, result=state['results'][i], value=missions.revealed(cp, lang),
                   explain=cp[f'explain_{lang}'])
        if diag and not correct:
            out['feedback'] = diag[f'feedback_{lang}']
        state['i'] = i + 1
    else:
        out.update(settled=False, tries_left=max_tries - state['tries'][i], hint=cp[f'hint_{lang}'],
                   feedback=(diag or {}).get(f'feedback_{lang}', ''))
    if state['i'] >= len(q['checkpoints']):
        out['summary'] = _finish(request, state)
    request.session[SESSION_KEY] = state
    return JsonResponse(out)


def _answer_expert(request, state, n, data):
    """Expert mode: only the final checkpoint. Right → the whole mission is solved; two misses → step by step."""
    q, lang = state['q'], state['lang']
    last = len(q['checkpoints']) - 1
    if n != last:
        return JsonResponse({'error': 'stale', 'current': last}, status=409)
    cp = q['checkpoints'][last]
    given = str(data.get('answer', ''))[:60].strip()
    if given == '':
        return JsonResponse({'error': 'empty'}, status=400)
    correct, diag = missions.grade(cp, given)
    state['expert_tries'] = state.get('expert_tries', 0) + 1
    shown_given = given
    if cp['type'] != 'number':
        try:
            shown_given = cp['choices'][int(given)][f'label_{lang}']
        except (ValueError, IndexError):
            shown_given = given
    state['answers'][last].append(shown_given)
    max_tries = 1 if cp['type'] != 'number' and len(cp.get('choices') or []) <= 2 else missions.MAX_TRIES
    out = {'correct': correct, 'n': last, 'expert': True}
    if correct:
        state['expert_ok'] = True
        state['results'] = ['first'] * len(q['checkpoints'])
        state['i'] = len(q['checkpoints'])
        out.update(settled=True, result='first', value=missions.revealed(cp, lang), explain=cp[f'explain_{lang}'])
        out['summary'] = _finish(request, state)
    elif state['expert_tries'] >= max_tries:
        # not this time: the mission goes on step by step (the answers are not shown, the child works them out)
        state.update(mode='steps', expert_failed=True, i=0)
        state['answers'][last] = []
        out.update(settled=False, switched='steps', feedback=(diag or {}).get(f'feedback_{lang}', ''))
    else:
        out.update(settled=False, tries_left=max_tries - state['expert_tries'],
                   feedback=(diag or {}).get(f'feedback_{lang}', ''))
    request.session[SESSION_KEY] = state
    return JsonResponse(out)


@login_required
@require_POST
def mode(request):
    """Choose how to solve: ``expert`` (only the final answer) before any answer, or ``steps`` at any time."""
    state = request.session.get(SESSION_KEY)
    if not state or state.get('done'):
        return JsonResponse({'error': 'no-mission'}, status=409)
    want = _payload(request).get('mode')
    if want == 'expert':
        if any(state['tries']) or state.get('expert_failed') or not _solo_ok(state['q']):
            return JsonResponse({'error': 'too-late'}, status=409)
        state['mode'] = 'expert'
    elif want == 'steps':
        if state.get('mode') == 'expert' and state.get('expert_tries'):
            state['expert_failed'] = True
            state['answers'][-1] = []
        state['mode'] = 'steps'
    else:
        return JsonResponse({'error': 'mode'}, status=400)
    request.session[SESSION_KEY] = state
    return JsonResponse({'mode': state['mode']})


@login_required
@require_POST
def guide(request):
    """Guided mode. ``step: looking`` (index of the option) or ``step: needed`` (names of tapped numbers)."""
    state = request.session.get(SESSION_KEY)
    if not state or state.get('done'):
        return JsonResponse({'error': 'no-mission'}, status=409)
    data = _payload(request)
    q, lang = state['q'], state['lang']
    state['guided'] = True
    request.session[SESSION_KEY] = state
    if data.get('step') == 'looking':
        opts = q.get('looking_for') or []
        try:
            ok = bool(opts[int(data.get('answer'))]['correct'])
        except (TypeError, ValueError, IndexError):
            ok = False
        right = next((o[f'label_{lang}'] for o in opts if o['correct']), '')
        return JsonResponse({'correct': ok, 'right': right})
    if data.get('step') == 'sub':
        return _guide_sub(request, state, data)
    if data.get('step') == 'needed':
        picked = {str(x) for x in data.get('picked') or []}
        needed, extra = set(q.get('needed') or []), set(q.get('extra') or [])
        return JsonResponse({'correct': picked == needed, 'missing': sorted(needed - picked),
                             'extra': sorted(picked & extra), 'needed': sorted(needed)})
    return JsonResponse({'error': 'step'}, status=400)


def _guide_sub(request, state, data):
    """One guide sub-step of the current checkpoint: 2 tries, then its value is shown (it is help, not a test)."""
    q, lang, i = state['q'], state['lang'], state['i']
    try:
        n, k = int(data.get('n', -1)), int(data.get('k', -1))
    except (TypeError, ValueError):
        return JsonResponse({'error': 'step'}, status=400)
    if n != i or i >= len(q['checkpoints']):
        return JsonResponse({'error': 'stale', 'current': i}, status=409)
    subs = q['checkpoints'][i].get('guide') or []
    if not 0 <= k < len(subs):
        return JsonResponse({'error': 'step'}, status=400)
    given = str(data.get('answer', ''))[:60].strip()
    if given == '':
        return JsonResponse({'error': 'empty'}, status=400)
    sub = dict(subs[k], type='number')
    book = state.setdefault('sub', {}).setdefault(str(i), {})
    rec = book.setdefault(str(k), {'tries': 0, 'result': None})
    if rec['result']:
        return JsonResponse({'error': 'done'}, status=409)
    correct, diag = missions.grade(sub, given)
    rec['tries'] += 1
    out = {'correct': correct, 'n': i, 'k': k}
    if correct or rec['tries'] >= missions.MAX_TRIES:
        rec['result'] = ('first' if rec['tries'] == 1 else 'second') if correct else 'shown'
        out.update(settled=True, result=rec['result'], value=missions.revealed(sub, lang),
                   explain=sub[f'explain_{lang}'])
    else:
        out.update(settled=False, tries_left=missions.MAX_TRIES - rec['tries'])
    request.session[SESSION_KEY] = state
    return JsonResponse(out)


def _finish(request, state):
    """Record the mission once: one interaction, stars, the rating of every concept it touched."""
    q, lang, results = state['q'], state['lang'], state['results']
    state['done'] = True
    solved = all(r in ('first', 'second') for r in results)
    expert = bool(state.get('expert_ok'))
    perfect = all(r == 'first' for r in results) and not state['guided'] and not state.get('expert_failed')
    stars = STARS_PER_STEP * sum(1 for r in results if r in ('first', 'second')) + (PERFECT_BONUS if perfect else 0) \
        + (EXPERT_BONUS if expert else 0)
    elapsed = int(min(MAX_SECONDS, max(0, time.time() - state['started'])))
    missed = next((i for i, r in enumerate(results) if r != 'first'), None)
    error_type = ''
    if missed is not None:
        error_type = f"mission_{q['checkpoints'][missed].get('id', missed)}"[:60]
    steps = []
    for i, c in enumerate(q['checkpoints']):
        steps.append({'ask': missions.plain(c[f'ask_{lang}']), 'given': missions.plain(' → '.join(state['answers'][i])),
                      'result': results[i], 'right': missions.plain(missions.revealed(c, lang)), 'skill': _label(c.get('skill', ''), lang),
                      'is_correct': results[i] in ('first', 'second'),
                      # solo: only the final answer was asked, the steps before it were never answered
                      'solo': expert and i < len(q['checkpoints']) - 1})
    n_ok = sum(1 for s in steps if s['is_correct'])
    summary_text = (f'{n_ok}/{len(steps)} étapes' if lang == 'fr' else f'{n_ok}/{len(steps)} steps') + \
        (' · guidé' if state['guided'] and lang == 'fr' else ' · guided' if state['guided'] else '') + \
        ((' · en solo' if lang == 'fr' else ' · solo') if expert else '')
    review_q = {k: v for k, v in q.items() if k not in ('seed', 'story_parts_fr', 'story_parts_en')}
    spent = activity.seconds_since_last(request.user) or elapsed
    ProblemInteraction.objects.create(
        user=request.user, topic=state['topic'], level='mission', source='mission', is_correct=solved, points_earned=stars,
        error_type=error_type, time_taken_seconds=elapsed, item=(q.get('template') or '')[:20],
        review={'q': review_q, 'lang': lang, 'answer': summary_text, 'answer_index': None, 'answer_data': steps,
                'widget_shape': None, 'feedback': '', 'mission': {'results': results, 'guided': state['guided'],
                                                                  'expert': expert}})
    for pa in ParentAssignment.objects.filter(student=request.user, topic_slug=state['topic'], completed_at__isnull=True):
        pa.record_answer(solved, spent)
    student = _student_of(request.user)
    if stars:
        Student.objects.filter(pk=student.pk).update(total_stars=F('total_stars') + stars)
        student.refresh_from_db(fields=['total_stars'])
    # each checkpoint feeds its own concept: the live verification of every concept the mission touched
    sr = student.skill_ratings or {}
    for c, r in zip(q['checkpoints'], results):
        sk = c.get('skill')
        if not sk:
            continue
        e = sr.get(sk, {'correct': 0, 'total': 0})
        e['total'] += 1
        e['correct'] += r in ('first', 'second')
        sr[sk] = e
    student.skill_ratings = sr
    student.save(update_fields=['skill_ratings'])
    return {'solved': solved, 'perfect': perfect, 'guided': state['guided'], 'stars': stars, 'expert': expert,
            'total_stars': student.total_stars, 'steps': steps, 'seconds': elapsed,
            'explanation': q.get(f'explanation_{lang}', '')}
