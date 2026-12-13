"""
Deterministic French punctuation (Ponctuation) generators (Grades 3-6, PFEQ, OQLF).

Bank items may carry a ``level`` tag ('easy' | 'medium' | 'hard' or a list);
untagged items serve every level. An item may also carry a ``hint`` key naming a
targeted hint (see _ITEM_HINTS) when the generic hint of the skill does not cover it.

Each wrong choice is compared with the right one, token by token, to name the real
error (missing or extra punctuation, wrong end mark, capital letter) and to give a
feedback that points to the exact place in THIS sentence.
"""
import random
import re

from .kit import fr_mc, fr_typed
from .variant import filter_variant, load_data

_LEVELS = ('easy', 'medium', 'hard')

_TOKEN_RE = re.compile(r"\w[\w’'-]*|[^\w\s]")
_END_MARKS = {'.', '?', '!'}
_SIGN_FR = {',': 'virgule', '.': 'point', '?': 'point d’interrogation', '!': 'point d’exclamation',
            ':': 'deux-points', '«': 'guillemet ouvrant', '»': 'guillemet fermant', ';': 'point-virgule'}
_SIGN_ART_FR = {',': 'la virgule', '.': 'le point', '?': 'le point d’interrogation', '!': 'le point d’exclamation',
                ':': 'le deux-points', '«': 'le guillemet ouvrant', '»': 'le guillemet fermant', ';': 'le point-virgule'}
_SIGN_EN = {',': 'comma', '.': 'period', '?': 'question mark', '!': 'exclamation mark',
            ':': 'colon', '«': 'opening quotation mark', '»': 'closing quotation mark', ';': 'semicolon'}

# Targeted hints for items whose difficulty the generic hint does not cover.
_ITEM_HINTS = {
    'lieu': ('Dans un nom de lieu formé d’un mot comme rue, lac, fleuve ou golfe suivi d’un nom, '
             'demande-toi lequel des deux mots est le vrai nom propre.',
             'In a place name made of a word like rue, lac, fleuve or golfe followed by a name, '
             'ask yourself which of the two words is the real proper noun.'),
    'gentile': ('Un mot comme « québécois » prend une majuscule seulement s’il désigne des personnes. '
                'Dans cette phrase, désigne-t-il des personnes ou décrit-il un nom?',
                'A word like "québécois" is capitalized only when it names people. '
                'In this sentence, does it name people or describe a noun?'),
}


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


def _is_word(tok):
    return bool(re.match(r'\w', tok))


def _slots(text):
    """Words of the text, each with the signs that follow it: [(word, [signs])]; leading signs under ''."""
    out = [('', [])]
    for tok in _TOKEN_RE.findall(text):
        if _is_word(tok):
            out.append((tok, []))
        else:
            out[-1][1].append(tok)
    return out


def _case_msg(good, bad):
    if good[0].isupper() and bad[0].islower():
        return ('orth_capital', f'« {good} » prend une majuscule.', f'"{good}" needs a capital letter.')
    if good[0].islower() and bad[0].isupper():
        return ('orth_capital', f'« {good} » s’écrit avec une minuscule.', f'"{good}" is written in lowercase.')
    return ('orth_capital', f'Il faut écrire « {good} ».', f'It should be "{good}".')


def _diff(correct, wrong):
    """Errors of `wrong` compared with `correct`: list of (code, fr, en), in reading order.

    Both versions have the same words (only capitals and signs change), so they are compared
    word by word, with the signs that follow each word.
    """
    sa, sb = _slots(correct), _slots(wrong)
    if [w.lower() for w, _ in sa] != [w.lower() for w, _ in sb]:
        return []
    out = []
    for i, ((wa, pa), (wb, pb)) in enumerate(zip(sa, sb)):
        if wa != wb:
            out.append(_case_msg(wa, wb))
        if pa == pb:
            continue
        nxt = sa[i + 1][0] if i + 1 < len(sa) else ''
        ends_a = [t for t in pa if t in _END_MARKS]
        ends_b = [t for t in pb if t in _END_MARKS]
        if ends_a and ends_b and ends_a != ends_b:
            out.append(('punc_end_mark',
                        f'Après « {wa} », il faut un {_SIGN_FR[ends_a[0]]}, pas un {_SIGN_FR[ends_b[0]]}.',
                        f'After "{wa}", use a {_SIGN_EN[ends_a[0]]}, not a {_SIGN_EN[ends_b[0]]}.'))
            pa = [t for t in pa if t not in _END_MARKS]
            pb = [t for t in pb if t not in _END_MARKS]
        missing, extra = list(pa), []
        for t in pb:
            if t in missing:
                missing.remove(t)
            else:
                extra.append(t)
        for t in missing:
            out.append(('punc_missing', f'Il manque {_SIGN_ART_FR.get(t, t)} après « {wa} ».',
                        f'The {_SIGN_EN.get(t, t)} after "{wa}" is missing.'))
        for t in extra:
            if t == ',' and nxt == 'et':
                out.append(('punc_extra', 'Pas de virgule devant le « et » qui relie le dernier élément.',
                            'No comma before the "et" that joins the last item.'))
            else:
                out.append(('punc_extra', f'Pas de {_SIGN_FR.get(t, t)} entre « {wa} » et « {nxt} ».',
                            f'No {_SIGN_EN.get(t, t)} between "{wa}" and "{nxt}".'))
    return out


_PRIORITY = ('punc_end_mark', 'punc_missing', 'punc_extra', 'orth_capital')


