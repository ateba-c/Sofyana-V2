"""
Deterministic French syntax (Syntaxe) generators (Grades 3-6, PFEQ).
"""
import random

from .kit import fr_mc, fr_order, fr_tokens, fr_typed
from .variant import filter_variant, load_data


def _data():
    return load_data('syntaxe.json')


def fr_g3_reconnaitre_phrase_gen(level='medium'):
    """FR-SYN-001 — Reconnaître une phrase complète."""
    item = random.choice(filter_variant(_data()['reconnaitre_phrase']))
    ans = 'Oui, c’est une phrase complète' if item['is_sentence'] else 'Non, ce n’est pas une phrase complète'
    wrong = 'Non, ce n’est pas une phrase complète' if item['is_sentence'] else 'Oui, c’est une phrase complète'
    prompt = f'Est-ce une **phrase complète** : « {item["text"]} »?'
    hint_fr = 'Une phrase complète a un sens, un verbe conjugué, une majuscule au début et un point à la fin.'
    hint_en = 'A complete sentence has full meaning, a conjugated verb, a capital letter, and ending punctuation.'
    return fr_mc(prompt, ans, [(wrong, 'syn_word_order', item['why_fr'], item['why_en'])],
                 hint_fr, hint_en, item['why_fr'], item['why_en'])


def fr_g3_ordonner_mots_gen(level='medium'):
    """FR-SYN-002 — Ordonner les groupes de mots pour former une phrase (multi-order)."""
    item = random.choice(filter_variant(_data()['ordonner']))
    prompt = 'Remets les groupes de mots dans le bon ordre pour former une phrase correcte.'
    full = ' '.join(item['chunks'])
    expl_fr = f'Phrase correcte : **{full}**'
    expl_en = f'Correct sentence: **{full}**'
    return fr_order(prompt, item['chunks'], item['hint_fr'], item['hint_en'],
                    expl_fr, expl_en, accepted_orders=item.get('accepted'))


def _constituant_gen(key, label_fr, hint_fr, hint_en, expl_prefix_fr, expl_prefix_en):
    item = random.choice(filter_variant(_data()['constituants']))
    tokens = [{'id': f't{i}', 'text': w} for i, w in enumerate(item['tokens'])]
    ids = [f't{i}' for i in item[key]]
    target_txt = {'gn': ' '.join(item['tokens'][i] for i in item['gn']),
                  'sujet': item['sujet_txt'], 'predicat': item['pred_txt'], 'cp': item['cp_txt']}[key]
    prompt = f'Touche tous les mots qui forment le **{label_fr}** dans cette phrase.'
    expl_fr = f'{expl_prefix_fr} : **{target_txt}**.'
    expl_en = f'{expl_prefix_en}: **{target_txt}**.'
    return fr_tokens(prompt, tokens, ids, hint_fr, hint_en, expl_fr, expl_en,
                     multi=len(ids) > 1, error_type='syn_word_order')


def fr_g3_groupe_du_nom_gen(level='medium'):
    """FR-SYN-003 — Identifier un groupe du nom (GN)."""
    item = random.choice(filter_variant(_data()['constituants']))
    tokens = [{'id': f't{i}', 'text': w} for i, w in enumerate(item['tokens'])]
    ids = [f't{i}' for i in item['gn']]
    gn_txt = ' '.join(item['tokens'][i] for i in item['gn']).rstrip('.,?!')
    prompt = f'Touche tous les mots du groupe du nom qui a pour noyau « **{item["tokens"][item["gn"][-1]].rstrip(".,?!")}** ».'
    hint_fr = 'Un groupe du nom réunit le déterminant, le nom noyau et les adjectifs qui l’accompagnent.'
    hint_en = 'A noun phrase (GN) includes the determiner, head noun, and any adjectives.'
    return fr_tokens(prompt, tokens, ids, hint_fr, hint_en,
                     f'Le groupe du nom est : **{gn_txt}**.', f'The noun phrase is: **{gn_txt}**.',
                     multi=len(ids) > 1, error_type='class_confusion')


def fr_g3_sujet_phrase_gen(level='medium'):
    """FR-SYN-004 — Identifier le sujet de la phrase."""
    return _constituant_gen(
        'sujet', 'sujet',
        'Encadre le sujet avec « C’est … qui » ou remplace-le par un pronom (il, elle, ils, elles).',
        'Find who performs the action using "C’est … qui" or pronoun replacement.',
        'Le sujet de la phrase est', 'The subject of the sentence is',
    )


def fr_g4_predicat_gen(level='medium'):
    """FR-SYN-005 — Identifier le prédicat de la phrase."""
    return _constituant_gen(
        'predicat', 'prédicat',
        'Le prédicat est le groupe du verbe (ce qu’on dit du sujet, sans le complément de phrase déplaçable).',
        'The predicate is the verb phrase saying what the subject does (excluding movable sentence complements).',
        'Le prédicat est', 'The predicate is',
    )


