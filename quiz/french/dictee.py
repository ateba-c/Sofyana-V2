"""
Self-hosted French Dictation (Dictée) generators (Grades 3-6, PFEQ).

Dictation NEVER shows the target word in the prompt before submission (design doc §5.3).
Audio plays from local self-hosted static files when present, falling back to browser
fr-CA Web Speech API (zero third-party network calls, passing test_no_third_party.py).
Includes an explicit accessibility accommodation toggle recorded in ProblemInteraction.review.
"""
import random

from .kit import fr_typed
from .variant import filter_variant, load_data


def _dictee_gen(bank_key, answer_type='french_word'):
    items = filter_variant(load_data('dictee.json')[bank_key])
    item = random.choice(items)
    prompt = item['clue_fr']
    expl_fr = f'Bonne orthographe : **{item["answer"]}**. {item["hint_fr"]}'
    expl_en = f'Correct spelling: **{item["answer"]}**. {item["hint_en"]}'
    return fr_typed(
        prompt, [item['answer']],
        item['hint_fr'], item['hint_en'],
        expl_fr, expl_en,
        answer_type=answer_type,
        dictation={
            'spoken': item['spoken'],
            'audio_url': item.get('audio_url', ''),  # local /static/quiz/audio/fr/... only
        },
    )


def fr_g3_dictee_mots_gen(level='medium'):
    """FR-ORTH-001 — Dictée de mots fréquents (3e année)."""
    return _dictee_gen('mots_g3', answer_type='french_word')


def fr_g4_dictee_accords_gen(level='medium'):
    """FR-ORTH-001/FR-AGR-010 — Dictée de groupes du nom accordés (4e année)."""
    return _dictee_gen('accords_g4', answer_type='french_word')


def fr_g5_dictee_homophones_gen(level='medium'):
    """FR-ORTH-014..017 — Dictée courte avec homophones (5e année)."""
    return _dictee_gen('homophones_g5', answer_type='french_sentence')


def fr_g6_dictee_phrases_gen(level='medium'):
    """FR-ORTH-018 — Dictée de phrases complètes (6e année)."""
    return _dictee_gen('phrases_g6', answer_type='french_sentence')
