"""
Deterministic French vocabulary (Vocabulaire) generators (Grades 3-6, PFEQ).

Bank items may carry a ``level`` tag ('easy' | 'medium' | 'hard' or a list);
untagged items serve every level.
"""
import random
import unicodedata

from .kit import fr_mc, fr_order
from .variant import filter_variant, load_data

_LEVELS = ('easy', 'medium', 'hard')


_ORDINALS = {1: '1re', 2: '2e', 3: '3e', 4: '4e', 5: '5e', 6: '6e'}


def _plain(word):
    return ''.join(c for c in unicodedata.normalize('NFD', word) if not unicodedata.combining(c)).lower()


def _de(word):
    """« de « X » » with elision before a vowel or mute h: « d’« ouvrir » »."""
    return f'd’« {word} »' if _plain(word)[:1] in tuple('aeiouyh') else f'de « {word} »'


def _data():
    return load_data('vocabulaire.json')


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


def fr_g3_mot_definition_gen(level='medium'):
    """FR-VOC-001 — Associer un mot à sa définition."""
    item = random.choice(_pool(_data()['definitions'], level))
    prompt = f'Que veut dire **{item["word"]}**?'
    hint_fr = 'Lis bien chaque définition et élimine celles qui décrivent autre chose.'
    hint_en = 'Read each definition carefully and rule out the ones that describe something else.'
    expl_fr = f'**{item["word"]}** : {item["def"]}'
    expl_en = f'**{item["word"]}**: {item["def_en"]}'
    return fr_mc(prompt, item['def'],
                 [(w, 'voc_meaning', expl_fr, expl_en) for w in item['wrong']],
                 hint_fr, hint_en, expl_fr, expl_en)


def fr_g3_synonymes_gen(level='medium'):
    """FR-VOC-002 — Identifier un synonyme."""
    item = random.choice(_pool(_data()['synonymes'], level))
    w = item['word']
    prompt = f'Quel mot est un **synonyme** {_de(w).replace(w, f"**{w}**")}?'
    hint_fr = 'Un synonyme est un mot de la même classe qui a un sens très proche. Essaie-le à la place de l’autre dans une phrase.'
    hint_en = 'A synonym is a word of the same class with a very similar meaning. Try swapping it into a sentence.'
    expl_fr = f'« {item["syn"]} » a un sens très proche {_de(item["word"])} : ce sont des synonymes.'
    expl_en = f'"{item["syn"]}" has a very similar meaning to "{item["word"]}" ({item["gloss_en"]}): they are synonyms.'
    return fr_mc(prompt, item['syn'],
                 [(w, 'voc_meaning', expl_fr, expl_en) for w in item['wrong']],
                 hint_fr, hint_en, expl_fr, expl_en)


def fr_g3_antonymes_gen(level='medium'):
    """FR-VOC-003 — Identifier un antonyme (contraire)."""
    item = random.choice(_pool(_data()['antonymes'], level))
    w = item['word']
    prompt = f'Quel mot est l’**antonyme** (le contraire) {_de(w).replace(w, f"**{w}**")}?'
    hint_fr = 'Un antonyme est un mot de la même classe qui veut dire le contraire.'
    hint_en = 'An antonym is a word of the same class with the opposite meaning.'
    expl_fr = f'Le contraire {_de(item["word"])} est **{item["ant"]}**.'
    expl_en = f'The opposite of "{item["word"]}" ({item["gloss_en"]}) is **{item["ant"]}**.'
    return fr_mc(prompt, item['ant'],
                 [(w, 'voc_meaning', expl_fr, expl_en) for w in item['wrong']],
                 hint_fr, hint_en, expl_fr, expl_en)


