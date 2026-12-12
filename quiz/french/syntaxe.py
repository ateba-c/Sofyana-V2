"""
Deterministic French syntax (Syntaxe) generators (Grades 3-6, PFEQ).

Every bank item may carry a ``level`` tag ('easy' | 'medium' | 'hard' or a list);
untagged items serve every level. Constituent sentences store their groups as text
and the token indices are computed here, so annotations can never drift.
"""
import random

from .kit import fr_mc, fr_order, fr_tokens, fr_typed
from .variant import filter_variant, load_data

_LEVELS = ('easy', 'medium', 'hard')
_TRAIL = ',.;:!?'


def _data():
    return load_data('syntaxe.json')


def _levels_of(item):
    tag = item.get('level') if isinstance(item, dict) else None
    if not tag:
        return _LEVELS
    return (tag,) if isinstance(tag, str) else tuple(tag)


def _pool(items, level):
    """Variant-filtered items for this level (falls back to every item)."""
    items = filter_variant(items)
    lv = level if level in _LEVELS else 'medium'
    pool = [it for it in items if lv in _levels_of(it)]
    return pool or items


def _distractors(wrong, default_err, fb_fr, fb_en):
    """wrong entries are 'label' or ['label', 'error_type']."""
    out = []
    for w in wrong:
        if isinstance(w, (list, tuple)):
            out.append((w[0], w[1], fb_fr, fb_en))
        else:
            out.append((w, default_err, fb_fr, fb_en))
    return out


def _span(tokens, phrase):
    """Indices of the unique contiguous token run spelling ``phrase`` (trailing , . ignored)."""
    words = phrase.split()
    bare = [t.rstrip(_TRAIL) for t in tokens]
    hits = [i for i in range(len(bare) - len(words) + 1)
            if bare[i:i + len(words)] == words]
    if len(hits) != 1:
        raise ValueError(f'« {phrase} » matches {len(hits)} spans in {tokens}')
    return list(range(hits[0], hits[0] + len(words)))


def fr_g3_reconnaitre_phrase_gen(level='medium'):
    """FR-SYN-001 — Reconnaître une phrase complète."""
    item = random.choice(_pool(_data()['reconnaitre_phrase'], level))
    yes = 'Oui, c’est une phrase complète.'
    no = 'Non, ce n’est pas une phrase complète.'
    ans, wrong = (yes, no) if item['is_sentence'] else (no, yes)
    prompt = f'Lis ce groupe de mots : « {item["text"]} » Est-ce une **phrase complète**?'
    hint_fr = ('Une phrase complète a un sens complet. Elle contient un sujet (de qui on parle) '
               'et un verbe conjugué (ce qu’on en dit).')
    hint_en = ('A complete sentence makes complete sense: it has a subject (who or what we talk about) '
               'and a conjugated verb (what we say about it).')
    return fr_mc(prompt, ans, [(wrong, 'syn_word_order', item['why_fr'], item['why_en'])],
                 hint_fr, hint_en, item['why_fr'], item['why_en'])


def fr_g3_ordonner_mots_gen(level='medium'):
    """FR-SYN-002 — Ordonner les groupes de mots pour former une phrase (multi-order)."""
    item = random.choice(_pool(_data()['ordonner'], level))
    orders = item['orders']               # every grammatical order; orders[0] is the main one
    sentences = item['sentences']         # the same orders written with capital, commas and period
    prompt = ('Remets les groupes de mots dans le bon ordre pour former une phrase. '
              'La majuscule du début et le point ne sont pas montrés.')
    if len(orders) > 1:
        hint_fr = ('Trouve d’abord le sujet (de qui parle-t-on?), puis le verbe conjugué. '
                   'Un complément de phrase (quand? où?) peut se placer au début ou à la fin.')
        hint_en = ('Find the subject first (who or what is it about?), then the conjugated verb. '
                   'A sentence complement (when? where?) can go at the start or at the end.')
        expl_fr = (f'Phrase correcte : **{sentences[0]}** On peut aussi déplacer le complément de phrase : '
                   + ' '.join(f'**{s}**' for s in sentences[1:]))
        expl_en = (f'Correct sentence: **{sentences[0]}** The sentence complement can also move: '
                   + ' '.join(f'**{s}**' for s in sentences[1:]))
    else:
        hint_fr = 'Trouve d’abord le sujet (de qui parle-t-on?), puis le verbe conjugué et ce qui le complète.'
        hint_en = 'Find the subject first (who or what is it about?), then the conjugated verb and what completes it.'
        expl_fr = f'Phrase correcte : **{sentences[0]}**'
        expl_en = f'Correct sentence: **{sentences[0]}**'
    return fr_order(prompt, orders[0], hint_fr, hint_en, expl_fr, expl_en,
                    accepted_orders=orders[1:] or None)


