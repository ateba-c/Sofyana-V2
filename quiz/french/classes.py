"""
Deterministic French word-class (Classes de mots) generators (Grades 3-6, PFEQ).

All sentences come from annotated token-level data in quiz/french/data/classes_sentences.json
so words are always classified in unambiguous grammatical context. Each sentence has a
difficulty level (1 regular, 2 longer, 3 tricky: « la » pronom vs déterminant, adjectif après
le verbe, déterminant numéral…) used to make easy → hard progressive.
"""
import random

from .kit import fr_match, fr_mc, fr_tokens, pick_distinct
from .variant import filter_variant, load_data

CLASS_LABELS = {
    'nom_commun':  'Nom commun',
    'nom_propre':  'Nom propre',
    'determinant': 'Déterminant',
    'adjectif':    'Adjectif',
    'verbe':       'Verbe',
    'pronom':      'Pronom',
    'adverbe':     'Adverbe',
    'preposition': 'Préposition',
    'conjonction': 'Conjonction',
}

CLASS_LABELS_EN = {
    'nom_commun':  'Common noun',
    'nom_propre':  'Proper noun',
    'determinant': 'Determiner',
    'adjectif':    'Adjective',
    'verbe':       'Verb',
    'pronom':      'Pronoun',
    'adverbe':     'Adverb',
    'preposition': 'Preposition',
    'conjonction': 'Conjunction',
}

# (singular with article, plural with « tous / toutes les », EN plural) — gender-correct prompts
_TARGET = {
    'nom_commun':  ('le **nom commun**', 'tous les **noms communs**', 'common nouns'),
    'nom_propre':  ('le **nom propre**', 'tous les **noms propres**', 'proper nouns'),
    'determinant': ('le **déterminant**', 'tous les **déterminants**', 'determiners'),
    'adjectif':    ('l’**adjectif**', 'tous les **adjectifs**', 'adjectives'),
    'verbe':       ('le **verbe**', 'tous les **verbes**', 'verbs'),
    'pronom':      ('le **pronom**', 'tous les **pronoms**', 'pronouns'),
    'adverbe':     ('l’**adverbe**', 'tous les **adverbes**', 'adverbs'),
    'preposition': ('la **préposition**', 'toutes les **prépositions**', 'prepositions'),
    'conjonction': ('la **conjonction**', 'toutes les **conjonctions**', 'conjunctions'),
}

# Short PFEQ rule recalled in every explanation (FR, EN)
_RULE = {
    'nom_commun': ('Le nom commun désigne une personne, un animal, une chose ou une idée en général; on peut mettre un déterminant devant (un, une, le, la…).',
                   'A common noun names a person, animal, thing or idea in general; it can take a determiner (un, une, le, la…).'),
    'nom_propre': ('Le nom propre désigne une personne, un animal ou un lieu précis; il commence toujours par une majuscule.',
                   'A proper noun names one specific person, animal or place; it always starts with a capital letter.'),
    'determinant': ('Le déterminant est placé avant le nom (parfois avec un adjectif entre les deux); il reçoit le genre et le nombre du nom.',
                    'A determiner comes before the noun (sometimes with an adjective in between) and takes the noun’s gender and number.'),
    'adjectif': ('L’adjectif qualifie ou précise un nom; il reçoit le genre et le nombre de ce nom.',
                 'An adjective describes a noun and takes that noun’s gender and number.'),
    'verbe': ('Le verbe se conjugue : on peut l’encadrer par « ne … pas » ou changer son temps.',
              'A verb is conjugated: you can put "ne … pas" around it or change its tense.'),
    'pronom': ('Le pronom remplace un nom ou un groupe du nom, ou désigne la personne qui parle (je, nous) ou à qui l’on parle (tu, vous).',
               'A pronoun replaces a noun or noun phrase, or refers to the speaker (je, nous) or the listener (tu, vous).'),
    'adverbe': ('L’adverbe est invariable; il précise le sens d’un verbe, d’un adjectif ou d’un autre adverbe.',
                'An adverb never changes form; it adds meaning to a verb, an adjective or another adverb.'),
    'preposition': ('La préposition est invariable; elle introduit un groupe de mots (dans la forêt, avec soin, à Québec).',
                    'A preposition never changes form; it introduces a group of words (dans la forêt, avec soin, à Québec).'),
    'conjonction': ('La conjonction est invariable; elle relie des mots ou des phrases (et, ou, mais, car).',
                    'A conjunction never changes form; it joins words or clauses (et, ou, mais, car).'),
}

