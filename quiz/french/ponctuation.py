"""
Deterministic French punctuation (Ponctuation) generators (Grades 3-6, PFEQ, OQLF).
"""
import random

from .kit import fr_mc, fr_typed
from .variant import filter_variant, load_data


def _data():
    return load_data('ponctuation.json')


def fr_g3_majuscule_gen(level='medium'):
    """FR-PUNC-001 — Utiliser la majuscule (début de phrase et noms propres)."""
    item = random.choice(filter_variant(_data()['majuscule']))
    hint_fr = 'Majuscule au premier mot de la phrase et aux noms propres (prénoms, villes, fleuves), mais pas aux mois ni aux adjectifs.'
    hint_en = 'Capitalize the first word of the sentence and proper nouns, not months or adjectives.'
    return fr_mc(item['prompt_fr'], item['correct'],
                 [(w, 'punc_missing', item['expl_fr'], item['expl_en']) for w in item['wrong']],
                 hint_fr, hint_en, item['expl_fr'], item['expl_en'])


def fr_g3_points_fin_phrase_gen(level='medium'):
    """FR-PUNC-002/003/004 — Choisir le point (., ?, !)."""
    item = random.choice(filter_variant(_data()['points_fin']))
    prompt = f'Quel signe de ponctuation termine cette phrase : « {item["sentence"]} »?'
    hint_fr = 'Point (.) pour une information, point d’interrogation (?) pour une question, point d’exclamation (!) pour une émotion.'
    hint_en = 'Period (.) for statements, question mark (?) for questions, exclamation mark (!) for strong feelings.'
    if level == 'hard':
        return fr_typed(prompt, [item['answer']], hint_fr, hint_en,
                        item['expl_fr'], item['expl_en'], answer_type='french_strict')
    distractors = [(p, 'punc_missing', item['expl_fr'], item['expl_en']) for p in ('.', '?', '!') if p != item['answer']]
    return fr_mc(prompt, item['answer'], distractors, hint_fr, hint_en, item['expl_fr'], item['expl_en'])


def fr_g4_virgule_enumeration_gen(level='medium'):
    """FR-PUNC-005 — Utiliser la virgule dans une énumération."""
    item = random.choice(filter_variant(_data()['virgule_enum']))
    prompt = 'Choisis la phrase où les **virgules de l’énumération** sont bien placées.'
    hint_fr = 'Sépare les éléments d’une liste par des virgules, sans mettre de virgule devant « et ».'
    hint_en = 'Separate list items with commas, with no comma before "et".'
    return fr_mc(prompt, item['correct'],
                 [(w, 'punc_missing', item['expl_fr'], item['expl_en']) for w in item['wrong']],
                 hint_fr, hint_en, item['expl_fr'], item['expl_en'])


def fr_g5_virgule_complement_gen(level='medium'):
    """FR-PUNC-005 — Détacher un complément de phrase placé en début de phrase."""
    item = random.choice(filter_variant(_data()['virgule_complement']))
    prompt = 'Choisis la phrase où la **virgule après le complément de phrase** est bien placée.'
    hint_fr = 'Un complément de phrase (temps, lieu) déplacé au début est suivi d’une virgule.'
    hint_en = 'A sentence complement moved to the beginning is followed by a comma.'
    return fr_mc(prompt, item['correct'],
                 [(w, 'punc_missing', item['expl_fr'], item['expl_en']) for w in item['wrong']],
                 hint_fr, hint_en, item['expl_fr'], item['expl_en'])


def fr_g6_ponctuer_texte_gen(level='medium'):
    """FR-PUNC-006 — Ponctuer un court texte."""
    item = random.choice(filter_variant(_data()['ponctuer_texte']))
    prompt = 'Choisis le court texte correctement **ponctué** (points, virgules et majuscules).'
    hint_fr = 'Repère où finit chaque phrase (., ?, !), vérifie la majuscule suivante et les virgules.'
    hint_en = 'Check each sentence boundary (., ?, !), following capital letters, and commas.'
    return fr_mc(prompt, item['correct'],
                 [(w, 'punc_missing', item['expl_fr'], item['expl_en']) for w in item['wrong']],
                 hint_fr, hint_en, item['expl_fr'], item['expl_en'])