def fr_g4_complement_phrase_gen(level='medium'):
    """FR-SYN-006 — Identifier le complément de phrase (effaçable et déplaçable)."""
    return _constituant_gen(
        'cp', 'complément de phrase',
        'Le complément de phrase (temps, lieu…) peut être effacé et déplacé dans la phrase.',
        'The sentence complement (time, place…) can be deleted or moved without breaking the sentence.',
        'Le complément de phrase est', 'The sentence complement is',
    )


def fr_g4_phrase_decl_interro_gen(level='medium'):
    """FR-SYN-011/012 — Construire une phrase déclarative ou interrogative."""
    item = random.choice(filter_variant(_data()['types_decl_interro']))
    prompt = f'Transforme cette phrase déclarative en **phrase interrogative** : « {item["decl"]} »'
    hint_fr = 'Une phrase interrogative pose une question (ex. « Est-ce que… ») et se termine par un point d’interrogation (?).'
    hint_en = 'An interrogative sentence asks a question (e.g. "Est-ce que…") and ends with a question mark (?).'
    expl_fr = f'Phrase interrogative : **{item["interro"]}**'
    expl_en = f'Interrogative sentence: **{item["interro"]}**'
    if level == 'hard':
        return fr_typed(prompt, [item['interro']], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_sentence')
    return fr_mc(prompt, item['interro'],
                 [(w, 'syn_word_order', expl_fr, expl_en) for w in item['wrong']],
                 hint_fr, hint_en, expl_fr, expl_en)


def fr_g4_phrase_negative_gen(level='medium'):
    """FR-SYN-013 — Transformer une phrase affirmative en phrase négative."""
    item = random.choice(filter_variant(_data()['negative']))
    prompt = f'Transforme cette phrase à la **forme négative** : « {item["aff"]} »'
    hint_fr = 'Encadre le verbe conjugué avec « ne … pas » (ou « n’ … pas » devant une voyelle).'
    hint_en = 'Wrap the conjugated verb with "ne … pas" (or "n’ … pas" before a vowel).'
    expl_fr = f'À la forme négative : **{item["neg"]}**'
    expl_en = f'In negative form: **{item["neg"]}**'
    if level == 'hard':
        return fr_typed(prompt, [item['neg']], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_sentence')
    return fr_mc(prompt, item['neg'],
                 [(w, 'syn_word_order', expl_fr, expl_en) for w in item['wrong']],
                 hint_fr, hint_en, expl_fr, expl_en)


def fr_g5_enrichir_gn_gen(level='medium'):
    """FR-SYN-007 — Enrichir un groupe du nom (sans créer une phrase conjuguée)."""
    item = random.choice(filter_variant(_data()['enrichir_gn']))
    prompt = f'Quel choix enrichit correctement le groupe du nom **« {item["base"]} »** (sans devenir une phrase)?'
    hint_fr = 'Un groupe du nom enrichi ajoute des adjectifs ou un complément du nom, pas un verbe conjugué.'
    hint_en = 'An expanded noun phrase adds adjectives or a prepositional phrase, not a conjugated verb.'
    return fr_mc(prompt, item['enriched'],
                 [(w, 'class_confusion', item['rule_fr'], item['rule_en']) for w in item['wrong']],
                 hint_fr, hint_en, item['rule_fr'], item['rule_en'])


def fr_g5_manipulations_syntaxiques_gen(level='medium'):
    """FR-SYN-008/009/010 — Utiliser le remplacement, l’effacement et le déplacement."""
    item = random.choice(filter_variant(_data()['manipulations']))
    hint_fr = 'Les manipulations syntaxiques (remplacement, effacement, déplacement) servent à prouver la fonction d’un groupe.'
    hint_en = 'Syntactic tests (replacement, deletion, movement) prove a phrase’s grammatical role.'
    return fr_mc(item['prompt_fr'], item['correct'],
                 [(w, 'syn_word_order', item['expl_fr'], item['expl_en']) for w in item['wrong']],
                 hint_fr, hint_en, item['expl_fr'], item['expl_en'])


def fr_g6_corriger_phrase_gen(level='medium'):
    """FR-SYN-014 — Corriger une phrase mal construite."""
    item = random.choice(filter_variant(_data()['corriger_phrase']))
    prompt = f'Choisis la version **corrigée** de cette phrase mal construite : « {item["bad"]} »'
    hint_fr = 'Vérifie la négation, la ponctuation, la concordance des temps et les accords.'
    hint_en = 'Check negation, punctuation, tense consistency, and agreements.'
    return fr_mc(prompt, item['good'],
                 [(w, 'syn_word_order', item['expl_fr'], item['expl_en']) for w in item['wrong']],
                 hint_fr, hint_en, item['expl_fr'], item['expl_en'], intentional_error=True)
