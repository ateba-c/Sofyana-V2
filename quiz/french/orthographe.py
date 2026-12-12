"""
Deterministic French spelling (Orthographe) generators (Grades 3-6, PFEQ).

Every typed item uses accent-preserving answer_type='french_word' or 'french_strict'.
Homophones are always presented in disambiguating Québec French grammatical context.
"""
import random

from .kit import fr_mc, fr_tokens, fr_typed
from .variant import filter_variant, load_data


def fr_g3_accents_gen(level='medium'):
    """FR-ORTH-005 — Utiliser les accents (é, è, ê)."""
    items = load_data('orthographe.json')['accents']
    item = random.choice(items)
    hint_fr = 'Prononce le mot lentement : é est fermé, è est ouvert, ê remplace souvent un ancien s.'
    hint_en = 'Say the word slowly: é (acute), è (grave), ê (circumflex).'
    if level == 'easy' or item.get('mc_only'):
        return fr_mc(
            item['prompt_fr'], item['word'],
            [(w, 'orth_accent', item['rule_fr'], item['rule_en']) for w in item['wrong']],
            hint_fr, hint_en, item['rule_fr'], item['rule_en'],
        )
    return fr_typed(item['prompt_fr'], [item['word']], hint_fr, hint_en,
                    item['rule_fr'], item['rule_en'], answer_type='french_word')


def fr_g3_cedille_trema_gen(level='medium'):
    """FR-ORTH-006/007 — Utiliser la cédille (ç) et le tréma (ë, ï)."""
    items = load_data('orthographe.json')['cedille_trema']
    item = random.choice(items)
    hint_fr = ('La cédille (ç) se place devant a, o, u pour faire le son [s].' if item['kind'] == 'cedille'
               else 'Le tréma (ë, ï) indique qu’il faut prononcer les deux voyelles séparément.')
    hint_en = ('Use cedilla ç before a, o, u for the [s] sound.' if item['kind'] == 'cedille'
               else 'Use diaeresis (ë, ï) so both vowels are pronounced separately.')
    if level == 'easy':
        return fr_mc(item['prompt_fr'], item['word'],
                     [(w, 'orth_grapheme', item['rule_fr'], item['rule_en']) for w in item['wrong']],
                     hint_fr, hint_en, item['rule_fr'], item['rule_en'])
    return fr_typed(item['prompt_fr'], [item['word']], hint_fr, hint_en,
                    item['rule_fr'], item['rule_en'], answer_type='french_word')


def fr_g3_lettres_muettes_gen(level='medium'):
    """FR-ORTH-008/011 — Repérer les lettres muettes grâce aux familles de mots."""
    items = load_data('orthographe.json')['lettres_muettes']
    item = random.choice(items)
    hint_fr = f'Pense au mot de la même famille « {item["family"]} » : quelle consonne entends-tu?'
    hint_en = f'Think of the related word "{item["family"]}": which consonant do you hear?'
    expl_fr = f'Dans « {item["family"]} », on entend la lettre « {item["silent"]} » → **{item["word"]}**.'
    expl_en = f'In "{item["family"]}", we hear "{item["silent"]}" → **{item["word"]}**.'
    if level == 'easy':
        return fr_mc(item['prompt_fr'], item['word'],
                     [(w, 'orth_silent_letter', expl_fr, expl_en) for w in item['wrong']],
                     hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(item['prompt_fr'], [item['word']], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


def _homophone_gen(pairs_filter, level='medium'):
    items = [x for x in filter_variant(load_data('homophones.json')['items']) if x['pair'] in pairs_filter]
    item = random.choice(items)
    prompt = f'Complète avec le bon homophone : {item["sentence"]}'
    if level == 'hard':
        return fr_typed(prompt, [item['answer']], item['hint_fr'], item['hint_en'],
                        item['expl_fr'], item['expl_en'], answer_type='french_word')
    return fr_mc(prompt, item['answer'],
                 [(d, 'orth_homophone', item['expl_fr'], item['expl_en']) for d in item['distractors']],
                 item['hint_fr'], item['hint_en'], item['expl_fr'], item['expl_en'])


def fr_g4_homophones_a_et_gen(level='medium'):
    """FR-ORTH-014/015 — Distinguer a/à et et/est en contexte."""
    return _homophone_gen({'a_a', 'et_est'}, level)


def fr_g4_consonnes_doubles_gen(level='medium'):
    """FR-ORTH-009/010 — Écrire les consonnes doubles et régularités orthographiques."""
    items = load_data('orthographe.json')['consonnes_doubles']
    item = random.choice(items)
    prompt = 'Choisis la bonne orthographe de ce mot fréquent.'
    hint_fr = 'Observe bien les consonnes doubles (entre deux voyelles, ss fait [s]).'
    hint_en = 'Watch double consonants carefully (between vowels, double ss makes [s]).'
    return fr_mc(prompt, item['word'],
                 [(w, 'orth_grapheme', item['rule_fr'], item['rule_en']) for w in item['wrong']],
                 hint_fr, hint_en, item['rule_fr'], item['rule_en'])


def fr_g5_homophones_son_on_gen(level='medium'):
    """FR-ORTH-016/017 — Distinguer son/sont et on/ont en contexte."""
    return _homophone_gen({'son_sont', 'on_ont'}, level)


def fr_g5_apostrophe_trait_union_gen(level='medium'):
    """FR-ORTH-012/013 — Écrire les mots avec apostrophe et trait d’union."""
    items = load_data('orthographe.json')['apostrophe_trait_union']
    item = random.choice(items)
    hint_fr = 'Pense à l’élision devant une voyelle (l’, d’) et au trait d’union dans les mots composés.'
    hint_en = 'Remember elision before a vowel (l’, d’) and hyphens in compound words/numbers.'
    if level == 'hard':
        return fr_typed(item['prompt_fr'], [item['correct']], hint_fr, hint_en,
                        item['rule_fr'], item['rule_en'], answer_type='french_word')
    return fr_mc(item['prompt_fr'], item['correct'],
                 [(w, 'orth_grapheme', item['rule_fr'], item['rule_en']) for w in item['wrong']],
                 hint_fr, hint_en, item['rule_fr'], item['rule_en'])


def fr_g6_homophones_avances_gen(level='medium'):
    """FR-ORTH-014..017+ — Homophones avancés en contexte (ou/où, ce/se, ces/ses, mais/mes, ça/sa)."""
    return _homophone_gen({'adv'}, level)


def fr_g6_reviser_orthographe_gen(level='medium'):
    """FR-ORTH-018 — Repérer une erreur d’orthographe ou d’accord dans une phrase (select_tokens)."""
    items = load_data('orthographe.json')['revision_errors']
    item = random.choice(items)
    tokens = [{'id': f't{i}', 'text': w} for i, w in enumerate(item['tokens'])]
    prompt = 'Touche le mot qui contient une erreur d’orthographe ou d’accord dans cette phrase.'
    hint_fr = 'Vérifie les accords dans le groupe du nom, l’accord du verbe, les homophones et les cédilles.'
    hint_en = 'Check noun phrase agreements, subject-verb agreement, homophones, and accents/cedillas.'
    return fr_tokens(
        prompt, tokens, [f't{item["err_idx"]}'], hint_fr, hint_en,
        item['expl_fr'], item['expl_en'], multi=False,
        error_type=item['error_type'], intentional_error=True,
    )
