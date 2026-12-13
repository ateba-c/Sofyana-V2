"""
Deterministic French syntax (Syntaxe) generators (Grades 3-6, PFEQ).

Every bank item may carry a ``level`` tag ('easy' | 'medium' | 'hard' or a list);
untagged items serve every level. Constituent sentences store their groups as text
and the token indices are computed here, so annotations can never drift. Explanations
apply the PFEQ manipulations (encadrement, remplacement, effacement, déplacement) to the
actual sentence instead of restating the answer.
"""
import random

from .kit import fr_mc, fr_order, fr_tokens, fr_typed
from .variant import filter_variant, load_data

_LEVELS = ('easy', 'medium', 'hard')
_TRAIL = ',.;:!?'
_VOWELS = 'aeiouyàâäéèêëîïôöùûüh'
# First words that are lowercased when a group leaves the start of the sentence
_LOWER_FIRST = {
    'le', 'la', 'les', 'l’', 'un', 'une', 'des', 'mon', 'ma', 'mes', 'ton', 'ta', 'tes', 'son', 'sa', 'ses',
    'notre', 'nos', 'votre', 'vos', 'leur', 'leurs', 'ce', 'cet', 'cette', 'ces', 'chaque', 'tous', 'toutes',
    'il', 'elle', 'ils', 'elles', 'nous', 'vous', 'tu', 'on',
}


def _data():
    return load_data('syntaxe.json')


def _levels_of(item, key='level'):
    tag = item.get(key) if isinstance(item, dict) else None
    if not tag:
        return _LEVELS
    return (tag,) if isinstance(tag, str) else tuple(tag)


def _pool(items, level, key='level'):
    """Variant-filtered items for this level (falls back to every item)."""
    items = filter_variant(items)
    lv = level if level in _LEVELS else 'medium'
    pool = [it for it in items if lv in _levels_of(it, key)]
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


def _cap(text):
    return text[:1].upper() + text[1:]


def _low(text):
    """Lowercase the first letter unless the group starts with a proper noun (Samir, Léa…)."""
    first = text.split()[0]
    if first.lower() in _LOWER_FIRST or first.lower().startswith('l’') or first[0].islower():
        return text[:1].lower() + text[1:]
    return text


def _low_cp(text):
    return text[:1].lower() + text[1:]


# ── FR-SYN-001 Reconnaître une phrase ────────────────────────────────────────

def fr_g3_reconnaitre_phrase_gen(level='medium'):
    """FR-SYN-001 — Reconnaître une phrase complète."""
    item = random.choice(_pool(_data()['reconnaitre_phrase'], level))
    yes = 'Oui, c’est une phrase complète.'
    no = 'Non, ce n’est pas une phrase complète.'
    ans, wrong = (yes, no) if item['is_sentence'] else (no, yes)
    prompt = f'Lis ce groupe de mots : « {item["text"]} » Est-ce une **phrase complète**?'
    hint_fr = ('Une phrase complète a un sujet (de qui ou de quoi on parle) et un prédicat (ce qu’on dit '
               'du sujet); le prédicat contient un verbe conjugué. Elle a un sens complet : on peut la dire '
               'toute seule.')
    hint_en = ('A complete sentence has a subject (who or what we talk about) and a predicate (what we say '
               'about the subject); the predicate contains a conjugated verb. It makes complete sense: it can '
               'stand alone.')
    if level == 'hard':
        hint_fr += (' Attention : un groupe qui commence par « quand », « parce que » ou « si », ou un nom '
                    'suivi de « qui… », peut contenir un verbe conjugué et quand même attendre une suite.')
        hint_en += (' Careful: a group starting with "quand", "parce que" or "si", or a noun followed by '
                    '"qui…", can contain a conjugated verb and still be waiting for more.')
    return fr_mc(prompt, ans, [(wrong, 'syn_structure', item['why_fr'], item['why_en'])],
                 hint_fr, hint_en, item['why_fr'], item['why_en'])


# ── FR-SYN-002 Ordonner les mots ─────────────────────────────────────────────

_ROLE = {
    's': ('le sujet', 'the subject'),
    'v': ('le verbe conjugué', 'the conjugated verb'),
    'c': ('la suite du prédicat', 'the rest of the predicate'),
    'cp': ('le complément de phrase', 'the sentence complement'),
}


