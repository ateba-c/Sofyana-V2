"""
Deterministic French punctuation (Ponctuation) generators (Grades 3-6, PFEQ, OQLF).

Bank items may carry a ``level`` tag ('easy' | 'medium' | 'hard' or a list);
untagged items serve every level.
"""
import random

from .kit import fr_mc, fr_typed
from .variant import filter_variant, load_data

_LEVELS = ('easy', 'medium', 'hard')


def _data():
    return load_data('ponctuation.json')


def _levels_of(item):
    tag = item.get('level') if isinstance(item, dict) else None
    if not tag:
        return _LEVELS
    return (tag,) if isinstance(tag, str) else tuple(tag)


def _pool(items, level):
    items = filter_variant(items)
    lv = level if level in _LEVELS else 'medium'
    pool = [it for it in items if lv in _levels_of(it)]
    return pool or items


def _mc_item(prompt, item, hint_fr, hint_en):
    return fr_mc(prompt, item['correct'],
                 [(w, 'punc_missing', item['expl_fr'], item['expl_en']) for w in item['wrong']],
                 hint_fr, hint_en, item['expl_fr'], item['expl_en'])


def fr_g3_majuscule_gen(level='medium'):
    """FR-PUNC-001 — Utiliser la majuscule (début de phrase et noms propres)."""
    item = random.choice(_pool(_data()['majuscule'], level))
    prompt = 'Choisis la phrase où les **majuscules** sont bien placées.'
    hint_fr = ('Majuscule au premier mot de la phrase et aux noms propres (prénoms, noms d’animaux, de villes, '
               'de pays, de cours d’eau, de rues…). Les jours et les mois s’écrivent en minuscules.')
    hint_en = ('Capitalize the first word of the sentence and proper nouns (first names, pet names, cities, '
               'countries, rivers, streets…). Days and months are lowercase in French.')
    return _mc_item(prompt, item, hint_fr, hint_en)


def fr_g3_points_fin_phrase_gen(level='medium'):
    """FR-PUNC-002/003/004 — Choisir le point (., ?, !)."""
    item = random.choice(_pool(_data()['points_fin'], level))
    hint_fr = ('Point (.) pour donner une information, point d’interrogation (?) pour poser une question, '
               'point d’exclamation (!) pour exprimer une émotion forte.')
    hint_en = ('Period (.) to give information, question mark (?) to ask a question, '
               'exclamation mark (!) to express a strong feeling.')
    if level == 'hard':
        prompt = f'Écris le signe de ponctuation (. ou ? ou !) qui termine cette phrase : « {item["sentence"]} »'
        return fr_typed(prompt, [item['answer']], hint_fr, hint_en,
                        item['expl_fr'], item['expl_en'], answer_type='french_strict')
    prompt = f'Quel signe de ponctuation termine cette phrase : « {item["sentence"]} »?'
    distractors = [(p, 'punc_missing', item['expl_fr'], item['expl_en']) for p in ('.', '?', '!') if p != item['answer']]
    return fr_mc(prompt, item['answer'], distractors, hint_fr, hint_en, item['expl_fr'], item['expl_en'])


def fr_g4_virgule_enumeration_gen(level='medium'):
    """FR-PUNC-005 — Utiliser la virgule dans une énumération."""
    item = random.choice(_pool(_data()['virgule_enum'], level))
    prompt = 'Choisis la phrase où les **virgules de l’énumération** sont bien placées.'
    hint_fr = ('Dans une énumération, on sépare les éléments par des virgules. Devant le « et » qui relie '
               'le dernier élément, on ne met pas de virgule.')
    hint_en = 'In a list, separate the items with commas. No comma before the "et" that joins the last item.'
    return _mc_item(prompt, item, hint_fr, hint_en)


def fr_g5_virgule_complement_gen(level='medium'):
    """FR-PUNC-005 — Détacher un complément de phrase placé en début de phrase."""
    item = random.choice(_pool(_data()['virgule_complement'], level))
    prompt = 'Choisis la phrase où le **complément de phrase** est bien détaché par la virgule.'
    hint_fr = ('Un complément de phrase placé au début est suivi d’une virgule. Placé entre le sujet et le verbe, '
               'il est encadré par deux virgules. On ne sépare jamais le sujet de son verbe par une seule virgule.')
    hint_en = ('A sentence complement placed at the start is followed by a comma. Placed between the subject and '
               'the verb, it is framed by two commas. Never separate the subject from its verb with a single comma.')
    return _mc_item(prompt, item, hint_fr, hint_en)


def fr_g6_ponctuer_texte_gen(level='medium'):
    """FR-PUNC-006 — Ponctuer un court texte."""
    item = random.choice(_pool(_data()['ponctuer_texte'], level))
    prompt = 'Choisis le court texte correctement **ponctué**.'
    hint_fr = ('Repère où finit chaque phrase (. ? !) et vérifie la majuscule qui suit. Vérifie aussi les virgules, '
               'le deux-points et les guillemets « » qui encadrent les paroles.')
    hint_en = ('Find where each sentence ends (. ? !) and check the capital letter that follows. Also check the commas, '
               'the colon and the « » quotation marks around spoken words.')
    return _mc_item(prompt, item, hint_fr, hint_en)