def _tokens_of(item):
    words = item['sentence'].split()
    return words, [{'id': f't{i}', 'text': w} for i, w in enumerate(words)]


def _constituant_gen(key, label_fr, level, hint_fr, hint_en, expl_prefix_fr, expl_prefix_en):
    item = random.choice(_pool(_data()['constituants'], level))
    words, tokens = _tokens_of(item)
    idx = _span(words, item[key])
    ids = [f't{i}' for i in idx]
    prompt = f'Touche tous les mots qui forment le **{label_fr}** dans cette phrase.'
    expl_fr = f'{expl_prefix_fr} : **{item[key]}**.'
    expl_en = f'{expl_prefix_en}: **{item[key]}**.'
    return fr_tokens(prompt, tokens, ids, hint_fr, hint_en, expl_fr, expl_en,
                     multi=len(ids) > 1, error_type='syn_word_order')


def fr_g3_groupe_du_nom_gen(level='medium'):
    """FR-SYN-003 — Identifier un groupe du nom (GN)."""
    lv = level if level in _LEVELS else 'medium'
    items = filter_variant(_data()['constituants'])
    cands = [(it, gn) for it in items for gn in it.get('gns', []) if lv in _levels_of(gn)]
    if not cands:
        cands = [(it, gn) for it in items for gn in it.get('gns', [])]
    item, gn = random.choice(cands)
    words, tokens = _tokens_of(item)
    ids = [f't{i}' for i in _span(words, gn['text'])]
    prompt = f'Touche tous les mots du groupe du nom dont le noyau est « **{gn["noyau"]}** ».'
    hint_fr = ('Un groupe du nom contient le nom noyau, son déterminant et les mots qui le précisent '
               '(adjectifs, complément du nom comme « de laine » dans « un chandail de laine »).')
    hint_en = ('A noun phrase (GN) has the head noun, its determiner and the words that describe it '
               '(adjectives, or a noun complement like "de laine" in "un chandail de laine").')
    return fr_tokens(prompt, tokens, ids, hint_fr, hint_en,
                     f'Le groupe du nom est : **{gn["text"]}** (noyau : « {gn["noyau"]} »).',
                     f'The noun phrase is: **{gn["text"]}** (head noun: "{gn["noyau"]}").',
                     multi=len(ids) > 1, error_type='class_confusion')


def fr_g3_sujet_phrase_gen(level='medium'):
    """FR-SYN-004 — Identifier le sujet de la phrase."""
    return _constituant_gen(
        'sujet', 'sujet', level,
        'Encadre le groupe avec « C’est … qui » ou remplace-le par un pronom (il, elle, ils, elles).',
        'Frame the group with "C’est … qui" (It is … who) or replace it with a pronoun (il, elle, ils, elles).',
        'Le sujet de la phrase est', 'The subject of the sentence is',
    )


def fr_g4_predicat_gen(level='medium'):
    """FR-SYN-005 — Identifier le prédicat de la phrase."""
    return _constituant_gen(
        'predicat', 'prédicat', level,
        'Le prédicat, c’est ce qu’on dit du sujet : le verbe conjugué et ses compléments. '
        'Le complément de phrase (qu’on peut effacer et déplacer) n’en fait pas partie.',
        'The predicate is what is said about the subject: the conjugated verb and its complements. '
        'The sentence complement (which can be deleted and moved) is not part of it.',
        'Le prédicat est', 'The predicate is',
    )


def fr_g4_complement_phrase_gen(level='medium'):
    """FR-SYN-006 — Identifier le complément de phrase (effaçable et déplaçable)."""
    return _constituant_gen(
        'cp', 'complément de phrase', level,
        'Le complément de phrase dit souvent quand ou où. On peut l’effacer ET le déplacer sans briser la phrase.',
        'The sentence complement often tells when or where. It can be deleted AND moved without breaking the sentence.',
        'Le complément de phrase est', 'The sentence complement is',
    )


