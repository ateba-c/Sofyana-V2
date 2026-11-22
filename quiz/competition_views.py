"""Competition pages: announcements, a competition, the sitting, the review. Logic in quiz/competitions.py."""
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import competitions as cmp
from .labels import resolve_lang
from .models import Competition, CompetitionEntry, CompetitionSignup, ProblemInteraction


def _base(request):
    return 'quiz/base.html' if request.user.is_authenticated else 'quiz/base_landing.html'


def _student_grade(user):
    student = getattr(user, 'student', None) if user.is_authenticated else None
    return student.grade if student else None


def _boards(comp, lang, me=None):
    out = []
    for g in comp.grade_list():
        rows = cmp.leaderboard(comp, g, limit=None)
        mine = next((r for r in rows if me and r['user_id'] == me.pk), None)
        out.append({'grade': g, 'rows': rows[:cmp.LEADERBOARD_SIZE], 'count': len(rows),
                    'mine': mine if mine and mine['rank'] > cmp.LEADERBOARD_SIZE else None,
                    'max_score': cmp.max_score(comp, g)})
    return out


def _comp_ctx(request, comp, lang):
    me = request.user if request.user.is_authenticated else None
    entry = CompetitionEntry.objects.filter(competition=comp, user=me).first() if me else None
    grade = _student_grade(me) if me else None
    boards = _boards(comp, lang, me)
    status = comp.status()
    return {
        'comp': comp, 'title': comp.title(lang), 'status': status, 'entry': entry,
        'entry_over': entry and cmp.is_over(entry),
        'boards': boards, 'open_grade': entry.grade if entry else (grade if grade in comp.grade_list() else comp.grade_list()[0] if comp.grade_list() else None),
        'my_grade': grade, 'is_student': bool(me and hasattr(me, 'student') and not hasattr(me, 'parent_profile')),
        'signed_up': bool(entry) or bool(me and CompetitionSignup.objects.filter(competition=comp, user=me).exists()),
        'signup_count': cmp.signup_count(comp),
        'opens_iso': comp.opens_at.isoformat(), 'closes_iso': comp.closes_at.isoformat(),
    }


def announcements(request):
    lang = resolve_lang(request)
    comp = cmp.current()
    past = list(Competition.objects.filter(published=True, date__lte=timezone.localdate()).order_by('-date')[:6])
    past = [c for c in past if c.status() == 'closed' and c != comp][:4]
    ctx = {'lang': lang, 'base_template': _base(request), 'past': [
        {'comp': c, 'title': c.title(lang), 'podiums': [{'grade': g, 'rows': cmp.leaderboard(c, g, limit=3)} for g in c.grade_list()]}
        for c in past]}
    if comp:
        ctx.update(_comp_ctx(request, comp, lang))
    return render(request, 'quiz/competitions.html', ctx)


def competition_page(request, pk):
    lang = resolve_lang(request)
    comp = get_object_or_404(Competition, pk=pk, published=True)
    ctx = _comp_ctx(request, comp, lang)
    ctx.update({'lang': lang, 'base_template': _base(request), 'detail': True})
    return render(request, 'quiz/competition.html', ctx)


def _can_compete(user):
    return hasattr(user, 'student') and not hasattr(user, 'parent_profile')


@login_required
@require_POST
def competition_signup(request, pk):
    lang = resolve_lang(request)
    comp = get_object_or_404(Competition, pk=pk, published=True)
    if not _can_compete(request.user):
        raise Http404
    cmp.signup(comp, request.user)
    return redirect(f'/competitions/{pk}/?lang={lang}')


@login_required
@require_POST
def competition_start(request, pk):
    lang = resolve_lang(request)
    comp = get_object_or_404(Competition, pk=pk, published=True)
    if not _can_compete(request.user):
        raise Http404
    grade = _student_grade(request.user)
    if grade is None:
        try:
            grade = int(request.POST.get('grade', ''))
        except ValueError:
            return redirect(f'/competitions/{pk}/?lang={lang}')
    try:
        cmp.start(comp, request.user, grade)
    except cmp.Closed:
        return redirect(f'/competitions/{pk}/?lang={lang}')
    return redirect(f'/competitions/{pk}/play/?lang={lang}')