# Sentence levels used for each difficulty, in order of preference
_LEVELS = {'easy': (1,), 'medium': (2, 1), 'hard': (3, 2)}


def _clean(text):
    return text.rstrip('.,?!;:')


def _sents():
    return filter_variant(load_data('classes_sentences.json')['sentences'])


def _eligible(pred, level):
    sents = [s for s in _sents() if pred(s)]
    for lv in _LEVELS.get(level, (2, 1)):
        pool = [s for s in sents if s.get('level', 2) == lv]
        if pool:
            return pool
    return sents


def _token_select_class(target_cls, hint_fr, hint_en, level='medium'):
    s = random.choice(_eligible(lambda s: any(t['cls'] == target_cls for t in s['tokens']), level))
    tokens = [{'id': f't{i}', 'text': t['text']} for i, t in enumerate(s['tokens'])]
    ids = [f't{i}' for i, t in enumerate(s['tokens']) if t['cls'] == target_cls]
    words = [_clean(t['text']) for t in s['tokens'] if t['cls'] == target_cls]
    sing, plur, en_plur = _TARGET[target_cls]
    one = len(ids) == 1
    prompt = f'Touche {sing if one else plur} dans cette phrase.'
    listed = ', '.join(f'« {w} »' for w in words)
    sing_plain = sing.replace('**', '')
    expl_fr = (f'{sing_plain[0].upper()}{sing_plain[1:]} : **{listed}**. '
               if one else f'Il y a {len(words)} {plur.split("**")[1]} : **{listed}**. ')
    expl_fr += _RULE[target_cls][0]
    expl_en = (f'The {CLASS_LABELS_EN[target_cls].lower()}: **{listed}**. ' if one
               else f'There are {len(words)} {en_plur}: **{listed}**. ') + _RULE[target_cls][1]
    note = (s.get('notes') or {}).get(target_cls)
    if note:
        expl_fr += ' ' + note['fr']
        expl_en += ' ' + note['en']
    return fr_tokens(prompt, tokens, ids, hint_fr, hint_en, expl_fr, expl_en,
                     multi=not one, error_type='class_confusion')