def fr_g3_ordonner_mots_gen(level='medium'):
    """FR-SYN-002 — Ordonner les groupes de mots pour former une phrase (multi-order)."""
    item = random.choice(_pool(_data()['ordonner'], level))
    orders = item['orders']               # every grammatical order; orders[0] is the main one
    sentences = item['sentences']         # the same orders written with capital, commas and period
    roles = item['roles']
    groups = orders[0]
    prompt = ('Remets les groupes de mots dans le bon ordre pour former une phrase. '
              'La majuscule du début et la ponctuation (virgule, point) ne sont pas montrées.')
    hint_fr = ('Trouve d’abord le sujet (de qui ou de quoi parle-t-on?), puis le verbe conjugué et ce qui '
               'le complète.')
    hint_en = ('Find the subject first (who or what is it about?), then the conjugated verb and what '
               'completes it.')
    if level != 'easy':
        hint_fr += ' Un groupe qui dit quand ou où peut souvent se placer au début ou à la fin.'
        hint_en += ' A group that tells when or where can often go at the start or at the end.'
    parts_fr = [f'{_ROLE[r][0]} « {g} »' for g, r in zip(groups, roles) if r != 'cp']
    parts_en = [f'{_ROLE[r][1]} "{g}"' for g, r in zip(groups, roles) if r != 'cp']
    expl_fr = (f'Phrase correcte : **{sentences[0]}** On trouve {parts_fr[0]}, puis '
               + ', puis '.join(parts_fr[1:]) + '.')
    expl_en = (f'Correct sentence: **{sentences[0]}** Find {parts_en[0]}, then '
               + ', then '.join(parts_en[1:]) + '.')
    if 'cp' in roles:
        cp = groups[roles.index('cp')]
        expl_fr += (f' Le groupe « {cp} » est un complément de phrase : au début, il est suivi d’une virgule; '
                    'il peut aussi aller à la fin, sans virgule. '
                    + ' '.join(f'**{s}**' for s in sentences[1:]))
        expl_en += (f' "{cp}" is a sentence complement: at the start it is followed by a comma; '
                    'it can also go at the end, with no comma. '
                    + ' '.join(f'**{s}**' for s in sentences[1:]))
    return fr_order(prompt, orders[0], hint_fr, hint_en, expl_fr, expl_en,
                    accepted_orders=orders[1:] or None)


# ── Constituants (sujet, prédicat, complément de phrase) ─────────────────────

def _tokens_of(item):
    words = item['sentence'].split()
    return words, [{'id': f't{i}', 'text': w} for i, w in enumerate(words)]


def _shape(item):
    """Where the CP sits and the sentence rebuilt without it / with it moved (manipulation demos)."""
    sent, s, p, cp = item['sentence'], item['sujet'], item['predicat'], item.get('cp')
    core = f'{_cap(s)} {p}.'
    if not cp:
        assert sent == core, (sent, core)
        return None, core, None
    if sent == f'{cp}, {_low(s)} {p}.':
        pos, moved = 'front', f'{_cap(s)} {p} {_low_cp(cp)}.'
    elif sent == f'{_cap(s)} {p} {cp}.':
        pos, moved = 'end', f'{_cap(cp)}, {_low(s)} {p}.'
    elif sent == f'{_cap(s)}, {cp}, {p}.':
        pos, moved = 'mid', f'{_cap(cp)}, {_low(s)} {p}.'
    else:
        raise ValueError(f'constituant shape not recognised: {sent}')
    return pos, core, moved


def _plural(pron):
    return pron in ('Ils', 'Elles')


def _subject_tests(item):
    s, p, pron = item['sujet'], item['predicat'], item['pron']
    frame = 'Ce sont' if _plural(pron) else 'C’est'
    fr = f'« {frame} **{_low(s)}** qui {p}. » / « **{pron}** {p}. »'
    en = f'"{frame} {_low(s)} qui {p}." / "{pron} {p}."'
    return fr, en


def _constituant_item(key, level, pool_key='level'):
    items = [it for it in filter_variant(_data()['constituants']) if it.get(key)]
    lv = level if level in _LEVELS else 'medium'
    pool = [it for it in items if lv in _levels_of({'level': it.get(pool_key) or it.get('level')})]
    item = random.choice(pool or items)
    words, tokens = _tokens_of(item)
    ids = [f't{i}' for i in _span(words, item[key])]
    return item, tokens, ids


