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


_LEVELS = {'easy': {1}, 'medium': {1, 2}, 'hard': {2}}
# Homophone dictation: level = number of homophone pairs in the sentence (1, 2, 3+).
_LEVELS_BY_PAIRS = {'easy': {1}, 'medium': {2}, 'hard': {3}}


def _dictee_gen(bank_key, answer_type='french_word', level='medium', levels=_LEVELS):
    items = filter_variant(load_data('dictee.json')[bank_key])
    pool = [x for x in items if x.get('level', 1) in levels.get(level, {1, 2})] or items
    item = random.choice(pool)
    prompt = item['clue_fr']
    sep = ' ' if item['answer'][-1] in '.?!' else '. '
    # The explanation states the rule applied to this item (never a copy of the hint).
    expl_fr = f'Bonne orthographe : **{item["answer"]}**{sep}{item["rule_fr"]}'
    expl_en = f'Correct spelling: **{item["answer"]}**{sep}{item["rule_en"]}'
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
    return _dictee_gen('mots_g3', answer_type='french_word', level=level)


def fr_g4_dictee_accords_gen(level='medium'):
    """FR-ORTH-001/FR-AGR-010 — Dictée de groupes du nom accordés (4e année)."""
    return _dictee_gen('accords_g4', answer_type='french_word', level=level)


def fr_g5_dictee_homophones_gen(level='medium'):
    """FR-ORTH-014..017 — Dictée courte avec homophones (5e année)."""
    return _dictee_gen('homophones_g5', answer_type='french_sentence', level=level, levels=_LEVELS_BY_PAIRS)


def fr_g6_dictee_phrases_gen(level='medium'):
    """FR-ORTH-018 — Dictée de phrases complètes (6e année)."""
    return _dictee_gen('phrases_g6', answer_type='french_sentence', level=level)