def _entry(request, pk):
    comp = get_object_or_404(Competition, pk=pk)
    entry = CompetitionEntry.objects.filter(competition=comp, user=request.user).select_related('competition').first()
    if not entry:
        raise Http404
    return entry


@login_required
def competition_play(request, pk):
    lang = resolve_lang(request)
    entry = _entry(request, pk)
    if cmp.is_over(entry):
        cmp.finish(entry)
        return redirect(f'/competitions/{pk}/?lang={lang}')
    return render(request, 'quiz/competition_play.html', {
        'lang': lang, 'entry': entry, 'comp': entry.competition, 'title': entry.competition.title(lang),
        'deadline_iso': entry.deadline.isoformat(), 'total': len(cmp.blueprint(entry.competition, entry.grade)),
    })


def _serve(request, entry, lang):
    """The current question (the same one again after a reload), or the end screen."""
    total = len(cmp.blueprint(entry.competition, entry.grade))
    if cmp.is_over(entry):
        cmp.finish(entry)
        entry.refresh_from_db()
        rows = cmp.leaderboard(entry.competition, entry.grade, limit=None)
        rank = next((r['rank'] for r in rows if r['user_id'] == entry.user_id), None)
        return render(request, 'partials/competition_done.html', {
            'lang': lang, 'entry': entry, 'comp': entry.competition, 'total': total, 'rank': rank, 'count': len(rows),
            'max_score': cmp.max_score(entry.competition, entry.grade)})
    key = f'cq_{entry.pk}'
    q = request.session.get(key)
    if not q or q.get('slot') != entry.next_slot or q.get('lang') != lang:
        q = cmp.draw(entry, entry.next_slot, lang)
        q['lang'] = lang
        request.session[key] = q
    return render(request, 'partials/competition_question.html', {
        'question': q, 'topic': q['topic'], 'level': q['level'], 'lang': lang, 'entry': entry, 'total': total,
        'number': entry.next_slot + 1, 'post_url': f'/competitions/{entry.competition_id}/answer/',
        'hx_target': '#comp-area',
    })


@login_required
def competition_question(request, pk):
    return _serve(request, _entry(request, pk), resolve_lang(request))


@login_required
@require_POST
def competition_answer(request, pk):
    from .views import _answer_data, _check_practice, _review_snapshot
    from . import widgets
    lang = resolve_lang(request)
    entry = _entry(request, pk)
    q = request.session.get(f'cq_{entry.pk}')
    # the slot the child was looking at: a double click or an old tab must not answer the next question
    if q and str(q.get('slot')) == request.POST.get('slot') and q.get('slot') == entry.next_slot and not cmp.is_over(entry):
        answer = '' if request.POST.get('skip') else request.POST.get('answer', '').strip()
        correct = bool(answer) and bool(_check_practice(q, answer))
        try:
            answer_index = int(answer)
        except (ValueError, TypeError):
            answer_index = None
        widget_shape = ([widgets.feedback_shape(q, answer, q.get('lang', lang))]
                        if answer and q.get('q_type') in ('build_bars', 'place_point') else None)
        review = _review_snapshot(q, q.get('lang', lang), answer, answer_index, _answer_data(q, answer), widget_shape, '')
        entry = cmp.record(entry, q, answer, correct, review)
    return _serve(request, entry, lang)


@login_required
def competition_review(request, pk):
    """The child's answers with the right ones: only once the competition is closed."""
    lang = resolve_lang(request)
    entry = _entry(request, pk)
    if entry.competition.status() != 'closed':
        return redirect(f'/competitions/{pk}/?lang={lang}')
    from .activity import _preview
    answers = [{'id': p.pk, 'slot': p.slot + 1, 'is_correct': p.is_correct, 'points': p.points_earned,
                'preview': _preview(p.review), 'skipped': not (p.review or {}).get('answer')}
               for p in ProblemInteraction.objects.filter(entry=entry).order_by('slot')]
    return render(request, 'quiz/competition_review.html', {
        'lang': lang, 'entry': entry, 'comp': entry.competition, 'title': entry.competition.title(lang),
        'answers': answers, 'max_score': cmp.max_score(entry.competition, entry.grade)})
