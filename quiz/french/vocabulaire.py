"""
Deterministic French vocabulary (Vocabulaire) generators (Grades 3-6, PFEQ).
"""
import random

from .kit import fr_mc, fr_order
from .variant import filter_variant, load_data


def _data():
    return load_data('vocabulaire.json')


def fr_g3_mot_definition_gen(level='medium'):
    """FR-VOC-001 — Associer un mot à sa définition."""
    item = random.choice(filter_variant(_data()['definitions']))
    prompt = f'Quelle est la définition de **{item["word"]}**?'
    hint_fr = 'Lis bien chaque définition et élimine celles qui décrivent un autre objet ou lieu.'
    hint_en = 'Read each definition carefully and rule out meanings that describe something else.'
    expl_fr = f'**{item["word"]}** : {item["def"]}'
    expl_en = f'**{item["word"]}**: {item["def"]}'
    return fr_mc(prompt, item['def'],
                 [(w, 'voc_meaning', expl_fr, expl_en) for w in item['wrong']],
                 hint_fr, hint_en, expl_fr, expl_en)


def fr_g3_synonymes_gen(level='medium'):
    """FR-VOC-002 — Identifier un synonyme."""
    item = random.choice(filter_variant(_data()['synonymes']))
    prompt = f'Quel mot est un **synonyme** de **{item["word"]}**?'
    hint_fr = 'Un synonyme est un mot qui a un sens très proche (de la même classe de mots).'
    hint_en = 'A synonym is a word with a very similar meaning.'
    expl_fr = f'« {item["syn"]} » a le même sens que « {item["word"]} ».'
    expl_en = f'"{item["syn"]}" means the same as "{item["word"]}".'
    return fr_mc(prompt, item['syn'],
                 [(w, 'voc_meaning', expl_fr, expl_en) for w in item['wrong']],
                 hint_fr, hint_en, expl_fr, expl_en)


def fr_g3_antonymes_gen(level='medium'):
    """FR-VOC-003 — Identifier un antonyme (contraire)."""
    item = random.choice(filter_variant(_data()['antonymes']))
    prompt = f'Quel mot est l’**antonyme** (le contraire) de **{item["word"]}**?'
    hint_fr = 'Un antonyme est un mot qui veut dire le contraire.'
    hint_en = 'An antonym is a word with the opposite meaning.'
    expl_fr = f'Le contraire de « {item["word"]} » est **{item["ant"]}**.'
    expl_en = f'The opposite of "{item["word"]}" is **{item["ant"]}**.'
    return fr_mc(prompt, item['ant'],
                 [(w, 'voc_meaning', expl_fr, expl_en) for w in item['wrong']],
                 hint_fr, hint_en, expl_fr, expl_en)


def fr_g3_ordre_alphabetique_gen(level='medium'):
    """FR-VOC-011 — Classer des mots en ordre alphabétique (dictionnaire)."""
    sets = _data()['alpha_sets']
    pool = sets[:4] if level == 'easy' else sets[3:]
    ordered = random.choice(pool)
    prompt = 'Place ces mots en **ordre alphabétique** (comme dans le dictionnaire).'
    hint_fr = 'Compare la première lettre; si elle est identique, compare la deuxième, puis la troisième.'
    hint_en = 'Compare the first letter; if tied, compare the second, then third letter.'
    expl_fr = f'Ordre alphabétique : **{" → ".join(ordered)}**.'
    expl_en = f'Alphabetical order: **{" → ".join(ordered)}**.'
    return fr_order(prompt, ordered, hint_fr, hint_en, expl_fr, expl_en)


def fr_g4_familles_mots_gen(level='medium'):
    """FR-VOC-005 — Reconnaître les familles de mots (repérer l’intrus)."""
    item = random.choice(_data()['familles'])
    prompt = f'Parmi ces mots, lequel est l’**intrus** (il ne fait PAS partie de la famille de **{item["root"]}**)?'
    hint_fr = f'Tous les mots de la famille de « {item["root"]} » partagent le même radical ET un lien de sens.'
    hint_en = f'Words in the "{item["root"]}" family share both the root and related meaning.'
    expl_fr = f'« **{item["intruder"]}** » n’a pas de lien de sens avec « {item["root"]} » (contrairement à {", ".join(item["family"])}).'
    expl_en = f'"**{item["intruder"]}**" is unrelated in meaning to "{item["root"]}".'
    return fr_mc(prompt, item['intruder'],
                 [(w, 'voc_meaning', f'« {w} » appartient bien à la famille de « {item["root"]} ».', f'"{w}" belongs to the "{item["root"]}" family.')
                  for w in item['family']],
                 hint_fr, hint_en, expl_fr, expl_en)


