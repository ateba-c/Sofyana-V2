"""
Deterministic French spelling (Orthographe) generators (Grades 3-6, PFEQ).

Every typed item uses accent-preserving answer_type='french_word' or 'french_strict'.
Homophones are always presented in disambiguating Québec French grammatical context.
Prompts say « Choisis » for multiple choice and « Écris » for typed items.
"""
import random

from .kit import fr_mc, fr_tokens, fr_typed
from .variant import filter_variant, load_data


def _bank(key):
    return filter_variant(load_data('orthographe.json')[key])


def _by_level(items, wanted):
    pool = [x for x in items if x.get('level', 1) in wanted]
    return pool or items


def fr_g3_accents_gen(level='medium'):
    """FR-ORTH-005 — Utiliser les accents (é, è, ê)."""
    items = _bank('accents')
    hint_fr = 'Prononce le mot lentement : é sonne fermé (comme dans « bébé »), è sonne ouvert (comme dans « père »), ê rappelle souvent un ancien s (bête → bestiole).'
    hint_en = 'Say the word slowly: é is closed (as in "bébé"), è is open (as in "père"), ê often replaces an old s (bête → bestiole).'
    if level == 'easy':
        item = random.choice(items)
    else:
        typed = [x for x in items if not x.get('mc_only')]
        item = random.choice(_by_level(typed, {1} if level == 'medium' else {2}))
    if level == 'easy' or item.get('mc_only'):
        prompt = (f'Choisis la bonne orthographe : **{item["stem"]}** ({item["clue"]}).' if item['stem']
                  else f'Choisis la bonne orthographe du mot qui désigne {item["clue"]}.')
        return fr_mc(prompt, item['word'],
                     [(w, 'orth_accent', item['rule_fr'], item['rule_en']) for w in item['wrong']],
                     hint_fr, hint_en, item['rule_fr'], item['rule_en'])
    prompt = f'Écris le mot complet avec le bon accent : **{item["stem"]}** ({item["clue"]}).'
    return fr_typed(prompt, [item['word']], hint_fr, hint_en,
                    item['rule_fr'], item['rule_en'], answer_type='french_word')


def fr_g3_cedille_trema_gen(level='medium'):
    """FR-ORTH-006/007 — Utiliser la cédille (ç) et le tréma (ë, ï)."""
    item = random.choice(_bank('cedille_trema'))
    hint_fr = ('La cédille (ç) se place sous le c devant a, o, u pour faire le son [s].' if item['kind'] == 'cedille'
               else 'Le tréma (ë, ï) indique qu’il faut prononcer les deux voyelles séparément.')
    hint_en = ('Put a cedilla under c (ç) before a, o, u for the [s] sound.' if item['kind'] == 'cedille'
               else 'A diaeresis (ë, ï) tells you to pronounce both vowels separately.')
    if level == 'easy':
        prompt = f'Choisis la bonne orthographe : **{item["stem"]}** ({item["clue"]}).'
        return fr_mc(prompt, item['word'],
                     [(w, 'orth_grapheme', item['rule_fr'], item['rule_en']) for w in item['wrong']],
                     hint_fr, hint_en, item['rule_fr'], item['rule_en'])
    prompt = f'Écris le mot complet : **{item["stem"]}** ({item["clue"]}).'
    return fr_typed(prompt, [item['word']], hint_fr, hint_en,
                    item['rule_fr'], item['rule_en'], answer_type='french_word')


