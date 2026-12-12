"""
Missions-style multi-checkpoint French Reading Passages (Phase 3 — Lecture & Littérature).

Reuses the calm, progressive UX pattern of Math Missions (one immutable passage +
sequential comprehension checkpoints, 2 tries per checkpoint, stars earned, and
skill-tagged ProblemInteraction records).

Gated strictly behind SOFYANA_FRENCH and the always-on French QA certification gate:
a grade's reading passages open only when at least one Lecture/Littérature skill for
that grade is live (certified).
"""
import json
import random
import time

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db.models import F
from django.http import Http404, JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_POST

from qastudio.certification import is_skill_live

from . import activity
from .french import lecture
from .labels import resolve_lang
from .models import ParentAssignment, ProblemInteraction, Student
from .views import _student_of

SESSION_KEY = 'fr_lecture_mission'
MAX_SECONDS = 1800
STARS_PER_CHECKPOINT = 1
PERFECT_BONUS = 2

LECTURE_SKILLS_BY_GRADE = {
    3: ('fr-g3-lecture-explicite', 'fr-g3-lecture-elements', 'fr-g3-lecture-ordre'),
    4: ('fr-g4-lecture-idee-principale', 'fr-g4-lecture-inference', 'fr-g4-lecture-mot-contexte'),
    5: ('fr-g5-lecture-referent', 'fr-g5-lecture-details', 'fr-g5-litterature-genres'),
    6: ('fr-g6-lecture-interpretation', 'fr-g6-litterature-procedes', 'fr-g6-litterature-quebec'),
}


def live_lecture_grades():
    """Grades (3-6) that have at least one certified Lecture/Littérature skill."""
    if not getattr(settings, 'FRENCH_ENABLED', False):
        return []
    return [g for g, slugs in LECTURE_SKILLS_BY_GRADE.items() if any(is_skill_live(s) for s in slugs)]


def _grade_live(grade):
    return grade in live_lecture_grades()


def _locked(request, lang, name='Missions de lecture'):
    return render(request, 'quiz/skill_locked.html', {'lang': lang, 'topic_name': name}, status=403)


def _public_passage(state, lang):
    """Only what the browser needs to display (never sends the answer key)."""
    p = state['passage']
    cps = []
    for idx, cp in enumerate(state['checkpoints']):
        cps.append({
            'n': idx,
            'prompt_fr': cp['prompt_fr'],
            'choices': [c['label'] for c in cp['choices']],
            'hint': cp['hint_fr'] if lang == 'fr' else (cp['hint_en'] or cp['hint_fr']),
        })
    return {
        'id': p['id'],
        'grade': p['grade'],
        'genre': p['genre'],
        'title': p['title'],
        'text': p['text'],
        'checkpoints': cps,
    }


def _progress(state, lang):
    out = []
    for i, r in enumerate(state['results']):
        if r:
            cp = state['checkpoints'][i]
            right_label = next(c['label'] for c in cp['choices'] if c['correct'])
            out.append({
                'n': i,
                'result': r,
                'value': right_label,
                'explain': cp['expl_fr'] if lang == 'fr' else (cp['expl_en'] or cp['expl_fr']),
            })
    return out


def _build_session_state(passage, lang):
    rng = random.Random(random.SystemRandom().randrange(1, 2 ** 31))
    cps = []
    for cp in passage['checkpoints']:
        choices = [{'label': cp['correct'], 'correct': True}] + [
            {'label': w, 'correct': False} for w in cp['wrong']
        ]
        rng.shuffle(choices)
        cps.append({
            'skill': cp['skill'],
            'kind': cp['kind'],
            'prompt_fr': cp['prompt_fr'],
            'choices': choices,
            'hint_fr': cp['hint_fr'],
            'hint_en': cp['hint_en'],
            'expl_fr': cp['expl_fr'],
            'expl_en': cp['expl_en'],
        })
    return {
        'passage_id': passage['id'],
        'passage': {
            'id': passage['id'],
            'grade': passage['grade'],
            'genre': passage['genre'],
            'title': passage['title'],
            'text': passage['text'],
        },
        'checkpoints': cps,
        'lang': lang,
        'i': 0,
        'started': time.time(),
        'tries': [0] * len(cps),
        'results': [None] * len(cps),
        'accommodation': '',
        'done': False,
    }


@login_required
def hub(request):
    lang = resolve_lang(request)
    grades = live_lecture_grades()
    if not grades:
        return _locked(request, lang, 'Missions de lecture' if lang == 'fr' else 'Reading Missions')
    student = _student_of(request.user)
    try:
        grade = int(request.GET.get('grade') or 0)
    except ValueError:
        grade = 0
    if grade not in grades:
        grade = student.grade if student.grade in grades else grades[0]

    passages = lecture.all_passages(grade=grade)
    done_ids = set(
        ProblemInteraction.objects.filter(user=request.user, level='lecture', is_correct=True)
        .values_list('item', flat=True)
    )
    cards = [{
        'id': p['id'],
        'title': p['title'],
        'genre': p['genre'],
        'grade': p['grade'],
        'steps': len(p['checkpoints']),
        'completed': p['id'][:20] in done_ids,
    } for p in passages]

    request.session['ui_subject'] = 'fr'
    return render(request, 'quiz/lecture_hub.html', {
        'lang': lang,
        'subject': 'fr',
        'grade': grade,
        'grades': grades,
        'cards': cards,
        'student': student,
    })


