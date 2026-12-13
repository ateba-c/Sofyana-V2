"""
Deterministic French spelling (Orthographe) generators (Grades 3-6, PFEQ).

Every typed item uses accent-preserving answer_type='french_word' or 'french_strict'.
Homophones are always presented in disambiguating Québec French grammatical context.
Prompts say « Choisis » for multiple choice and « Écris » for typed items.
Hints are specific to the item (never a rule that does not apply to the word) and never
contain the answer; explanations state the rule applied to THIS word.
"""
import random
import unicodedata

from .kit import fr_mc, fr_tokens, fr_typed
from .variant import filter_variant, load_data


def _bank(key):
    return filter_variant(load_data('orthographe.json')[key])


def _by_level(items, wanted):
    pool = [x for x in items if x.get('level', 1) in wanted]
    return pool or items


def _blank(stem):
    """Missing letters shown as « … » (never « __ », which Markdown may read as bold next to **)."""
    return stem.replace('__', '…')


def _strip_marks(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if not unicodedata.combining(c))


def _spelling_error(wrong, word, default='orth_grapheme'):
    """orth_accent when the distractor differs from the word only by its accents, else `default`."""
    return 'orth_accent' if _strip_marks(wrong) == _strip_marks(word) else default


def fr_g3_accents_gen(level='medium'):
    """FR-ORTH-005 — Utiliser les accents (é, è, ê)."""
    items = _bank('accents')
    if level == 'easy':
        item = random.choice(_by_level(items, {1}))
    else:
        typed = [x for x in items if not x.get('mc_only')]
        item = random.choice(_by_level(typed, {1} if level == 'medium' else {2}))
    hint_fr, hint_en = item['hint_fr'], item['hint_en']
    if level == 'easy' or item.get('mc_only'):
        prompt = (f'Choisis la bonne orthographe : **{_blank(item["stem"])}** ({item["clue"]}).' if item['stem']
                  else f'Choisis la bonne orthographe du mot qui désigne {item["clue"]}.')
        return fr_mc(prompt, item['word'],
                     [(w, _spelling_error(w, item['word'], 'orth_accent'), item['rule_fr'], item['rule_en'])
                      for w in item['wrong']],
                     hint_fr, hint_en, item['rule_fr'], item['rule_en'])
    accents = sum(1 for c in item['word'] if c in 'éèê')
    what = 'les bons accents' if accents > 1 else 'le bon accent'
    prompt = f'Écris le mot complet avec {what} : **{_blank(item["stem"])}** ({item["clue"]}).'
    return fr_typed(prompt, [item['word']], hint_fr, hint_en,
                    item['rule_fr'], item['rule_en'], answer_type='french_word')


def fr_g3_cedille_trema_gen(level='medium'):
    """FR-ORTH-006/007 — Utiliser la cédille (ç) et le tréma (ë, ï)."""
    items = _bank('cedille_trema')
    item = random.choice(_by_level(items, {1} if level == 'easy' else {1, 2} if level == 'medium' else {2}))
    if item['kind'] == 'cedille':
        hint_fr = ('Devant a, o ou u, un c tout seul se prononce [k] (comme dans « cadeau »). '
                   'Quel son entends-tu ici à la place du c? Que faut-il ajouter sous le c?')
        hint_en = ('Before a, o or u, a plain c sounds like [k] (as in « cadeau »). '
                   'What sound do you hear here instead? What must you add under the c?')
    else:
        hint_fr = ('Dis le mot lentement : entends-tu deux voyelles prononcées séparément, l’une après l’autre? '
                   'Quel signe placé sur la deuxième voyelle l’indique?')
        hint_en = ('Say the word slowly: do you hear two vowels said separately, one after the other? '
                   'Which mark on the second vowel shows that?')
    if level == 'easy':
        prompt = f'Choisis la bonne orthographe : **{_blank(item["stem"])}** ({item["clue"]}).'
        return fr_mc(prompt, item['word'],
                     [(w, 'orth_grapheme', item['rule_fr'], item['rule_en']) for w in item['wrong']],
                     hint_fr, hint_en, item['rule_fr'], item['rule_en'])
    prompt = f'Écris le mot complet : **{_blank(item["stem"])}** ({item["clue"]}).'
    return fr_typed(prompt, [item['word']], hint_fr, hint_en,
                    item['rule_fr'], item['rule_en'], answer_type='french_word')