def fr_g4_prefixes_gen(level='medium'):
    """FR-VOC-006 — Comprendre le sens d’un préfixe."""
    item = random.choice(_data()['prefixes'])
    prompt = f'Dans le mot **{item["word"]}** (préfixe **{item["prefix"]}**), que signifie ce mot?'
    hint_fr = f'Le préfixe « {item["prefix"]} » placé au début du mot en modifie le sens.'
    hint_en = f'The prefix "{item["prefix"]}" at the start of the word changes its meaning.'
    expl_fr = f'Avec le préfixe « {item["prefix"]} », « {item["word"]} » signifie : **{item["meaning"]}**.'
    expl_en = f'With prefix "{item["prefix"]}", "{item["word"]}" means: **{item["meaning"]}**.'
    return fr_mc(prompt, item['meaning'],
                 [(w, 'voc_meaning', expl_fr, expl_en) for w in item['wrong']],
                 hint_fr, hint_en, expl_fr, expl_en)


def fr_g4_suffixes_gen(level='medium'):
    """FR-VOC-007 — Comprendre le sens d’un suffixe."""
    item = random.choice(_data()['suffixes'])
    prompt = f'Dans le mot **{item["word"]}** (suffixe **{item["suffix"]}** ajouté à « {item["base"]} »), que signifie ce mot?'
    hint_fr = f'Observe ce que le suffixe « {item["suffix"]} » ajoute comme sens au mot de base « {item["base"]} ».'
    hint_en = f'Notice how the suffix "{item["suffix"]}" modifies the base word "{item["base"]}".'
    expl_fr = f'Le suffixe « {item["suffix"]} » indique ici : **{item["meaning"]}**.'
    expl_en = f'The suffix "{item["suffix"]}" here means: **{item["meaning"]}**.'
    return fr_mc(prompt, item['meaning'],
                 [(w, 'voc_meaning', expl_fr, expl_en) for w in item['wrong']],
                 hint_fr, hint_en, expl_fr, expl_en)


def fr_g5_polysemie_gen(level='medium'):
    """FR-VOC-008 — Comprendre un mot polysémique en contexte."""
    item = random.choice(filter_variant(_data()['polysemie']))
    prompt = f'Dans la phrase : « {item["sentence"]} », que signifie le mot **{item["word"]}**?'
    hint_fr = 'Un même mot peut avoir plusieurs sens : relis les mots autour pour choisir le bon sens.'
    hint_en = 'The same word can have several meanings — use the sentence context to pick the right one.'
    expl_fr = f'Dans ce contexte, « {item["word"]} » signifie : **{item["meaning"]}**.'
    expl_en = f'In this context, "{item["word"]}" means: **{item["meaning"]}**.'
    return fr_mc(prompt, item['meaning'],
                 [(w, 'voc_meaning', expl_fr, expl_en) for w in item['wrong']],
                 hint_fr, hint_en, expl_fr, expl_en)


def fr_g5_mot_precis_gen(level='medium'):
    """FR-VOC-010/012 — Choisir un mot précis en contexte."""
    item = random.choice(_data()['mot_precis'])
    hint_fr = 'Remplace l’expression vague par le verbe qui exprime exactement l’action décrite.'
    hint_en = 'Pick the verb that expresses the action most precisely.'
    return fr_mc(item['sentence'], item['correct'],
                 [(w, 'voc_meaning', item['expl_fr'], item['expl_en']) for w in item['wrong']],
                 hint_fr, hint_en, item['expl_fr'], item['expl_en'])


def fr_g6_sens_propre_figure_gen(level='medium'):
    """FR-VOC-009 — Distinguer le sens propre et le sens figuré."""
    item = random.choice(_data()['sens_propre_figure'])
    wrong = 'Sens figuré' if item['ans'] == 'Sens propre' else 'Sens propre'
    prompt = f'Dans « {item["sentence"]} », l’expression est-elle employée au **sens propre** ou au **sens figuré**?'
    hint_fr = 'Le sens propre correspond au sens réel et concret; le sens figuré est une image.'
    hint_en = 'Sens propre = literal meaning; sens figuré = figurative / idiomatic meaning.'
    return fr_mc(prompt, item['ans'], [(wrong, 'voc_meaning', item['expl_fr'], item['expl_en'])],
                 hint_fr, hint_en, item['expl_fr'], item['expl_en'])