def fr_g3_ordre_alphabetique_gen(level='medium'):
    """FR-VOC-011 — Classer des mots en ordre alphabétique (dictionnaire)."""
    lv = level if level in _LEVELS else 'medium'
    ordered = random.choice(_data()['alpha_sets'][lv])
    prompt = 'Place ces mots en **ordre alphabétique** (comme dans le dictionnaire).'
    hint_fr = ('Compare la première lettre de chaque mot. Si elle est pareille, compare la deuxième, '
               'puis la suivante, et ainsi de suite jusqu’à trouver une lettre différente.')
    hint_en = ('Compare the first letter of each word. If it is the same, compare the second, '
               'then the next one, and so on until you find a different letter.')
    if any(_plain(w) != w.lower() for w in ordered):
        hint_fr += ' Les accents ne changent pas l’ordre.'
        hint_en += ' Accents do not change the order.'
    why_fr, why_en = [], []
    for a, b in zip(ordered, ordered[1:]):
        pa, pb = _plain(a), _plain(b)
        i = next((k for k in range(min(len(pa), len(pb))) if pa[k] != pb[k]), None)
        if i is None:   # one word is the start of the other: the shorter one comes first
            why_fr.append(f'« {a} » avant « {b} » : le mot le plus court vient d’abord')
            why_en.append(f'« {a} » before « {b} »: the shorter word comes first')
        else:
            why_fr.append(f'« {a} » avant « {b} » : à la {_ORDINALS.get(i + 1, f"{i + 1}e")} lettre, {pa[i]} vient avant {pb[i]}')
            why_en.append(f'« {a} » before « {b} »: at letter {i + 1}, {pa[i]} comes before {pb[i]}')
    expl_fr = f'Ordre alphabétique : **{" → ".join(ordered)}**. ' + '; '.join(why_fr) + '.'
    expl_en = f'Alphabetical order: **{" → ".join(ordered)}**. ' + '; '.join(why_en) + '.'
    return fr_order(prompt, ordered, hint_fr, hint_en, expl_fr, expl_en)


def fr_g4_familles_mots_gen(level='medium'):
    """FR-VOC-005 — Reconnaître les familles de mots (repérer l’intrus)."""
    item = random.choice(_pool(_data()['familles'], level))
    root, intr = item['root'], item['intruder']
    prompt = f'Parmi ces mots, lequel est l’**intrus** (il ne fait PAS partie de la famille de « **{root}** »)?'
    hint_fr = f'Les mots de la famille de « {root} » ont le même radical ET un lien de sens avec « {root} ».'
    hint_en = f'Words in the "{root}" family share the same root AND are related in meaning to "{root}".'
    others = ', '.join(f'« {w} »' for w in item['family'])
    expl_fr = f'« **{intr}** » {item["why_fr"]} Par contre, {others} font partie de la famille de « {root} ».'
    expl_en = f'"**{intr}**" {item["why_en"]} The other words belong to the "{root}" family.'
    return fr_mc(prompt, intr,
                 [(w, 'voc_meaning', f'« {w} » fait bien partie de la famille de « {root} ».',
                   f'"{w}" does belong to the "{root}" family.')
                  for w in item['family']],
                 hint_fr, hint_en, expl_fr, expl_en)


def fr_g4_prefixes_gen(level='medium'):
    """FR-VOC-006 — Comprendre le sens d’un préfixe."""
    item = random.choice(_pool(_data()['prefixes'], level))
    prompt = f'Le mot **{item["word"]}** commence par le préfixe **{item["prefix"]}**. Que signifie ce mot?'
    hint_fr = f'Cache le préfixe « {item["prefix"]} » : quel mot reste-t-il? Demande-toi ensuite ce que le préfixe ajoute au sens.'
    hint_en = f'Cover the prefix "{item["prefix"]}": what word is left? Then ask what the prefix adds to the meaning.'
    expl_fr = f'Le préfixe « {item["prefix"]} » veut dire « {item["prefix_sense_fr"]} » : « {item["word"]} » signifie **{item["meaning"]}**.'
    expl_en = f'The prefix "{item["prefix"]}" means "{item["prefix_sense_en"]}": "{item["word"]}" means {item["meaning_en"]}.'
    return fr_mc(prompt, item['meaning'],
                 [(w, 'voc_meaning', expl_fr, expl_en) for w in item['wrong']],
                 hint_fr, hint_en, expl_fr, expl_en)