def fr_g3_sujet_phrase_gen(level='medium'):
    """FR-SYN-004 — Identifier le sujet de la phrase."""
    item, tokens, ids = _constituant_item('sujet', level)
    pos, core, moved = _shape(item)
    s, pron = item['sujet'], item['pron']
    hint_fr = 'Encadre un groupe avec « C’est … qui » ou remplace-le par un pronom (il, elle, ils, elles).'
    hint_en = 'Frame a group with "C’est … qui" (It is … who) or replace it with a pronoun (il, elle, ils, elles).'
    if pos in ('front', 'mid'):
        hint_fr += ' Attention : un groupe qu’on peut effacer ou déplacer n’est pas le sujet.'
        hint_en += ' Careful: a group that can be deleted or moved is not the subject.'
    t_fr, t_en = _subject_tests(item)
    expl_fr = (f'Pour trouver le sujet, on l’encadre par « C’est … qui » ou on le remplace par un pronom : '
               f'{t_fr} Le sujet est donc **{_low(s)}**.')
    expl_en = (f'To find the subject, frame it with "C’est … qui" or replace it with a pronoun: {t_en} '
               f'So the subject is **{s}**.')
    exp = item.get('exp') or []
    if exp:
        listed = ' et '.join(f'« {e} »' for e in exp)
        listed_en = ' and '.join(f'"{e}"' for e in exp)
        verb = 'précisent' if len(exp) > 1 else 'précise'
        expl_fr += (f' {_cap(listed)} {verb} le nom « {item["noyau"]} » et {"font" if len(exp) > 1 else "fait"} '
                    f'partie du sujet : le pronom « {pron} » remplace tout le groupe.')
        expl_en += (f' {listed_en} {"describe" if len(exp) > 1 else "describes"} the noun "{item["noyau"]}" '
                    f'and belong{"" if len(exp) > 1 else "s"} to the subject: the pronoun "{pron}" replaces the '
                    'whole group.')
    if pos in ('front', 'mid'):
        cp = item['cp']
        expl_fr += (f' Le groupe « {cp} » n’est pas le sujet : c’est un complément de phrase, qu’on peut effacer '
                    f'(« {core} ») ou déplacer (« {moved} »).')
        expl_en += (f' "{cp}" is not the subject: it is a sentence complement that can be deleted '
                    f'("{core}") or moved ("{moved}").')
    return fr_tokens('Touche tous les mots qui forment le **sujet** dans cette phrase.', tokens, ids,
                     hint_fr, hint_en, expl_fr, expl_en, multi=len(ids) > 1, error_type='syn_function')


def fr_g4_predicat_gen(level='medium'):
    """FR-SYN-005 — Identifier le prédicat de la phrase."""
    item, tokens, ids = _constituant_item('predicat', level, pool_key='pred_level')
    pos, core, moved = _shape(item)
    s, p, pron = item['sujet'], item['predicat'], item['pron']
    hint_fr = ('Le prédicat, c’est ce qu’on dit du sujet : le verbe conjugué et les mots qui le complètent '
               'ou le modifient. Le complément de phrase (qu’on peut effacer et déplacer) n’en fait pas partie.')
    hint_en = ('The predicate is what is said about the subject: the conjugated verb and the words that '
               'complete or modify it. The sentence complement (which can be deleted and moved) is not part of it.')
    expl_fr = (f'Le sujet est **{_low(s)}** : on peut le remplacer par « {pron} » (« {pron} {p}. »). '
               'Il ne fait pas partie du prédicat.')
    expl_en = (f'The subject is **{s}**: it can be replaced by "{pron}" ("{pron} {p}."). '
               'It is not part of the predicate.')
    if pos:
        cp = item['cp']
        expl_fr += (f' Le groupe « {cp} » est un complément de phrase : on peut l’effacer (« {core} ») et le déplacer '
                    f'(« {moved} »). Il ne fait pas partie du prédicat.')
        expl_en += (f' "{cp}" is a sentence complement: it can be deleted ("{core}") and moved ("{moved}"). '
                    'It is not part of the predicate.')
    if item.get('mod'):
        expl_fr += (f' « {item["mod"]} » reste dans le prédicat : il précise le verbe « {item["verbe"]} » '
                    'et ne se déplace pas en tête de phrase.')
        expl_en += (f' "{item["mod"]}" stays in the predicate: it modifies the verb "{item["verbe"]}" and '
                    'cannot move to the start of the sentence.')
    elif item.get('contrast_fr'):
        expl_fr += ' ' + item['contrast_fr']
        expl_en += ' ' + item['contrast_en']
    expl_fr += (f' Le prédicat, ce qu’on dit du sujet, est donc **{p}** : il contient le verbe conjugué '
                f'« {item["verbe"]} ».')
    expl_en += (f' So the predicate, what is said about the subject, is **{p}**: it contains the conjugated '
                f'verb "{item["verbe"]}".')
    return fr_tokens('Touche tous les mots qui forment le **prédicat** dans cette phrase.', tokens, ids,
                     hint_fr, hint_en, expl_fr, expl_en, multi=len(ids) > 1, error_type='syn_function')