def fr_g3_lettres_muettes_gen(level='medium'):
    """FR-ORTH-008/011 — Repérer les lettres muettes grâce aux familles de mots."""
    item = random.choice(_bank('lettres_muettes'))
    base = item['stem'].rstrip('_')
    hint_fr = (f'Dis à voix haute le mot de la même famille « {item["family"]} » : '
               f'quelle consonne entends-tu juste après « {base} »? Elle ne s’entend plus dans le mot à écrire, mais elle s’écrit.')
    hint_en = (f'Say the related word « {item["family"]} » out loud: which consonant do you hear right after « {base} »? '
               'You no longer hear it in the word to write, but it is still written.')
    expl_fr = (f'Dans « {item["family"]} », on entend un « {item["silent"]} » juste après « {base} ». '
               f'Ce « {item["silent"]} » s’écrit aussi à la fin de **{item["word"]}**, où il est muet.')
    expl_en = (f'In « {item["family"]} », you hear a « {item["silent"]} » right after « {base} ». '
               f'That « {item["silent"]} » is also written at the end of **{item["word"]}**, where it is silent.')
    if level == 'easy':
        prompt = f'Choisis la bonne orthographe de **{item["stem"]}**. Indice : « {item["family"]} ».'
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
        # Typed: name the pair, otherwise other determiners (les, tes, mon…) would also fit the gap.
        forms = sorted({item['answer'], *item['distractors']}, key=lambda w: _strip_marks(w).lower() + w)
        options = ' ou '.join(f'« {w} »' for w in forms)
        prompt = f'Écris le bon homophone ({options}) : {item["sentence"]}'
        return fr_typed(prompt, [item['answer']], item['hint_fr'], item['hint_en'],
                        item['expl_fr'], item['expl_en'], answer_type='french_word')
    prompt = f'Choisis le bon homophone : {item["sentence"]}'
    return fr_mc(prompt, item['answer'],
                 [(d, 'orth_homophone', item['expl_fr'], item['expl_en']) for d in item['distractors']],
                 item['hint_fr'], item['hint_en'], item['expl_fr'], item['expl_en'])


def fr_g4_homophones_a_et_gen(level='medium'):
    """FR-ORTH-014/015 — Distinguer a/à et et/est en contexte."""
    return _homophone_gen({'a_a', 'et_est'}, level)


def fr_g4_consonnes_doubles_gen(level='medium'):
    """FR-ORTH-009/010 — Écrire les consonnes doubles et régularités orthographiques."""
    items = _bank('consonnes_doubles')
    item = random.choice(_by_level(items, {1} if level == 'easy' else {2} if level == 'medium' else {3}))
    wrong = item['wrong'][:2] if level == 'easy' else item['wrong']
    prompt = f'Choisis la bonne orthographe du mot : {item["clue"]}.'
    return fr_mc(prompt, item['word'],
                 [(w, _spelling_error(w, item['word']), item['rule_fr'], item['rule_en']) for w in wrong],
                 item['hint_fr'], item['hint_en'], item['rule_fr'], item['rule_en'])


def fr_g5_homophones_son_on_gen(level='medium'):
    """FR-ORTH-016/017 — Distinguer son/sont et on/ont en contexte."""
    return _homophone_gen({'son_sont', 'on_ont'}, level)


