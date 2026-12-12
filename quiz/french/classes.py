"""
Deterministic French word-class (Classes de mots) generators (Grades 3-6, PFEQ).

All sentences come from annotated token-level data in quiz/french/data/classes_sentences.json
so words are always classified in unambiguous grammatical context.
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


def _sents():
    return filter_variant(load_data('classes_sentences.json')['sentences'])


def _token_select_class(target_cls, label_fr, hint_fr, hint_en, level='medium'):
    eligible = [s for s in _sents() if any(t['cls'] == target_cls for t in s['tokens'])]
    s = random.choice(eligible)
    tokens = [{'id': f't{i}', 'text': t['text']} for i, t in enumerate(s['tokens'])]
    ids = [f't{i}' for i, t in enumerate(s['tokens']) if t['cls'] == target_cls]
    words = [t['text'].rstrip('.,?!') for t in s['tokens'] if t['cls'] == target_cls]
    prompt = (f'Touche le **{label_fr}** dans cette phrase.' if len(ids) == 1
              else f'Touche tous les **{label_fr}s** dans cette phrase.')
    expl_fr = f'Dans cette phrase : **{", ".join(words)}**.'
    expl_en = f'In this sentence: **{", ".join(words)}**.'
    return fr_tokens(prompt, tokens, ids, hint_fr, hint_en, expl_fr, expl_en,
                     multi=len(ids) > 1, error_type='class_confusion')


def fr_g3_nom_commun_propre_gen(level='medium'):
    """FR-CLASS-001/002 — Reconnaître le nom commun et le nom propre."""
    if level == 'easy':
        items = [
            ('Montréal', 'Nom propre', 'C’est le nom précis d’une ville (majuscule).', 'Specific city name (capitalized).'),
            ('Québec', 'Nom propre', 'C’est le nom précis d’une province ou d’une ville.', 'Specific province/city name.'),
            ('Léa', 'Nom propre', 'C’est le prénom précis d’une personne.', 'A person’s first name.'),
            ('Saint-Laurent', 'Nom propre', 'C’est le nom précis d’un fleuve.', 'Specific river name.'),
            ('rivière', 'Nom commun', 'Il désigne n’importe quelle rivière (on peut dire « une rivière »).', 'General noun ("une rivière").'),
            ('école', 'Nom commun', 'Il désigne n’importe quelle école (on peut dire « une école »).', 'General noun ("une école").'),
            ('forêt', 'Nom commun', 'On peut mettre « une » devant « forêt ».', 'General noun ("une forêt").'),
            ('patinoire', 'Nom commun', 'On peut mettre « une » devant « patinoire ».', 'General noun ("une patinoire").'),
        ]
        word, ans, expl_fr, expl_en = random.choice(items)
        wrong = 'Nom commun' if ans == 'Nom propre' else 'Nom propre'
        prompt = f'Le mot **{word}** est-il un nom commun ou un nom propre?'
        hint_fr = 'Le nom propre désigne une personne ou un lieu précis et commence toujours par une majuscule.'
        hint_en = 'A proper noun names a specific person/place and starts with a capital letter.'
        return fr_mc(prompt, ans, [(wrong, 'class_confusion', expl_fr, expl_en)], hint_fr, hint_en, expl_fr, expl_en)
    return _token_select_class(
        'nom_propre' if random.random() < 0.45 else 'nom_commun',
        'nom',
        'Un nom désigne une personne, un animal, un lieu ou une chose.',
        'A noun names a person, animal, place, or thing.',
        level,
    )


def fr_g3_determinant_gen(level='medium'):
    """FR-CLASS-003 — Reconnaître le déterminant."""
    return _token_select_class(
        'determinant', 'déterminant',
        'Le déterminant est placé devant le nom (le, la, les, un, une, des, mon, cette…).',
        'A determiner comes before a noun (le, la, les, un, une, des, mon, cette…).',
        level,
    )


def fr_g3_adjectif_gen(level='medium'):
    """FR-CLASS-004 — Reconnaître l’adjectif."""
    return _token_select_class(
        'adjectif', 'adjectif',
        'L’adjectif précise ou qualifie un nom et s’accorde avec lui.',
        'An adjective describes a noun and agrees with it in gender and number.',
        level,
    )


def fr_g3_verbe_classe_gen(level='medium'):
    """FR-CLASS-005 — Reconnaître le verbe dans une phrase."""
    return _token_select_class(
        'verbe', 'verbe',
        'Le verbe exprime une action ou un état et change selon le temps ou la personne.',
        'A verb expresses an action or state and changes with tense or subject.',
        level,
    )


def fr_g4_pronom_gen(level='medium'):
    """FR-CLASS-006 — Reconnaître le pronom."""
    return _token_select_class(
        'pronom', 'pronom',
        'Le pronom remplace un nom ou un groupe du nom (je, tu, il, elle, nous, vous, ils, elles).',
        'A pronoun replaces a noun or noun phrase (je, tu, il, elle, nous, vous, ils, elles).',
        level,
    )


def fr_g4_noyau_gn_gen(level='medium'):
    """FR-CLASS-011 — Identifier le noyau du groupe du nom."""
    gns = [
        (['les', 'petits', 'chats', 'noirs'], 2, 'chats'),
        (['une', 'jolie', 'tuque', 'rouge'], 2, 'tuque'),
        (['mon', 'grand', 'frère', 'sportif'], 2, 'frère'),
        (['un', 'roman', 'passionnant'], 1, 'roman'),
        (['la', 'belle', 'forêt', 'enneigée'], 2, 'forêt'),
        (['des', 'pommes', 'rouges', 'sucrées'], 1, 'pommes'),
        (['mes', 'nouveaux', 'patins', 'blancs'], 2, 'patins'),
        (['cette', 'longue', 'rivière', 'calme'], 2, 'rivière'),
    ]
    words, head_idx, head = random.choice(gns)
    tokens = [{'id': f't{i}', 'text': w} for i, w in enumerate(words)]
    prompt = 'Touche le **noyau** (le nom principal) de ce groupe du nom.'
    hint_fr = 'Le noyau du groupe du nom est le nom donneur d’accord qu’on ne peut pas effacer.'
    hint_en = 'The head of a noun phrase (noyau du GN) is the main noun that cannot be deleted.'
    expl_fr = f'Le noyau du groupe du nom « {" ".join(words)} » est le nom **{head}**.'
    expl_en = f'The head noun of "{" ".join(words)}" is **{head}**.'
    return fr_tokens(prompt, tokens, [f't{head_idx}'], hint_fr, hint_en, expl_fr, expl_en,
                     multi=False, error_type='class_confusion')


def fr_g5_adverbe_preposition_gen(level='medium'):
    """FR-CLASS-007/008 — Reconnaître l’adverbe et la préposition."""
    target = random.choice(['adverbe', 'preposition'])
    if target == 'adverbe':
        return _token_select_class(
            'adverbe', 'adverbe',
            'L’adverbe est un mot invariable qui modifie un verbe ou un adjectif (souvent en -ment, toujours, vite…).',
            'An adverb is an invariable word modifying a verb or adjective (souvent, toujours, calmement…).',
            level,
        )
    return _token_select_class(
        'preposition', 'préposition',
        'La préposition est un mot invariable qui introduit un complément (dans, sur, sous, avec, avant, en…).',
        'A preposition is an invariable word introducing a complement (dans, sur, sous, avec, avant, en…).',
        level,
    )


def fr_g5_conjonction_invariables_gen(level='medium'):
    """FR-CLASS-009/012/013 — Conjonctions et mots variables vs invariables."""
    if level == 'easy':
        items = [
            ('calmement', 'Mot invariable', 'C’est un adverbe : son orthographe ne change jamais.', 'Adverbs are invariable.'),
            ('dans', 'Mot invariable', 'C’est une préposition : elle ne s’accorde jamais.', 'Prepositions are invariable.'),
            ('mais', 'Mot invariable', 'C’est une conjonction : elle reste toujours identique.', 'Conjunctions are invariable.'),
            ('toujours', 'Mot invariable', 'C’est un adverbe invariable.', 'Invariable adverb.'),
            ('petit', 'Mot variable', 'C’est un adjectif : il varie (petite, petits, petites).', 'Adjectives vary in gender/number.'),
            ('chat', 'Mot variable', 'C’est un nom : il varie au pluriel (chats).', 'Nouns vary in number.'),
            ('chanter', 'Mot variable', 'C’est un verbe : il se conjugue.', 'Verbs conjugate.'),
            ('cette', 'Mot variable', 'C’est un déterminant : il varie (ce, cet, cette, ces).', 'Determiners vary.'),
        ]
        word, ans, expl_fr, expl_en = random.choice(items)
        wrong = 'Mot variable' if ans == 'Mot invariable' else 'Mot invariable'
        prompt = f'Le mot **{word}** est-il un mot variable ou un mot invariable?'
        hint_fr = 'Un mot variable peut changer selon le genre, le nombre ou la personne (nom, déterminant, adjectif, pronom, verbe).'
        hint_en = 'Variable words change for gender/number/person; adverbs, prepositions and conjunctions are invariable.'
        return fr_mc(prompt, ans, [(wrong, 'class_confusion', expl_fr, expl_en)], hint_fr, hint_en, expl_fr, expl_en)
    return _token_select_class(
        'conjonction', 'conjonction',
        'La conjonction est un mot invariable qui relie des mots ou des phrases (et, mais, car, ou, donc…).',
        'A conjunction links words or clauses (et, mais, car, ou, donc…).',
        level,
    )


def fr_g6_classer_mots_contexte_gen(level='medium'):
    """FR-CLASS-010/014 — Classer les mots en contexte (mix_match)."""
    s = random.choice(_sents())
    # Pick 3–4 tokens with distinct surface labels AND distinct word classes (clean 1-to-1 matching)
    by_class = {}
    for t in s['tokens']:
        clean = t['text'].rstrip('.,?!')
        cls_lbl = CLASS_LABELS[t['cls']]
        by_class.setdefault(cls_lbl, []).append(clean)
    distinct_pairs = [(random.choice(words), cls_lbl) for cls_lbl, words in by_class.items()]
    picked = pick_distinct(distinct_pairs, min(len(distinct_pairs), 3 if level == 'easy' else 4))
    all_opts = sorted({r for _, r in picked} | set(pick_distinct(list(CLASS_LABELS.values()), 2)))
    pairs = [{'left': w, 'right': cls_lbl, 'options': all_opts} for w, cls_lbl in picked]
    prompt = f'Associe chaque mot de la phrase à sa classe de mots : « {s["text"]} »'
    hint_fr = 'Observe la place et le rôle de chaque mot dans la phrase.'
    hint_en = 'Look at each word’s position and role in the sentence.'
    expl_fr = ' · '.join(f'{w} → {c}' for w, c in picked)
    expl_en = expl_fr
    return fr_match(prompt, pairs, hint_fr, hint_en, expl_fr, expl_en)