def _wrong_choice(correct, wrong):
    """(label, error_type, feedback_fr, feedback_en) for one wrong sentence."""
    errs = _diff(correct, wrong)
    if not errs:
        return (wrong, 'punc_missing', 'Compare bien la ponctuation avec la règle.', 'Check the punctuation against the rule.')
    counts = {c: sum(1 for e in errs if e[0] == c) for c in _PRIORITY}
    if counts['punc_missing'] and counts['punc_extra'] and not counts['punc_end_mark']:
        code = 'punc_extra'          # a comma moved to the wrong place: « mal placée »
    else:
        code = max(_PRIORITY, key=lambda c: (counts[c], -_PRIORITY.index(c)))
    fr = ' '.join(dict.fromkeys(e[1] for e in errs[:3]))
    en = ' '.join(dict.fromkeys(e[2] for e in errs[:3]))
    return (wrong, code, fr, en)


def _mc_item(prompt, item, hint_fr, hint_en):
    if item.get('hint') in _ITEM_HINTS:
        hint_fr, hint_en = _ITEM_HINTS[item['hint']]
    return fr_mc(prompt, item['correct'],
                 [_wrong_choice(item['correct'], w) for w in item['wrong']],
                 hint_fr, hint_en, item['expl_fr'], item['expl_en'])


def fr_g3_majuscule_gen(level='medium'):
    """FR-PUNC-001 — Utiliser la majuscule (début de phrase et noms propres)."""
    item = random.choice(_pool(_data()['majuscule'], level))
    prompt = 'Choisis la phrase où les **majuscules** sont bien placées.'
    hint_fr = ('Majuscule au premier mot de la phrase et aux noms propres (prénoms, noms d’animaux, de villes, '
               'de pays, de régions…). Les noms communs, les jours et les mois s’écrivent en minuscules.')
    hint_en = ('Capitalize the first word of the sentence and proper nouns (first names, pet names, cities, '
               'countries, regions…). Common nouns, days and months are lowercase in French.')
    return _mc_item(prompt, item, hint_fr, hint_en)


def fr_g3_points_fin_phrase_gen(level='medium'):
    """FR-PUNC-002/003/004 — Choisir le point (., ?, !)."""
    item = random.choice(_pool(_data()['points_fin'], level))
    sentence = item['sentence']
    if level == 'hard':
        # Same hint for every hard item (direct, indirect or exclamative), so it never gives the answer away.
        hint_fr = ('Lis toute la phrase. Pose-t-elle vraiment une question à quelqu’un, donne-t-elle une information '
                   'ou exprime-t-elle une émotion forte? Attention : un mot comme « où » ou « pourquoi » ne suffit pas '
                   'à faire une question.')
        hint_en = ('Read the whole sentence. Does it really ask someone a question, give information, or express a '
                   'strong feeling? Careful: a word like "où" or "pourquoi" is not enough to make a question.')
        prompt = f'Lis la phrase « {sentence} » et écris le signe (. ou ? ou !) qui la termine.'
        return fr_typed(prompt, [item['answer']], hint_fr, hint_en,
                        item['expl_fr'], item['expl_en'], answer_type='french_punct')
    hint_fr = ('Point (.) pour donner une information, point d’interrogation (?) pour poser une question, '
               'point d’exclamation (!) pour exprimer une émotion forte.')
    hint_en = ('Period (.) to give information, question mark (?) to ask a question, '
               'exclamation mark (!) to express a strong feeling.')
    prompt = f'Lis la phrase « {sentence} » et choisis le signe qui la termine.'
    distractors = [(p, 'punc_end_mark', item['expl_fr'], item['expl_en']) for p in ('.', '?', '!') if p != item['answer']]
    return fr_mc(prompt, item['answer'], distractors, hint_fr, hint_en, item['expl_fr'], item['expl_en'])


def fr_g4_virgule_enumeration_gen(level='medium'):
    """FR-PUNC-005 — Utiliser la virgule dans une énumération."""
    item = random.choice(_pool(_data()['virgule_enum'], level))
    prompt = 'Choisis la phrase où les **virgules de l’énumération** sont bien placées.'
    hint_fr = ('Dans une énumération, on sépare les éléments par des virgules. Devant le « et » qui relie '
               'le dernier élément, on ne met pas de virgule. On ne met pas non plus de virgule entre le sujet et '
               'le verbe, ni entre le verbe et la liste qui le suit.')
    hint_en = ('In a list, separate the items with commas. No comma before the "et" that joins the last item, '
               'between the subject and the verb, or between the verb and the list that follows it.')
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


def _text_hint(text):
    """A hint built from what is really in the text (never from the answer's details)."""
    fr = ['Repère où finit chaque phrase et choisis son signe (. ? !), puis vérifie la majuscule qui suit.']
    en = ['Find where each sentence ends and choose its mark (. ? !), then check the capital letter that follows.']
    if '«' in text:
        fr.append('Vérifie aussi comment on présente des paroles rapportées.')
        en.append('Also check how quoted words are introduced and enclosed.')
    elif ':' in text:
        fr.append('Vérifie aussi le signe qui annonce une liste.')
        en.append('Also check the sign that introduces a list.')
    if re.search(r', [^,.?!]+ et ', text):
        fr.append('S’il y a une énumération, vérifie ses virgules.')
        en.append('If there is a list, check its commas.')
    return ' '.join(fr), ' '.join(en)


def fr_g6_ponctuer_texte_gen(level='medium'):
    """FR-PUNC-006 — Ponctuer un court texte."""
    item = random.choice(_pool(_data()['ponctuer_texte'], level))
    prompt = 'Choisis le court texte correctement **ponctué**.'
    hint_fr, hint_en = _text_hint(item['correct'])
    return _mc_item(prompt, item, hint_fr, hint_en)