def fr_g4_suffixes_gen(level='medium'):
    """FR-VOC-007 — Comprendre le sens d’un suffixe."""
    item = random.choice(_pool(_data()['suffixes'], level))
    prompt = (f'Le mot **{item["word"]}** est formé à partir de « {item["base"]} » et du suffixe '
              f'**{item["suffix"]}**. Que signifie ce mot?')
    hint_fr = f'Observe ce que le suffixe « {item["suffix"]} » ajoute au sens de « {item["base"]} ».'
    hint_en = f'Notice what the suffix "{item["suffix"]}" adds to the meaning of "{item["base"]}".'
    expl_fr = f'Ici, le suffixe « {item["suffix"]} » {item["suffix_sense_fr"]} : « {item["word"]} » signifie **{item["meaning"]}**.'
    expl_en = f'Here the suffix "{item["suffix"]}" {item["suffix_sense_en"]}: "{item["word"]}" means {item["meaning_en"]}.'
    return fr_mc(prompt, item['meaning'],
                 [(w, 'voc_meaning', expl_fr, expl_en) for w in item['wrong']],
                 hint_fr, hint_en, expl_fr, expl_en)


def fr_g5_polysemie_gen(level='medium'):
    """FR-VOC-008 — Comprendre un mot polysémique en contexte."""
    item = random.choice(_pool(_data()['polysemie'], level))
    prompt = f'Dans la phrase « {item["sentence"]} », que signifie le mot **{item["word"]}**?'
    hint_fr = 'Un même mot peut avoir plusieurs sens : relis les mots autour pour choisir le bon sens.'
    hint_en = 'The same word can have several meanings: use the words around it to pick the right one.'
    expl_fr = f'Dans cette phrase, « {item["word"]} » signifie : **{item["meaning"]}**'
    expl_en = f'In this sentence, "{item["word"]}" means: {item["meaning_en"]}'
    return fr_mc(prompt, item['meaning'],
                 [(w, 'voc_meaning', expl_fr, expl_en) for w in item['wrong']],
                 hint_fr, hint_en, expl_fr, expl_en)


def fr_g5_mot_precis_gen(level='medium'):
    """FR-VOC-010/012 — Choisir un mot précis en contexte."""
    item = random.choice(_pool(_data()['mot_precis'], level))
    if ' ' in item['vague']:   # a group of words, not a single verb
        prompt = (f'Lis la phrase : « {item["sentence"]} » Quel verbe peut remplacer à lui seul les mots '
                  f'**{item["vague"]}**, sans changer le sens de la phrase?')
        hint_fr = ('Remplace les mots en gras par chaque choix et relis la phrase : '
                   'un seul verbe doit dire la même chose que tout le groupe de mots.')
        hint_en = ('Swap each choice in for the bold words and reread: '
                   'one single verb must say the same thing as the whole group of words.')
    else:
        prompt = (f'Lis la phrase : « {item["sentence"]} » Quel verbe plus **précis** peut remplacer '
                  f'**{item["vague"]}**, sans changer le sens de la phrase?')
        hint_fr = ('Remplace le verbe en gras par chaque choix et relis la phrase. '
                   'Cherche les mots de la phrase qui t’aident : le sens doit rester le même, mais plus précis.')
        hint_en = ('Swap each choice in for the bold verb and reread. '
                   'Look for the words in the sentence that help you: the meaning must stay the same, only more precise.')
    return fr_mc(prompt, item['correct'],
                 [(w, 'voc_meaning', item['expl_fr'], item['expl_en']) for w in item['wrong']],
                 hint_fr, hint_en, item['expl_fr'], item['expl_en'])


def fr_g6_sens_propre_figure_gen(level='medium'):
    """FR-VOC-009 — Distinguer le sens propre et le sens figuré."""
    item = random.choice(_pool(_data()['sens_propre_figure'], level))
    wrong = 'Sens figuré' if item['ans'] == 'Sens propre' else 'Sens propre'
    prompt = (f'Dans la phrase « {item["sentence"]} », ce qui est écrit en gras est-il employé '
              'au **sens propre** ou au **sens figuré**?')
    hint_fr = 'Le sens propre est le sens réel et concret des mots. Le sens figuré crée une image : il ne faut pas le prendre au pied de la lettre.'
    hint_en = 'Sens propre is the real, literal meaning of the words. Sens figuré creates an image and must not be taken literally.'
    return fr_mc(prompt, item['ans'], [(wrong, 'voc_meaning', item['expl_fr'], item['expl_en'])],
                 hint_fr, hint_en, item['expl_fr'], item['expl_en'])