def fr_g3_nom_commun_propre_gen(level='medium'):
    """FR-CLASS-001/002 — Reconnaître le nom commun et le nom propre."""
    if level == 'easy':
        items = [
            ('Montréal', 'Nom propre', 'C’est le nom d’une ville précise : il prend une majuscule.', 'It names one specific city, so it is capitalized.'),
            ('Gaspésie', 'Nom propre', 'C’est le nom d’une région précise du Québec : il prend une majuscule.', 'It names one specific region of Québec, so it is capitalized.'),
            ('Léa', 'Nom propre', 'C’est le prénom d’une personne précise : il prend une majuscule.', 'It is the first name of one specific person.'),
            ('Saint-Laurent', 'Nom propre', 'C’est le nom d’un fleuve précis : il prend une majuscule.', 'It names one specific river.'),
            ('Canada', 'Nom propre', 'C’est le nom d’un pays précis : il prend une majuscule.', 'It names one specific country.'),
            ('rivière', 'Nom commun', 'Il désigne n’importe quelle rivière : on peut dire « une rivière ».', 'It names any river: "une rivière".'),
            ('école', 'Nom commun', 'Il désigne n’importe quelle école : on peut dire « une école ».', 'It names any school: "une école".'),
            ('forêt', 'Nom commun', 'Il désigne n’importe quelle forêt : on peut dire « une forêt ».', 'It names any forest: "une forêt".'),
            ('patinoire', 'Nom commun', 'Il désigne n’importe quelle patinoire : on peut dire « une patinoire ».', 'It names any skating rink: "une patinoire".'),
            ('ville', 'Nom commun', 'Il désigne n’importe quelle ville : on peut dire « une ville ».', 'It names any city: "une ville".'),
        ]
        word, ans, expl_fr, expl_en = random.choice(items)
        wrong = 'Nom commun' if ans == 'Nom propre' else 'Nom propre'
        prompt = f'Le mot **{word}** est-il un nom commun ou un nom propre?'
        hint_fr = 'Le nom propre désigne une personne ou un lieu précis et commence par une majuscule.'
        hint_en = 'A proper noun names one specific person or place and starts with a capital letter.'
        return fr_mc(prompt, ans, [(wrong, 'class_confusion', expl_fr, expl_en)], hint_fr, hint_en, expl_fr, expl_en)
    target = 'nom_propre' if random.random() < 0.45 else 'nom_commun'
    if target == 'nom_propre':
        hint_fr = 'Le nom propre désigne une personne ou un lieu précis et commence par une majuscule, même au milieu de la phrase.'
        hint_en = 'A proper noun names one specific person or place and is capitalized, even in the middle of a sentence.'
    else:
        hint_fr = 'Le nom commun désigne quelque chose en général : on peut mettre « un » ou « une » devant.'
        hint_en = 'A common noun names something in general: you can put "un" or "une" in front of it.'
    return _token_select_class(target, hint_fr, hint_en, level)


def fr_g3_determinant_gen(level='medium'):
    """FR-CLASS-003 — Reconnaître le déterminant."""
    return _token_select_class(
        'determinant',
        'Le déterminant est placé avant le nom qu’il accompagne (le, la, les, un, une, des, mon, cette, trois…).',
        'A determiner comes before a noun (le, la, les, un, une, des, mon, cette, trois…).',
        level,
    )


def fr_g3_adjectif_gen(level='medium'):
    """FR-CLASS-004 — Reconnaître l’adjectif."""
    return _token_select_class(
        'adjectif',
        'L’adjectif dit comment est le nom; il peut être placé avant ou après le nom, ou après un verbe comme « est ».',
        'An adjective tells what the noun is like; it can come before or after the noun, or after a verb such as "est".',
        level,
    )


def fr_g3_verbe_classe_gen(level='medium'):
    """FR-CLASS-005 — Reconnaître le verbe dans une phrase."""
    return _token_select_class(
        'verbe',
        'Le verbe se conjugue : essaie de l’encadrer par « ne … pas » ou de changer le temps de la phrase.',
        'A verb is conjugated: try putting "ne … pas" around it or changing the tense of the sentence.',
        level,
    )


def fr_g4_pronom_gen(level='medium'):
    """FR-CLASS-006 — Reconnaître le pronom."""
    return _token_select_class(
        'pronom',
        'Le pronom remplace un nom ou désigne une personne (je, tu, il, elle, on, nous, vous, ils, elles, me, la, lui, leur…).',
        'A pronoun replaces a noun or refers to a person (je, tu, il, elle, on, nous, vous, ils, elles, me, la, lui, leur…).',
        level,
    )


_GN = {
    'easy': [
        (['un', 'roman', 'passionnant'], 1),
        (['une', 'tuque', 'rouge'], 1),
        (['le', 'chien', 'noir'], 1),
        (['des', 'fleurs', 'jaunes'], 1),
        (['la', 'neige', 'blanche'], 1),
        (['mon', 'petit', 'frère'], 2),
    ],
    'medium': [
        (['les', 'petits', 'chats', 'noirs'], 2),
        (['une', 'jolie', 'tuque', 'rouge'], 2),
        (['mon', 'grand', 'frère', 'sportif'], 2),
        (['la', 'belle', 'forêt', 'enneigée'], 2),
        (['des', 'pommes', 'rouges', 'et', 'sucrées'], 1),
        (['mes', 'nouveaux', 'patins', 'blancs'], 2),
        (['cette', 'longue', 'rivière', 'calme'], 2),
    ],
    'hard': [
        (['le', 'chandail', 'rouge', 'de', 'mon', 'frère'], 1),
        (['la', 'maison', 'de', 'ma', 'grand-mère'], 1),
        (['un', 'grand', 'verre', 'de', 'lait', 'froid'], 2),
        (['les', 'bottes', 'de', 'Léa'], 1),
        (['la', 'cour', 'de', 'notre', 'école'], 1),
        (['le', 'vieux', 'chalet', 'de', 'mes', 'cousins'], 2),
    ],
}


