"""
scorecards.py — a child's games and missions at a glance, for the parent dashboard and the child's Progress page.

Games: one GameRun per run (quiz/game_views.py) — runs, record, accuracy, time per answer, the level reached and
the trend (the last 5 runs against the 5 before). Missions: one ProblemInteraction per mission (source='mission')
— played, solved, solo, guided, time, and for a key-skill track the level it has climbed to.
Game answers from before runs were tracked (2026-12-24) were recorded like practice and are not counted here.
"""
from collections import defaultdict
from datetime import timedelta

from django.db.models import Count, Max, Sum
from django.utils import timezone

from . import games
from .models import GameRun, ProblemInteraction

LEVEL_ORDER = {'easy': 0, 'medium': 1, 'hard': 2}
LEVEL_NAMES = {'fr': {'easy': 'Facile', 'medium': 'Moyen', 'hard': 'Difficile'},
               'en': {'easy': 'Easy', 'medium': 'Medium', 'hard': 'Hard'}}
TREND_RUNS = 5


def _pct(a, b):
    return round(100 * a / b) if b else None


GAME_NAMES = {'leap': ('🏝️', 'Saute-Îles', 'Island Hop'), 'tower': ('🏰', 'Tour des Nombres', 'Number Tower')}


def _game_label(game, topic, lang):
    from . import tower
    skills = tower.TOWER_SKILLS if game == 'tower' else games.GAME_SKILLS
    for sk in skills:
        if sk[0] == topic:
            return sk[1], sk[2] if lang == 'fr' else sk[3]
    return '🎮', topic


def game_card(user, lang='fr'):
    runs = list(GameRun.objects.filter(user=user, answered__gt=0).order_by('-started_at'))
    by_topic = defaultdict(list)
    for r in runs:
        by_topic[(r.game, r.topic)].append(r)
    rows = []
    for (game, topic), rs in by_topic.items():              # rs: newest first
        answered = sum(r.answered for r in rs)
        correct = sum(r.correct for r in rs)
        recent, before = rs[:TREND_RUNS], rs[TREND_RUNS:2 * TREND_RUNS]
        acc_recent = _pct(sum(r.correct for r in recent), sum(r.answered for r in recent))
        acc_before = _pct(sum(r.correct for r in before), sum(r.answered for r in before))
        top = max(rs, key=lambda r: LEVEL_ORDER.get(r.level_end, 0)).level_end
        emoji, label = _game_label(game, topic, lang)
        g_emoji, g_fr, g_en = GAME_NAMES.get(game, ('🎮', game, game))
        rows.append({
            'topic': topic, 'emoji': emoji, 'label': label, 'runs': len(rs),
            'game': g_fr if lang == 'fr' else g_en, 'game_emoji': g_emoji,
            'best': max(r.stars for r in rs), 'accuracy': _pct(correct, answered),
            'sec_per_answer': round(sum(r.seconds for r in rs) / answered, 1) if answered else None,
            'level': LEVEL_NAMES[lang].get(top, top), 'level_now': LEVEL_NAMES[lang].get(rs[0].level_end, ''),
            'trend': None if acc_before is None or acc_recent is None else acc_recent - acc_before,
            'crossed': sum(1 for r in rs if r.outcome == 'crossed'),
            'last': timezone.localtime(rs[0].started_at),
            'explore': sum(1 for r in rs if r.mode == 'explore'),
        })
    rows.sort(key=lambda x: x['last'], reverse=True)
    week_ago = timezone.now() - timedelta(days=7)
    return {
        'rows': rows, 'runs': len(runs),
        'minutes': round(sum(r.seconds for r in runs) / 60),
        'runs_week': sum(1 for r in runs if r.started_at >= week_ago),
    }


def mission_card(user, lang='fr'):
    from .mission_views import _track_level                 # view modules: imported late (views imports this one)
    from .views import _topic_label
    qs = ProblemInteraction.objects.filter(user=user, source='mission')
    rows = []
    for r in qs.values('topic').annotate(n=Count('id'), last=Max('created_at'), secs=Sum('time_taken_seconds')):
        items = list(qs.filter(topic=r['topic']).values_list('is_correct', 'review'))
        solved = sum(1 for ok, _ in items if ok)
        solo = sum(1 for _, rv in items if ((rv or {}).get('mission') or {}).get('expert'))
        guided = sum(1 for _, rv in items if ((rv or {}).get('mission') or {}).get('guided'))
        track_level = ''
        if r['topic'].startswith('rule3-'):
            track_level = LEVEL_NAMES[lang][_track_level(user, r['topic'])]
        rows.append({
            'topic': r['topic'], 'label': _topic_label(r['topic'], lang), 'played': r['n'], 'solved': solved,
            'solo': solo, 'guided': guided, 'success': _pct(solved, r['n']),
            'avg_minutes': round(r['secs'] / r['n'] / 60, 1) if r['n'] else None,
            'track_level': track_level, 'last': timezone.localtime(r['last']),
        })
    rows.sort(key=lambda x: x['last'], reverse=True)
    played = sum(x['played'] for x in rows)
    return {'rows': rows, 'played': played, 'solved': sum(x['solved'] for x in rows),
            'solo': sum(x['solo'] for x in rows)}


def play_card(user, lang='fr'):
    g, m = game_card(user, lang), mission_card(user, lang)
    return {'games': g, 'missions': m, 'empty': not g['rows'] and not m['rows']}