def _apostrophe_hint(correct):
    if '’' in correct:
        return ('Regarde la première lettre du mot qui suit le petit mot : est-ce une voyelle ou un h muet? '
                'Que devient alors le petit mot?',
                'Look at the first letter of the word after the small word: is it a vowel or a silent h? '
                'What happens to the small word then?')
    if correct.startswith(('vingt', 'trente', 'quarante', 'cinquante', 'soixante')):
        return ('Dans un nombre écrit en lettres, comment relie-t-on les mots plus petits que cent?',
                'In a number written in words, how do you join the words below one hundred?')
    if correct == 'peut-être':
        return ('Peux-tu remplacer le mot par « possiblement »? Si oui, c’est un seul mot formé de deux parties : comment les relie-t-on?',
                'Can you replace the word with « possiblement » (maybe)? If so, it is one word made of two parts: how are they joined?')
    return ('Ce nom est formé de plusieurs mots qui, ensemble, désignent une seule chose. Comment relie-t-on ces mots?',
            'This noun is made of several words that together name one thing. How are those words joined?')


def fr_g5_apostrophe_trait_union_gen(level='medium'):
    """FR-ORTH-012/013 — Écrire les mots avec apostrophe et trait d’union."""
    item = random.choice(_bank('apostrophe_trait_union'))
    hint_fr, hint_en = _apostrophe_hint(item['correct'])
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


_REVISION_HINTS = {
    'agr_number': ('Regarde les groupes du nom : le nom noyau et les mots qui l’accompagnent ont-ils tous le même nombre?',
                   'Look at the noun phrases: do the head noun and the words with it all have the same number?'),
    'agr_gender': ('Trouve le sujet et son genre : les adjectifs qui le décrivent l’ont-ils reçu?',
                   'Find the subject and its gender: have the adjectives describing it taken it?'),
    'agr_subject_verb': ('Trouve le verbe et demande « Qui est-ce qui…? » pour trouver son sujet. La terminaison va-t-elle avec ce sujet?',
                         'Find the verb and ask « Qui est-ce qui…? » to find its subject. Does the ending match that subject?'),
    'orth_homophone': ('Repère les petits mots qui se prononcent comme un autre mot (a/à, et/est, on/ont…) et fais le test de remplacement.',
                       'Spot the small words that sound like another word (a/à, et/est, on/ont…) and use the replacement test.'),
    'conj_participle': ('Regarde le verbe qui suit un auxiliaire (avoir ou être) : est-il bien écrit et bien accordé?',
                        'Look at the verb after an auxiliary (avoir or être): is it spelled and agreed correctly?'),
    'orth_accent': ('Lis chaque mot lentement : un e qui sonne « é » ou « è » a-t-il son accent?',
                    'Read each word slowly: does every e that sounds « é » or « è » have its accent?'),
    'orth_grapheme': ('Lis chaque mot lentement : chaque son est-il écrit avec les bonnes lettres? Pense au c devant a, o, u.',
                      'Read each word slowly: is every sound spelled with the right letters? Think of c before a, o, u.'),
}


def fr_g6_reviser_orthographe_gen(level='medium'):
    """FR-ORTH-018 — Repérer une erreur d’orthographe ou d’accord dans une phrase (select_tokens)."""
    items = _bank('revision_errors')
    item = random.choice(_by_level(items, {1} if level == 'easy' else {1, 2} if level == 'medium' else {2}))
    tokens = [{'id': f't{i}', 'text': w} for i, w in enumerate(item['tokens'])]
    prompt = 'Touche le mot qui contient une erreur d’orthographe ou d’accord dans cette phrase.'
    if level == 'easy' and item['error_type'] in _REVISION_HINTS:
        hint_fr, hint_en = _REVISION_HINTS[item['error_type']]
    else:
        hint_fr = 'Vérifie les accords dans le groupe du nom, l’accord du verbe avec son sujet, les participes passés, les homophones et les accents.'
        hint_en = 'Check agreement in the noun phrase, subject–verb agreement, past participles, homophones and accents.'
    expl_fr = f'{item["expl_fr"]} On corrige : **{item["fix"]}**.'
    expl_en = f'{item["expl_en"]} Correction: **{item["fix"]}**.'
    return fr_tokens(
        prompt, tokens, [f't{item["err_idx"]}'], hint_fr, hint_en,
        expl_fr, expl_en, multi=False,
        error_type=item['error_type'], intentional_error=True,
    )