def fr_g4_complement_phrase_gen(level='medium'):
    """FR-SYN-006 — Identifier le complément de phrase (effaçable et déplaçable)."""
    item, tokens, ids = _constituant_item('cp', level, pool_key='cp_level')
    pos, core, moved = _shape(item)
    cp = item['cp']
    hint_fr = ('Le complément de phrase dit souvent quand, où, pourquoi ou dans quel but. On peut l’effacer '
               'ET le déplacer sans briser la phrase.')
    hint_en = ('The sentence complement often tells when, where, why or what for. It can be deleted AND moved '
               'without breaking the sentence.')
    if level == 'hard':
        hint_fr += ' Attention : un groupe qui complète le verbe ou un nom ne se déplace pas.'
        hint_en += ' Careful: a group that completes the verb or a noun cannot be moved.'
    expl_fr = (f'On efface « {cp} » : « {core} » La phrase reste correcte. On le déplace : « {moved} » '
               f'Elle est encore correcte. Comme « {cp} » passe les deux tests, c’est le complément de phrase.')
    expl_en = (f'Delete "{cp}": "{core}" The sentence is still correct. Move it: "{moved}" Still correct. '
               f'Since "{cp}" passes both tests, it is the sentence complement.')
    if item.get('contrast_fr'):
        expl_fr += ' ' + item['contrast_fr']
        expl_en += ' ' + item['contrast_en']
    return fr_tokens('Touche tous les mots qui forment le **complément de phrase** dans cette phrase.',
                     tokens, ids, hint_fr, hint_en, expl_fr, expl_en, multi=len(ids) > 1,
                     error_type='syn_function')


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


# ── Types et formes de phrases ───────────────────────────────────────────────

def _decl_interro_wrong(item, level):
    interro, inv = item['interro'], item['inv']
    elided = interro.startswith('Est-ce qu’')
    body = interro[len('Est-ce qu’'):] if elided else interro[len('Est-ce que '):]
    if inv.split()[0] == item['decl'].split()[0]:      # subject kept first: « Léa finit-elle… »
        inv_low = _low(inv)
    else:                                              # verb first: « Aimes-tu… »
        inv_low = inv[:1].lower() + inv[1:]
    mixed = ('Est-ce qu’' if inv_low[0] in _VOWELS else 'Est-ce que ') + inv_low
    out = [(f'Est-ce {body}', 'syn_structure'), (mixed, 'syn_word_order')]
    if elided:
        out.insert(0, (f'Est-ce que {body}', 'orth_elision'))
    else:
        out.append((item['wrong_type'], 'syn_type') if level == 'easy'
                   else (interro[:-1] + '.', 'punc_end_mark'))
    return out[:3]


def fr_g4_phrase_decl_interro_gen(level='medium'):
    """FR-SYN-011/012 — Construire une phrase déclarative ou interrogative."""
    item = random.choice(_pool(_data()['types_decl_interro'], level))
    prompt = f'Transforme cette phrase déclarative en **phrase interrogative** avec « Est-ce que » : « {item["decl"]} »'
    hint_fr = ('Place « Est-ce que » au début de la phrase, sans changer l’ordre des autres mots. '
               'Termine par un point d’interrogation (?).')
    hint_en = ('Put "Est-ce que" at the start without changing the order of the other words. '
               'End with a question mark (?).')
    if level != 'easy':
        hint_fr += ' Regarde le mot qui suit « que » : commence-t-il par une voyelle?'
        hint_en += ' Look at the word after "que": does it start with a vowel?'
    expl_fr = ('On place « Est-ce que » au début, on garde l’ordre sujet + verbe (sans inversion) et on termine '
               f'par « ? » : **{item["interro"]}**')
    expl_en = ('Put "Est-ce que" at the start, keep the subject + verb order (no inversion) and end with "?": '
               f'**{item["interro"]}**')
    if item['interro'].startswith('Est-ce qu’'):
        nxt = item['interro'][len('Est-ce qu’'):].split()[0]
        expl_fr += f' Devant la voyelle de « {nxt} », « que » devient « qu’ ».'
        expl_en += f' Before the vowel of "{nxt}", "que" becomes "qu’".'
    expl_fr += f' (L’inversion du sujet donnerait « {item["inv"]} », mais la consigne demande « Est-ce que ».)'
    expl_en += f' (Subject inversion would give "{item["inv"]}", but the task asks for "Est-ce que".)'
    if level == 'hard':
        return fr_typed(prompt + ' Écris la phrase au complet.', [item['interro']],
                        hint_fr, hint_en, expl_fr, expl_en, answer_type='french_sentence')
    return fr_mc(prompt, item['interro'],
                 _distractors(_decl_interro_wrong(item, level), 'syn_structure', expl_fr, expl_en),
                 hint_fr, hint_en, expl_fr, expl_en)