@login_required
def passage_page(request, passage_id):
    lang = resolve_lang(request)
    if not getattr(settings, 'FRENCH_ENABLED', False):
        return _locked(request, lang)
    p = lecture.get_passage(passage_id)
    if not p:
        raise Http404
    if not _grade_live(p['grade']):
        return _locked(request, lang, p['title'])

    student = _student_of(request.user)
    state = request.session.get(SESSION_KEY)
    resume = (
        state and state.get('passage_id') == passage_id
        and not state.get('done') and not request.GET.get('new')
    )
    if not resume:
        state = _build_session_state(p, lang)
        request.session[SESSION_KEY] = state

    request.session['ui_subject'] = 'fr'
    back_url = f"{reverse('quiz:lecture_hub')}?lang={lang}&grade={p['grade']}"
    config = dict(
        _public_passage(state, lang),
        lang=lang,
        csrf=get_token(request),
        current=state['i'],
        progress=_progress(state, lang),
        answer_url=reverse('quiz:lecture_answer'),
        again_url=f"{reverse('quiz:lecture_passage', args=[passage_id])}?lang={lang}&new=1",
        back_url=back_url,
    )
    return render(request, 'quiz/lecture_passage.html', {
        'lang': lang,
        'subject': 'fr',
        'passage': p,
        'student': student,
        'config': config,
        'back_url': back_url,
    })


@login_required
@require_POST
def answer(request):
    if not getattr(settings, 'FRENCH_ENABLED', False):
        return JsonResponse({'error': 'disabled'}, status=403)
    state = request.session.get(SESSION_KEY)
    if not state or state.get('done'):
        return JsonResponse({'error': 'no-session'}, status=409)
    try:
        data = json.loads(request.body or b'{}')
    except ValueError:
        data = {}
    lang = state['lang']
    i = state['i']
    try:
        n = int(data.get('n', -1))
    except (TypeError, ValueError):
        n = -1
    if n != i:
        return JsonResponse({'error': 'stale', 'current': i}, status=409)

    if data.get('accommodation') == 'read_aloud':
        state['accommodation'] = 'read_aloud'

    cp = state['checkpoints'][i]
    try:
        idx = int(data.get('answer', -1))
        chosen = cp['choices'][idx]
    except (TypeError, ValueError, IndexError):
        return JsonResponse({'error': 'invalid-choice'}, status=400)

    correct = bool(chosen['correct'])
    state['tries'][i] += 1
    max_tries = 1 if len(cp['choices']) <= 2 else 2
    out = {'correct': correct, 'n': i}

    if correct or state['tries'][i] >= max_tries:
        res = ('first' if state['tries'][i] == 1 else 'second') if correct else 'shown'
        state['results'][i] = res
        right_label = next(c['label'] for c in cp['choices'] if c['correct'])
        explain = cp['expl_fr'] if lang == 'fr' else (cp['expl_en'] or cp['expl_fr'])
        out.update(settled=True, result=res, value=right_label, explain=explain)
        state['i'] = i + 1

        # Record skill-tagged ProblemInteraction for this checkpoint (French = excluded from free quota)
        stars_earned = STARS_PER_CHECKPOINT if correct else 0
        elapsed = int(min(MAX_SECONDS, max(0, time.time() - state['started'])))
        spent = activity.seconds_since_last(request.user) or elapsed
        review = {
            'q': {
                'q_type': 'multiple_choice',
                'content_lang': 'fr',
                'passage_title': state['passage']['title'],
                'passage': state['passage']['text'],
                'prompt_fr': cp['prompt_fr'],
                'prompt_en': cp['prompt_fr'],
                'choices': cp['choices'],
                'explanation_fr': cp['expl_fr'],
                'explanation_en': cp['expl_en'],
            },
            'lang': lang,
            'answer': str(idx),
            'answer_index': idx,
            'feedback': '',
        }
        if state.get('accommodation'):
            review['accommodation'] = state['accommodation']

        ProblemInteraction.objects.create(
            user=request.user,
            topic=cp['skill'],
            level='lecture',
            is_correct=correct,
            points_earned=stars_earned,
            error_type='' if correct else 'read_explicit_miss',
            time_taken_seconds=elapsed,
            item=state['passage_id'][:20],
            review=review,
        )
        for pa in ParentAssignment.objects.filter(
            student=request.user, topic_slug=cp['skill'], completed_at__isnull=True,
        ):
            pa.record_answer(correct, spent)

        student = _student_of(request.user)
        if stars_earned:
            Student.objects.filter(user=request.user).update(total_stars=F('total_stars') + stars_earned)
            student.refresh_from_db()
        sr = student.skill_ratings
        entry = sr.get(cp['skill'], {'correct': 0, 'total': 0})
        entry['total'] += 1
        if correct:
            entry['correct'] += 1
        sr[cp['skill']] = entry
        student.skill_ratings = sr
        student.save(update_fields=['skill_ratings'])

        if state['i'] >= len(state['checkpoints']):
            state['done'] = True
            perfect = all(r == 'first' for r in state['results'])
            if perfect:
                Student.objects.filter(user=request.user).update(total_stars=F('total_stars') + PERFECT_BONUS)
                student.refresh_from_db()
            out['done'] = True
            out['perfect'] = perfect
            out['bonus'] = PERFECT_BONUS if perfect else 0
        out['total_stars'] = student.total_stars
    else:
        out['settled'] = False
        out['feedback'] = (
            'Presque! Relis le passage et essaie une deuxième fois.'
            if lang == 'fr' else 'Almost! Reread the passage and try once more.'
        )

    request.session[SESSION_KEY] = state
    request.session.modified = True
    return JsonResponse(out)
