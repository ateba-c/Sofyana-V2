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


def _pick_checkpoint(kind, grades=None, error_type='read_explicit_miss'):
    pool = []
    for p in all_passages():
        if grades and p['grade'] not in grades:
            continue
        for cp in p['checkpoints']:
            if cp['kind'] == kind:
                pool.append((p, cp))
    if not pool:
        for p in all_passages():
            for cp in p['checkpoints']:
                if cp['kind'] == kind:
                    pool.append((p, cp))
    p, cp = random.choice(pool)
    return fr_mc(
        cp['prompt_fr'],
        cp['correct'],
        [(w, error_type, cp['expl_fr'], cp['expl_en']) for w in cp['wrong']],
        cp['hint_fr'],
        cp['hint_en'],
        cp['expl_fr'],
        cp['expl_en'],
        passage=p['text'],
        passage_title=f'{p["title"]} ({p["genre"]})',
    )


# ── Grade 3 — Lecture ─────────────────────────────────────────────────────────

def fr_g3_lecture_explicite_gen(level='medium'):
    """FR-READ-003/004/005 — Repérer une information explicite dans un texte."""
    return _pick_checkpoint('explicite', grades=(3,), error_type='read_explicit_miss')


def fr_g3_lecture_elements_gen(level='medium'):
    """FR-READ-004/005 — Identifier les personnages, le lieu, le temps et le problème."""
    return _pick_checkpoint('elements', grades=(3,), error_type='read_explicit_miss')


def fr_g3_lecture_ordre_gen(level='medium'):
    """FR-READ-006 — Remettre les événements d’un texte en ordre chronologique."""
    pool = all_passages(grade=3) if level == 'easy' else (all_passages(grade=3) + all_passages(grade=4))
    p = random.choice(pool)
    events = p['order_events']
    prompt = 'Remets les événements du texte dans le bon **ordre chronologique** (du début à la fin).'
    hint_fr = 'Relis le texte du premier au dernier paragraphe pour suivre l’ordre des actions.'
    hint_en = 'Reread the passage from start to finish to follow the chronological order.'
    expl_fr = f'Ordre chronologique : **{" → ".join(events)}**'
    expl_en = f'Chronological order: **{" → ".join(events)}**'
    return fr_order(
        prompt, events, hint_fr, hint_en, expl_fr, expl_en,
        passage=p['text'],
        passage_title=f'{p["title"]} ({p["genre"]})',
    )


# ── Grade 4 — Lecture ─────────────────────────────────────────────────────────

def fr_g4_lecture_idee_principale_gen(level='medium'):
    """FR-READ-007/008 — Identifier le sujet et l’idée principale."""
    return _pick_checkpoint('idee_principale', grades=(3, 4), error_type='read_inference_unsupported')


def fr_g4_lecture_inference_gen(level='medium'):
    """FR-READ-010 — Faire une inférence simple à partir d’indices du texte."""
    return _pick_checkpoint('inference', grades=(3, 4), error_type='read_inference_unsupported')


def fr_g4_lecture_mot_contexte_gen(level='medium'):
    """FR-READ-012 — Comprendre le sens d’un mot à l’aide du contexte."""
    return _pick_checkpoint('mot_contexte', grades=(4, 5, 6), error_type='voc_meaning')


# ── Grade 5 — Lecture & Littérature ───────────────────────────────────────────

def fr_g5_lecture_referent_gen(level='medium'):
    """FR-READ-013 — Identifier le référent d’un pronom ou d’un groupe de reprise."""
    return _pick_checkpoint('referent', grades=(4, 5, 6), error_type='read_referent_error')


def fr_g5_lecture_details_gen(level='medium'):
    """FR-READ-009/011 — Repérer les détails pertinents et justifier une inférence."""
    return _pick_checkpoint('details', grades=(5, 6), error_type='read_inference_unsupported')


def fr_g5_litterature_genres_gen(level='medium'):
    """FR-LIT-001 — Reconnaître les genres littéraires (conte, légende, poème, dialogue, lettre)."""
    return _pick_checkpoint('genre', grades=(3, 4, 5, 6), error_type='read_explicit_miss')


# ── Grade 6 — Lecture & Littérature ───────────────────────────────────────────

def fr_g6_lecture_interpretation_gen(level='medium'):
    """FR-READ-014/015 — Interpréter un texte et dégager le message ou les motivations."""
    return _pick_checkpoint('interpretation', grades=(6,), error_type='read_inference_unsupported')


def fr_g6_litterature_procedes_gen(level='medium'):
    """FR-LIT-002 — Repérer les procédés littéraires (comparaison, métaphore, personnification)."""
    return _pick_checkpoint('procede', grades=(4, 5, 6), error_type='read_inference_unsupported')


def fr_g6_litterature_quebec_gen(level='medium'):
    """FR-LIT-003 — Comprendre des récits, lieux et expressions de la culture québécoise."""
    return _pick_checkpoint('quebec', grades=(5, 6), error_type='voc_meaning')