def fr_g3_lettres_muettes_gen(level='medium'):
    """FR-ORTH-008/011 — Repérer les lettres muettes grâce aux familles de mots."""
    item = random.choice(_bank('lettres_muettes'))
    hint_fr = f'Pense au mot de la même famille « {item["family"]} » : quelle consonne entends-tu à la fin?'
    hint_en = f'Think of the related word "{item["family"]}": which consonant do you hear at the end?'
    expl_fr = (f'Dans « {item["family"]} », on entend la lettre « {item["silent"]} » : '
               f'elle est muette à la fin de **{item["word"]}**.')
    expl_en = (f'In "{item["family"]}", you hear the letter "{item["silent"]}": '
               f'it is silent at the end of **{item["word"]}**.')
    if level == 'easy':
        prompt = f'Quelle est la bonne orthographe de **{item["stem"]}**? Indice : « {item["family"]} ».'
        return fr_mc(prompt, item['word'],
                     [(w, 'orth_silent_letter', expl_fr, expl_en) for w in item['wrong']],
                     hint_fr, hint_en, expl_fr, expl_en)
    if level == 'hard':   # the word family is only in the hint
        prompt = f'Écris le mot complet avec sa lettre muette finale : **{item["stem"]}** ({item["clue"]}).'
    else:
        prompt = f'Écris le mot complet avec sa lettre muette finale : **{item["stem"]}** (indice : « {item["family"]} »).'
    return fr_typed(prompt, [item['word']], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


def _homophone_gen(pairs_filter, level='medium'):
    items = [x for x in filter_variant(load_data('homophones.json')['items']) if x['pair'] in pairs_filter]
    item = random.choice(items)
    if level == 'hard':
        prompt = f'Écris le bon homophone : {item["sentence"]}'
        return fr_typed(prompt, [item['answer']], item['hint_fr'], item['hint_en'],
                        item['expl_fr'], item['expl_en'], answer_type='french_word')
    prompt = f'Complète avec le bon homophone : {item["sentence"]}'
    return fr_mc(prompt, item['answer'],
                 [(d, 'orth_homophone', item['expl_fr'], item['expl_en']) for d in item['distractors']],
                 item['hint_fr'], item['hint_en'], item['expl_fr'], item['expl_en'])


def fr_g4_homophones_a_et_gen(level='medium'):
    """FR-ORTH-014/015 — Distinguer a/à et et/est en contexte."""
    return _homophone_gen({'a_a', 'et_est'}, level)


def fr_g4_consonnes_doubles_gen(level='medium'):
    """FR-ORTH-009/010 — Écrire les consonnes doubles et régularités orthographiques."""
    items = _bank('consonnes_doubles')
    item = random.choice(_by_level(items, {1} if level == 'easy' else {1, 2} if level == 'medium' else {2}))
    wrong = item['wrong'][:2] if level == 'easy' else item['wrong']
    prompt = f'Choisis la bonne orthographe du mot : {item["clue"]}.'
    hint_fr = 'Observe bien les consonnes doubles : entre deux voyelles, il faut « ss » pour faire le son [s].'
    hint_en = 'Look carefully at double consonants: between two vowels, you need "ss" for the [s] sound.'
    return fr_mc(prompt, item['word'],
                 [(w, 'orth_grapheme', item['rule_fr'], item['rule_en']) for w in wrong],
                 hint_fr, hint_en, item['rule_fr'], item['rule_en'])


def fr_g5_homophones_son_on_gen(level='medium'):
    """FR-ORTH-016/017 — Distinguer son/sont et on/ont en contexte."""
    return _homophone_gen({'son_sont', 'on_ont'}, level)


def fr_g5_apostrophe_trait_union_gen(level='medium'):
    """FR-ORTH-012/013 — Écrire les mots avec apostrophe et trait d’union."""
    item = random.choice(_bank('apostrophe_trait_union'))
    hint_fr = 'Pense à l’élision devant une voyelle ou un h muet (l’, d’) et au trait d’union dans les mots composés et les nombres.'
    hint_en = 'Remember elision before a vowel or silent h (l’, d’) and hyphens in compound words and numbers.'
    if level == 'hard':
        return fr_typed(item['typed_prompt'], [item['correct']], hint_fr, hint_en,
                        item['rule_fr'], item['rule_en'], answer_type='french_word')
    wrong = item['wrong'][:2] if level == 'easy' else item['wrong']
    return fr_mc(item['mc_prompt'], item['correct'],
                 [(w, 'orth_grapheme', item['rule_fr'], item['rule_en']) for w in wrong],
                 hint_fr, hint_en, item['rule_fr'], item['rule_en'])


def fr_g6_homophones_avances_gen(level='medium'):
    """FR-ORTH-014..017+ — Homophones avancés en contexte (ou/où, ce/se, ces/ses, mais/mes, ça/sa)."""
    return _homophone_gen({'adv'}, level)


def fr_g6_reviser_orthographe_gen(level='medium'):
    """FR-ORTH-018 — Repérer une erreur d’orthographe ou d’accord dans une phrase (select_tokens)."""
    items = _bank('revision_errors')
    item = random.choice(_by_level(items, {1} if level == 'easy' else {1, 2} if level == 'medium' else {2}))
    tokens = [{'id': f't{i}', 'text': w} for i, w in enumerate(item['tokens'])]
    prompt = 'Touche le mot qui contient une erreur d’orthographe ou d’accord dans cette phrase.'
    hint_fr = 'Vérifie les accords dans le groupe du nom, l’accord du verbe avec son sujet, les participes passés, les homophones et les accents.'
    hint_en = 'Check agreement in the noun phrase, subject–verb agreement, past participles, homophones and accents.'
    expl_fr = f'{item["expl_fr"]} On corrige : **{item["fix"]}**.'
    expl_en = f'{item["expl_en"]} Correction: **{item["fix"]}**.'
    return fr_tokens(
        prompt, tokens, [f't{item["err_idx"]}'], hint_fr, hint_en,
        expl_fr, expl_en, multi=False,
        error_type=item['error_type'], intentional_error=True,
    )
