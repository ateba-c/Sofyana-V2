"""
Deterministic French Reading & Literature (Lecture & Littérature) generators (Grades 3-6, PFEQ).

Every question attaches the immutable passage text (``passage``, ``passage_title``)
so the child always reads the passage alongside the question and can optionally tap
Read-Aloud (recorded as ``accommodation='read_aloud'`` in ProblemInteraction.review).
"""
import random

from .kit import fr_mc, fr_order
from .variant import filter_variant, load_data


def all_passages(grade=None):
    """Return variant-filtered passages, optionally scoped to a single grade (3-6)."""
    passages = filter_variant(load_data('passages.json')['passages'])
    if grade is not None:
        return [p for p in passages if p.get('grade') == grade]
    return passages


def get_passage(passage_id):
    """Look up one variant-compatible passage by id, or None."""
    for p in all_passages():
        if p['id'] == passage_id:
            return p
    return None


# What a missed checkpoint says about the reading: the same codes the Reading Missions record
# (quiz.lecture_views.ERROR_BY_KIND), labelled in views.ERROR_TYPE_LABELS and coached in progress.TIPS.
ERROR_BY_KIND = {
    'explicite': 'read_explicit', 'elements': 'read_explicit', 'details': 'read_explicit',
    'inference': 'read_inference', 'interpretation': 'read_inference', 'idee_principale': 'read_inference',
    'referent': 'read_inference', 'mot_contexte': 'voc_meaning',
    'genre': 'lit_knowledge', 'procede': 'lit_knowledge', 'quebec': 'lit_knowledge',
}


def _passage_title(p, show_genre=True):
    """Title shown above the passage. The genre is hidden when the question asks for the genre."""
    return f'{p["title"]} ({p["genre"]})' if show_genre else p['title']


_LEVELS = ('easy', 'medium', 'hard')


def _pick_checkpoint(kind, grades=None, level='medium'):
    """One checkpoint of this kind. Each checkpoint carries its own level (easy: the answer is stated
    and the hint points to it; medium: a reformulation or a detail to tell apart; hard: close,
    text-based distractors and a strategy-only hint), so one item never appears under two levels."""
    everywhere = [(p, cp) for p in all_passages() for cp in p['checkpoints'] if cp['kind'] == kind]
    pool = [(p, cp) for p, cp in everywhere if not grades or p['grade'] in grades] or everywhere
    if not pool:
        raise LookupError(f'No reading checkpoint of kind {kind!r} in passages.json')
    wanted = level if level in _LEVELS else 'medium'
    leveled = [(p, cp) for p, cp in pool if cp.get('level', 'medium') == wanted]
    if not leveled:                                   # nearest level first, never an empty pool
        order = {'easy': ('medium', 'hard'), 'medium': ('easy', 'hard'), 'hard': ('medium', 'easy')}[wanted]
        for alt in order:
            leveled = [(p, cp) for p, cp in pool if cp.get('level', 'medium') == alt]
            if leveled:
                break
    p, cp = random.choice(leveled or pool)
    error_type = ERROR_BY_KIND.get(kind, 'read_explicit')
    return fr_mc(
        cp['prompt_fr'],
        cp['correct'],
        [(w, error_type, cp['expl_fr'], cp['expl_en']) for w in cp['wrong']],
        cp['hint_fr'],
        cp['hint_en'],
        cp['expl_fr'],
        cp['expl_en'],
        passage=p['text'],
        passage_title=_passage_title(p, show_genre=(kind != 'genre')),
    )


# ── Grade 3 — Lecture ─────────────────────────────────────────────────────────

def fr_g3_lecture_explicite_gen(level='medium'):
    """FR-READ-003/004/005 — Repérer une information explicite dans un texte."""
    return _pick_checkpoint('explicite', grades=(3,), level=level)


def fr_g3_lecture_elements_gen(level='medium'):
    """FR-READ-004/005 — Identifier les personnages, le lieu, le temps et le problème."""
    return _pick_checkpoint('elements', grades=(3,), level=level)


def fr_g3_lecture_ordre_gen(level='medium'):
    """FR-READ-006 — Remettre les événements d’un texte en ordre chronologique.

    Only passages whose sequence is marked in the text itself (time words, « ensuite », turns of a
    dialogue) carry an ``order`` block; descriptive poems and informational texts without a
    chronology are never used. easy: the text follows the order with clear time words; medium: one
    step needs a cause or the turns of speech; hard: the text order differs from the chronology.
    """
    usable = [p for p in all_passages() if p.get('order')]
    wanted = level if level in _LEVELS else 'medium'
    pool = [p for p in usable if p['order']['level'] == wanted] or usable
    p = random.choice(pool)
    o = p['order']
    prompt = 'Remets les événements du texte dans le bon **ordre chronologique** (du début à la fin).'
    return fr_order(
        prompt, p['order_events'], o['hint_fr'], o['hint_en'], o['expl_fr'], o['expl_en'],
        passage=p['text'],
        passage_title=_passage_title(p),
    )


# ── Grade 4 — Lecture ─────────────────────────────────────────────────────────

def fr_g4_lecture_idee_principale_gen(level='medium'):
    """FR-READ-007/008 — Identifier le sujet et l’idée principale."""
    return _pick_checkpoint('idee_principale', grades=(3, 4), level=level)


def fr_g4_lecture_inference_gen(level='medium'):
    """FR-READ-010 — Faire une inférence simple à partir d’indices du texte."""
    return _pick_checkpoint('inference', grades=(3, 4), level=level)


def fr_g4_lecture_mot_contexte_gen(level='medium'):
    """FR-READ-012 — Comprendre le sens d’un mot à l’aide du contexte."""
    return _pick_checkpoint('mot_contexte', grades=(4, 5, 6), level=level)


# ── Grade 5 — Lecture & Littérature ───────────────────────────────────────────

def fr_g5_lecture_referent_gen(level='medium'):
    """FR-READ-013 — Identifier le référent d’un pronom ou d’un groupe de reprise."""
    return _pick_checkpoint('referent', grades=(4, 5, 6), level=level)


def fr_g5_lecture_details_gen(level='medium'):
    """FR-READ-009/011 — Repérer les détails pertinents et justifier une inférence."""
    return _pick_checkpoint('details', grades=(5, 6), level=level)


def fr_g5_litterature_genres_gen(level='medium'):
    """FR-LIT-001 — Reconnaître les genres littéraires (conte, légende, poème, dialogue, lettre)."""
    return _pick_checkpoint('genre', grades=(3, 4, 5, 6), level=level)


# ── Grade 6 — Lecture & Littérature ───────────────────────────────────────────

def fr_g6_lecture_interpretation_gen(level='medium'):
    """FR-READ-014/015 — Interpréter un texte et dégager le message ou les motivations."""
    return _pick_checkpoint('interpretation', grades=(6,), level=level)


def fr_g6_litterature_procedes_gen(level='medium'):
    """FR-LIT-002 — Repérer les procédés littéraires (comparaison, métaphore, personnification)."""
    return _pick_checkpoint('procede', grades=(4, 5, 6), level=level)


def fr_g6_litterature_quebec_gen(level='medium'):
    """FR-LIT-003 — Comprendre des récits, lieux et expressions de la culture québécoise."""
    return _pick_checkpoint('quebec', grades=(5, 6), level=level)