def fr_g4_phrase_decl_interro_gen(level='medium'):
    """FR-SYN-011/012 — Construire une phrase déclarative ou interrogative."""
    item = random.choice(_pool(_data()['types_decl_interro'], level))
    prompt = f'Transforme cette phrase déclarative en **phrase interrogative** avec « Est-ce que » : « {item["decl"]} »'
    hint_fr = ('Place « Est-ce que » au début de la phrase, sans changer l’ordre des autres mots. '
               '« Que » devient « qu’ » devant une voyelle. Termine par un point d’interrogation (?).')
    hint_en = ('Put "Est-ce que" at the start without changing the order of the other words. '
               '"que" becomes "qu’" before a vowel. End with a question mark (?).')
    expl_fr = (f'Phrase interrogative : **{item["interro"]}** '
               f'(On pourrait aussi faire l’inversion du sujet : « {item["inv"]} »)')
    expl_en = (f'Interrogative sentence: **{item["interro"]}** '
               f'(Subject inversion also works: "{item["inv"]}")')
    if level == 'hard':
        return fr_typed(prompt + ' Écris la phrase au complet.', [item['interro']],
                        hint_fr, hint_en, expl_fr, expl_en, answer_type='french_sentence')
    wrong = item['wrong_types'] if level == 'easy' else item['wrong_near']
    return fr_mc(prompt, item['interro'],
                 _distractors(wrong, 'syn_word_order', expl_fr, expl_en),
                 hint_fr, hint_en, expl_fr, expl_en)


def fr_g4_phrase_negative_gen(level='medium'):
    """FR-SYN-013 — Transformer une phrase affirmative en phrase négative."""
    item = random.choice(_pool(_data()['negative'], level))
    prompt = f'Transforme cette phrase à la **forme négative** avec « ne … pas » : « {item["aff"]} »'
    hint_fr = ('Encadre le verbe conjugué avec « ne … pas ». Au passé composé, on encadre l’auxiliaire '
               '(avoir ou être). Devant une voyelle, « ne » devient « n’ ».')
    hint_en = ('Wrap the conjugated verb with "ne … pas". In the passé composé, wrap the helping verb '
               '(avoir or être). Before a vowel, "ne" becomes "n’".')
    expl_fr = f'À la forme négative : **{item["neg"]}**'
    expl_en = f'In negative form: **{item["neg"]}**'
    if level == 'hard':
        return fr_typed(prompt + ' Écris la phrase au complet.', [item['neg']],
                        hint_fr, hint_en, expl_fr, expl_en, answer_type='french_sentence')
    return fr_mc(prompt, item['neg'],
                 _distractors(item['wrong'], 'syn_negation', expl_fr, expl_en),
                 hint_fr, hint_en, expl_fr, expl_en)


def fr_g5_enrichir_gn_gen(level='medium'):
    """FR-SYN-007 — Enrichir un groupe du nom (sans créer une phrase conjuguée)."""
    item = random.choice(_pool(_data()['enrichir_gn'], level))
    prompt = (f'Quel choix enrichit correctement le groupe du nom **« {item["base"]} »**, '
              'sans en faire une phrase?')
    hint_fr = ('On enrichit un groupe du nom en ajoutant des expansions au nom : adjectifs ou complément du nom. '
               'Il ne faut pas ajouter de verbe conjugué, et les adjectifs s’accordent avec le nom.')
    hint_en = ('A noun phrase is expanded by adding adjectives or a noun complement to the noun. '
               'Do not add a conjugated verb, and adjectives must agree with the noun.')
    return fr_mc(prompt, item['enriched'],
                 _distractors(item['wrong'], 'class_confusion', item['rule_fr'], item['rule_en']),
                 hint_fr, hint_en, item['rule_fr'], item['rule_en'])


def fr_g5_manipulations_syntaxiques_gen(level='medium'):
    """FR-SYN-008/009/010 — Utiliser le remplacement, l’effacement et le déplacement."""
    item = random.choice(_pool(_data()['manipulations'], level))
    hint_fr = ('Essaie chaque manipulation : remplacer par un pronom, effacer, déplacer, encadrer. '
               'Relis la phrase obtenue : est-elle encore correcte?')
    hint_en = ('Try each test: replace with a pronoun, delete, move, frame. '
               'Read the resulting sentence: is it still correct?')
    return fr_mc(item['prompt_fr'], item['correct'],
                 _distractors(item['wrong'], 'syn_word_order', item['expl_fr'], item['expl_en']),
                 hint_fr, hint_en, item['expl_fr'], item['expl_en'])


def fr_g6_corriger_phrase_gen(level='medium'):
    """FR-SYN-014 — Corriger une phrase mal construite."""
    item = random.choice(_pool(_data()['corriger_phrase'], level))
    prompt = f'Choisis la version **corrigée** de cette phrase mal construite : « {item["bad"]} »'
    hint_fr = ('Vérifie la négation (ne … pas, ne … personne, ne … rien), la construction des questions, '
               'le sujet répété et la ponctuation.')
    hint_en = ('Check the negation (ne … pas / personne / rien), how the question is built, '
               'a repeated subject and the punctuation.')
    return fr_mc(prompt, item['good'],
                 _distractors(item['wrong'], 'syn_word_order', item['expl_fr'], item['expl_en']),
                 hint_fr, hint_en, item['expl_fr'], item['expl_en'], intentional_error=True)
