"""
game_views.py — the arcade: a games hub and the first game, Island Hop (Saute-Îles).

The page (quiz/game_leap.html + static/quiz/js/leap.js) draws the game on a canvas; questions come from
quiz/games.py in small batches and every answer is posted back, checked here and recorded as a practice answer
(ProblemInteraction, stars, skill ratings, parent assignments), so games count in Progress and the day review.
The correct answer is only sent after the child has picked, so it cannot be read from the page.
"""
import secrets

from django.contrib.auth.decorators import login_required
from django.db.models import F
from django.http import Http404, JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_POST

from . import activity, facts, games, plans
from .labels import resolve_lang
from .models import ParentAssignment, ProblemInteraction, Student
from .views import MAX_QUESTION_SECONDS, _review_snapshot, _student_of

LEVEL_STARS = {'easy': 1, 'medium': 2, 'hard': 3}
SESSION_KEY = 'game_q'
KEEP = 40                                   # questions kept in the session (a batch or two ahead)

GAMES = [
    # slug, emoji, fr, en, blurb fr, blurb en, live
    ('leap', '🏝️', 'Saute-Îles', 'Island Hop',
     'Saute sur l’île qui porte la bonne réponse. Trois cœurs, vingt sauts : jusqu’où iras-tu ?',
     'Jump onto the island with the right answer. Three hearts, twenty jumps: how far can you go?', True),
    ('tower', '🏰', 'La Tour des Nombres', 'Number Tower',
     'Empile des blocs de calcul pour bâtir la plus haute tour.', 'Stack sum blocks to build the tallest tower.', False),
    ('garden', '🌱', 'Le Jardin des Fractions', 'Fraction Garden',
     'Coupe, partage et fais pousser ton jardin avec des fractions.', 'Cut, share and grow a garden with fractions.', False),
    ('market', '🛒', 'Le Marché', 'Market Day',
     'Tiens ton stand : rends la monnaie, gagne des pièces.', 'Run a market stall: give change, earn coins.', False),
]


def _skill_cards(lang):
    return [{'slug': s, 'emoji': e, 'label': fr if lang == 'fr' else en, 'grade': g}
            for s, e, fr, en, g in games.GAME_SKILLS]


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
    cards = [{'slug': s, 'emoji': e, 'name': fr if lang == 'fr' else en, 'blurb': bfr if lang == 'fr' else ben,
              'live': live} for s, e, fr, en, bfr, ben, live in GAMES]
    return render(request, 'quiz/games.html', {
        'lang': lang, 'games': cards, 'skills': _skill_cards(lang), 'student': _student_of(request.user)})


@login_required
def leap(request):
    lang = resolve_lang(request)
    topic, level = _topic_level(request, request.GET)
    student = _student_of(request.user)
    label = next(c['label'] for c in _skill_cards(lang) if c['slug'] == topic)
    config = {
        'topic': topic, 'level': level, 'lang': lang, 'avatar': student.avatar_emoji(),
        'stars': student.total_stars, 'skill': label,
        'batch_url': reverse('quiz:game_leap_batch'), 'answer_url': reverse('quiz:game_leap_answer'),
        'summary_url': reverse('quiz:game_leap_summary'), 'csrf': get_token(request),
        'practice_url': f'/practice/{topic}/?lang={lang}', 'hub_url': f'/games/?lang={lang}',
    }
    return render(request, 'quiz/game_leap.html', {
        'lang': lang, 'student': student, 'skill_label': label, 'level': level, 'topic': topic,
        'config': config})


@login_required
def leap_batch(request):
    """A few questions ahead: text and three choices, never the answer."""
    lang = resolve_lang(request)
    topic, level = _topic_level(request, request.GET)
    left = plans.questions_left(request.user)
    if left == 0:
        return JsonResponse({'questions': [], 'limit_reached': True})
    store = request.session.get(SESSION_KEY, {})
    weak = facts.weak_facts(request.user, topic)
    out = []
    for _ in range(games.BATCH if left is None else min(games.BATCH, left)):
        raw, shown = games.question(topic, level, weak)
        qid = secrets.token_urlsafe(6)
        raw.update(topic=topic, level=level, lang=lang)
        store[qid] = raw
        out.append({'id': qid, 'text': shown['text'], 'choices': shown['choices']})
    request.session[SESSION_KEY] = dict(list(store.items())[-KEEP:])
    return JsonResponse({'questions': out, 'limit_reached': False})


@login_required
@require_POST
def leap_answer(request):
    """Check one pick, record it like a practice answer, and tell the game the right answer."""
    store = request.session.get(SESSION_KEY, {})
    q = store.pop(request.POST.get('id', ''), None)
    if q is None:
        return JsonResponse({'error': 'unknown question'}, status=404)
    request.session[SESSION_KEY] = store
    topic, level, lang = q.pop('topic'), q.pop('level'), q.pop('lang')
    picked = request.POST.get('choice', '')               # '' when the island sank before a pick
    answer_index = next((i for i, c in enumerate(q['choices']) if c['label'] == picked), None)
    correct = answer_index is not None and q['choices'][answer_index]['correct']
    right = next(c['label'] for c in q['choices'] if c['correct'])
    try:
        seconds = int(min(MAX_QUESTION_SECONDS, max(0, int(request.POST.get('ms', 0)) / 1000)))
    except ValueError:
        seconds = 0
    stars = LEVEL_STARS[level] if correct else 0
    spent = activity.seconds_since_last(request.user) or seconds
    ProblemInteraction.objects.create(
        user=request.user, topic=topic, level=level, is_correct=correct, points_earned=stars,
        error_type='' if correct else ('timeout' if not picked else ''), time_taken_seconds=seconds,
        item=q.get('fact') or '',
        review=_review_snapshot(q, lang, picked, answer_index, None, None, ''),
    )
    for pa in ParentAssignment.objects.filter(student=request.user, topic_slug=topic, completed_at__isnull=True):
        pa.record_answer(correct, spent)
    student = _student_of(request.user)
    if correct:
        Student.objects.filter(pk=student.pk).update(total_stars=F('total_stars') + stars)
        student.refresh_from_db(fields=['total_stars'])
    sr = student.skill_ratings
    entry = sr.get(topic, {'correct': 0, 'total': 0})
    entry['total'] += 1
    entry['correct'] += 1 if correct else 0
    sr[topic] = entry
    student.save(update_fields=['skill_ratings'])
    parsed = games.parse(q.get('prompt_fr'))
    fact_text = f'{parsed[0]} {parsed[1]} {parsed[2]} = {right}' if parsed else right
    return JsonResponse({'correct': correct, 'answer': right, 'fact': fact_text,
                         'stars': stars, 'total_stars': student.total_stars})


@login_required
def leap_summary(request):
    """End of a run: the facts still to review on this skill."""
    topic, _ = _topic_level(request, request.GET)
    return JsonResponse({'review': [facts.label(k) for k in facts.weak_facts(request.user, topic)[:6]]})