def fr_g4_noyau_gn_gen(level='medium'):
    """FR-CLASS-011 — Identifier le noyau du groupe du nom."""
    words, head_idx = random.choice(_GN.get(level, _GN['medium']))
    head = words[head_idx]
    gn = ' '.join(words)
    tokens = [{'id': f't{i}', 'text': w} for i, w in enumerate(words)]
    prompt = 'Touche le **noyau** (le nom principal) de ce groupe du nom.'
    hint_fr = 'Le noyau du groupe du nom est le nom qu’on ne peut pas effacer; il donne son genre et son nombre au déterminant et à l’adjectif.'
    hint_en = 'The head of a noun phrase is the noun that cannot be removed; it gives its gender and number to the determiner and adjective.'
    expl_fr = f'Le noyau du groupe du nom « {gn} » est le nom **{head}** : on ne peut pas l’effacer.'
    expl_en = f'The head noun of "{gn}" is **{head}**: it cannot be removed.'
    if 'de' in words[head_idx + 1:]:
        cdn = ' '.join(words[words.index('de', head_idx + 1):])
        expl_fr += f' « {cdn} » est un complément du nom : il précise « {head} » et on peut l’effacer.'
        expl_en += f' "{cdn}" is a noun complement: it adds detail to "{head}" and can be removed.'
    return fr_tokens(prompt, tokens, [f't{head_idx}'], hint_fr, hint_en, expl_fr, expl_en,
                     multi=False, error_type='class_confusion')


def fr_g5_adverbe_preposition_gen(level='medium'):
    """FR-CLASS-007/008 — Reconnaître l’adverbe et la préposition."""
    target = random.choice(['adverbe', 'preposition'])
    if target == 'adverbe':
        return _token_select_class(
            'adverbe',
            'L’adverbe est un mot invariable qui précise un verbe, un adjectif ou un autre adverbe (souvent, très, vite, demain, lentement…).',
            'An adverb never changes form and modifies a verb, an adjective or another adverb (souvent, très, vite, demain, lentement…).',
            level,
        )
    return _token_select_class(
        'preposition',
        'La préposition est un mot invariable placé devant un groupe de mots qu’elle introduit (à, dans, sur, sous, avec, pour, vers, chez…).',
        'A preposition never changes form and introduces a group of words (à, dans, sur, sous, avec, pour, vers, chez…).',
        level,
    )