def fr_g4_phrase_negative_gen(level='medium'):
    """FR-SYN-013 — Transformer une phrase affirmative en phrase négative."""
    item = random.choice(_pool(_data()['negative'], level))
    verb, part = item['verb'], item.get('part')
    je = item['aff'].startswith('J’')
    prompt = f'Transforme cette phrase à la **forme négative** avec « ne … pas » : « {item["aff"]} »'
    hint_fr = 'Trouve le verbe conjugué et encadre-le avec « ne … pas ».'
    hint_en = 'Find the conjugated verb and wrap it with "ne … pas".'
    if part:
        hint_fr += ' Au passé composé, on encadre l’auxiliaire (avoir ou être), pas le participe passé.'
        hint_en += ' In the passé composé, wrap the helping verb (avoir or être), not the past participle.'
    hint_fr += ' Rappel : devant une voyelle ou un h muet, « ne » devient « n’ ».'
    hint_en += ' Reminder: before a vowel or a silent h, "ne" becomes "n’".'
    if je:
        hint_fr += ' Attention : « J’ » s’écrit ainsi seulement juste devant une voyelle.'
        hint_en += ' Careful: "J’" is only written that way right before a vowel.'
    if part:
        expl_fr = (f'Au passé composé, on encadre l’auxiliaire « {verb} » avec ne … pas; le participe '
                   f'« {part} » reste après « pas ».')
        expl_en = (f'In the passé composé, wrap the helping verb "{verb}" with ne … pas; the participle '
                   f'"{part}" stays after "pas".')
    else:
        expl_fr = f'On encadre le verbe conjugué « {verb} » avec ne … pas.'
        expl_en = f'Wrap the conjugated verb "{verb}" with ne … pas.'
    if verb[0].lower() == 'h':
        expl_fr += f' « {verb} » commence par un h muet : « ne » devient « n’ ».'
        expl_en += f' "{verb}" starts with a silent h, so "ne" becomes "n’".'
    elif verb[0].lower() in _VOWELS:
        expl_fr += f' « {verb} » commence par une voyelle : « ne » devient « n’ ».'
        expl_en += f' "{verb}" starts with a vowel, so "ne" becomes "n’".'
    else:
        expl_fr += f' « {verb} » commence par une consonne : on garde « ne ».'
        expl_en += f' "{verb}" starts with a consonant, so "ne" stays "ne".'
    if je:
        expl_fr += ' « J’ » redevient « Je », car « je » n’est plus juste devant le verbe.'
        expl_en += ' "J’" becomes "Je" again, because "je" is no longer right before the verb.'
    expl_fr += f' **{item["neg"]}**'
    expl_en += f' **{item["neg"]}**'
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
               'Le groupe doit rester centré sur le nom : il ne doit pas devenir une phrase avec un sujet et un '
               'prédicat. Vérifie aussi que chaque adjectif reçoit le genre et le nombre du nom.')
    hint_en = ('A noun phrase is expanded by adding adjectives or a noun complement to the noun. The group must '
               'stay centred on the noun: it must not become a sentence with a subject and a predicate. Also '
               'check that each adjective takes the gender and number of the noun.')
    return fr_mc(prompt, item['enriched'],
                 _distractors(item['wrong'], 'syn_structure', item['rule_fr'], item['rule_en']),
                 hint_fr, hint_en, item['rule_fr'], item['rule_en'])


def fr_g5_manipulations_syntaxiques_gen(level='medium'):
    """FR-SYN-008/009/010 — Utiliser le remplacement, l’effacement et le déplacement."""
    item = random.choice(_pool(_data()['manipulations'], level))
    return fr_mc(item['prompt_fr'], item['correct'],
                 _distractors(item['wrong'], 'syn_manipulation', item['expl_fr'], item['expl_en']),
                 item['hint_fr'], item['hint_en'], item['expl_fr'], item['expl_en'])


def fr_g6_corriger_phrase_gen(level='medium'):
    """FR-SYN-014 — Corriger une phrase mal construite."""
    item = random.choice(_pool(_data()['corriger_phrase'], level))
    prompt = f'Choisis la version **corrigée** de cette phrase mal construite : « {item["bad"]} »'
    return fr_mc(prompt, item['good'],
                 _distractors(item['wrong'], 'syn_structure', item['expl_fr'], item['expl_en']),
                 item['hint_fr'], item['hint_en'], item['expl_fr'], item['expl_en'], intentional_error=True)