def fr_g5_conjonction_invariables_gen(level='medium'):
    """FR-CLASS-009/012/013 — Conjonctions et mots variables vs invariables."""
    if level == 'easy':
        items = [
            ('calmement', 'Mot invariable', 'C’est un adverbe : son orthographe ne change jamais.', 'It is an adverb: its spelling never changes.'),
            ('dans', 'Mot invariable', 'C’est une préposition : elle ne change jamais.', 'It is a preposition: it never changes.'),
            ('mais', 'Mot invariable', 'C’est une conjonction : elle reste toujours identique.', 'It is a conjunction: it never changes.'),
            ('toujours', 'Mot invariable', 'C’est un adverbe : il ne change jamais.', 'It is an adverb: it never changes.'),
            ('avec', 'Mot invariable', 'C’est une préposition : elle ne change jamais.', 'It is a preposition: it never changes.'),
            ('petit', 'Mot variable', 'C’est un adjectif : il varie en genre et en nombre (petite, petits, petites).', 'It is an adjective: it changes for gender and number (petite, petits, petites).'),
            ('chat', 'Mot variable', 'C’est un nom : il varie en nombre (chats).', 'It is a noun: it changes for number (chats).'),
            ('chanter', 'Mot variable', 'C’est un verbe : il se conjugue (je chante, nous chantons).', 'It is a verb: it is conjugated (je chante, nous chantons).'),
            ('cette', 'Mot variable', 'C’est un déterminant : il varie (ce, cet, cette, ces).', 'It is a determiner: it changes (ce, cet, cette, ces).'),
            ('elle', 'Mot variable', 'C’est un pronom : il varie (il, elle, ils, elles).', 'It is a pronoun: it changes (il, elle, ils, elles).'),
        ]
        word, ans, expl_fr, expl_en = random.choice(items)
        wrong = 'Mot variable' if ans == 'Mot invariable' else 'Mot invariable'
        prompt = f'Le mot **{word}** est-il un mot variable ou un mot invariable?'
        hint_fr = 'Les noms, déterminants, adjectifs, pronoms et verbes sont variables; les adverbes, prépositions et conjonctions sont invariables.'
        hint_en = 'Nouns, determiners, adjectives, pronouns and verbs change form; adverbs, prepositions and conjunctions never do.'
        return fr_mc(prompt, ans, [(wrong, 'class_confusion', expl_fr, expl_en)], hint_fr, hint_en, expl_fr, expl_en)
    return _token_select_class(
        'conjonction',
        'La conjonction est un mot invariable qui relie des mots ou des phrases (et, ou, mais, car).',
        'A conjunction never changes form and joins words or clauses (et, ou, mais, car).',
        level,
    )


def fr_g6_classer_mots_contexte_gen(level='medium'):
    """FR-CLASS-010/014 — Classer les mots en contexte (mix_match)."""
    s = random.choice(_eligible(lambda s: len({t['cls'] for t in s['tokens']}) >= 4, level))
    # A surface form that appears with two different classes in the sentence (« la » déterminant
    # and « la » pronom) would make the match ambiguous: never ask about it.
    seen = {}
    for t in s['tokens']:
        seen.setdefault(_clean(t['text']).lower(), set()).add(t['cls'])
    by_class = {}
    for t in s['tokens']:
        w = _clean(t['text'])
        if len(seen[w.lower()]) == 1 and w not in by_class.get(t['cls'], []):
            by_class.setdefault(t['cls'], []).append(w)
    distinct = [(random.choice(words), cls) for cls, words in by_class.items()]
    picked = pick_distinct(distinct, min(len(distinct), {'easy': 3, 'medium': 4, 'hard': 5}.get(level, 4)))
    extra = [c for c in CLASS_LABELS if c not in {cls for _, cls in picked}]
    all_opts = sorted({CLASS_LABELS[c] for _, c in picked} | {CLASS_LABELS[c] for c in pick_distinct(extra, 2)})
    pairs = [{'left': w, 'right': CLASS_LABELS[c], 'options': all_opts} for w, c in picked]
    prompt = f'Associe chaque mot de la phrase à sa classe de mots : « {s["text"]} »'
    hint_fr = 'Observe la place et le rôle de chaque mot : qu’est-ce qui vient devant un nom? Qu’est-ce qui se conjugue? Qu’est-ce qui ne change jamais?'
    hint_en = 'Look at each word’s position and role: what comes before a noun? What is conjugated? What never changes?'
    expl_fr = ' · '.join(f'{w} → {CLASS_LABELS[c]}' for w, c in picked)
    expl_en = ' · '.join(f'{w} → {CLASS_LABELS_EN[c]}' for w, c in picked)
    notes = s.get('notes') or {}
    for w, c in picked:
        if c in notes and f'« {w.lower()} »' in notes[c]['fr'].lower():
            expl_fr += f'. {notes[c]["fr"]}'
            expl_en += f'. {notes[c]["en"]}'
            break
    return fr_match(prompt, pairs, hint_fr, hint_en, expl_fr, expl_en)
