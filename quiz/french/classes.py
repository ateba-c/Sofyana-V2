"""
Deterministic French word-class (Classes de mots) generators (Grades 3-6, PFEQ).

All sentences come from annotated token-level data in quiz/french/data/classes_sentences.json
so words are always classified in unambiguous grammatical context. Each sentence has a
difficulty level (1 regular, 2 longer, 3 tricky: « la » pronom vs déterminant, adjectif après
le verbe, déterminant numéral…) used to make easy → hard progressive. Tokens carry a ``ref``
(head noun, modified word, introduced group, joined parts, antecedent) so every explanation
says WHY the word belongs to its class in this very sentence.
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

# Indefinite article + class (« vite » est un adverbe)
_ART = {
    'nom_commun': ('un nom commun', 'a common noun'),
    'nom_propre': ('un nom propre', 'a proper noun'),
    'determinant': ('un déterminant', 'a determiner'),
    'adjectif': ('un adjectif', 'an adjective'),
    'verbe': ('un verbe', 'a verb'),
    'pronom': ('un pronom', 'a pronoun'),
    'adverbe': ('un adverbe', 'an adverb'),
    'preposition': ('une préposition', 'a preposition'),
    'conjonction': ('une conjonction', 'a conjunction'),
}

# Short PFEQ rule recalled after the item-specific justification (FR, EN)
_RULE = {
    'nom_commun': ('Le nom commun désigne une personne, un animal, une chose ou une idée en général; on peut mettre un déterminant devant.',
                   'A common noun names a person, animal, thing or idea in general; it can take a determiner.'),
    'nom_propre': ('Le nom propre désigne une personne, un animal ou un lieu précis; il commence toujours par une majuscule.',
                   'A proper noun names one specific person, animal or place; it always starts with a capital letter.'),
    'determinant': ('Le déterminant introduit le nom, au début du groupe du nom (parfois avec un adjectif entre les deux); il reçoit le genre et le nombre du nom.',
                    'A determiner introduces the noun at the start of the noun phrase (sometimes with an adjective in between) and takes the noun’s gender and number.'),
    'adjectif': ('L’adjectif qualifie ou précise un nom; il reçoit le genre et le nombre de ce nom.',
                 'An adjective describes a noun and takes that noun’s gender and number.'),
    'verbe': ('C’est le seul mot de la phrase qui change selon la personne et le temps (je chante, nous chantons, je chanterai).',
              'It is the only word in the sentence that changes with the person and the tense (je chante, nous chantons, je chanterai).'),
    'pronom': ('Le pronom remplace un nom ou un groupe du nom, ou désigne la personne qui parle ou à qui l’on parle.',
               'A pronoun replaces a noun or noun phrase, or refers to the speaker or the listener.'),
    'adverbe': ('L’adverbe est invariable; il précise le sens d’un verbe, d’un adjectif ou d’un autre adverbe.',
                'An adverb never changes form; it adds meaning to a verb, an adjective or another adverb.'),
    'preposition': ('Les prépositions les plus fréquentes sont à, de, dans, sur, sous, avec, pour, chez et par; '
                    'le groupe qu’elles introduisent vient toujours après elles.',
                    'The most common prepositions are à, de, dans, sur, sous, avec, pour, chez and par; '
                    'the group they introduce always comes after them.'),
    'conjonction': ('La conjonction est invariable; elle relie des mots, des groupes ou des phrases qui ont le même rôle.',
                    'A conjunction never changes form; it joins words, groups or clauses that play the same role.'),
}

# Strategy hints: they guide the reasoning without listing words that could be the answer
_HINT = {
    'nom_commun': ('Le nom commun désigne quelque chose en général : on peut mettre « un », « une », « le » ou « la » devant.',
                   'A common noun names something in general: you can put "un", "une", "le" or "la" in front of it.'),
    'nom_propre': ('Le nom propre désigne une personne, un animal ou un lieu précis et prend toujours une majuscule. '
                   'Attention : le premier mot d’une phrase a aussi une majuscule, ce n’est donc pas une preuve.',
                   'A proper noun names one specific person, animal or place and always has a capital letter. '
                   'Careful: the first word of a sentence also has a capital, so that alone proves nothing.'),
    'determinant': ('Le déterminant est le petit mot placé au début du groupe du nom : il introduit le nom et en '
                    'reçoit le genre et le nombre. Un adjectif peut se glisser entre les deux.',
                    'A determiner is the small word at the start of a noun phrase: it introduces the noun and '
                    'takes its gender and number. An adjective can sit in between.'),
    'adjectif': ('L’adjectif dit comment est le nom; il peut être placé avant ou après le nom, ou après un verbe comme « est ».',
                 'An adjective tells what the noun is like; it can come before or after the noun, or after a verb such as "est".'),
    'verbe': ('Le verbe se conjugue : essaie de l’encadrer par « ne … pas » ou de changer le temps de la phrase.',
              'A verb is conjugated: try putting "ne … pas" around it or changing the tense of the sentence.'),
    'pronom': ('Le pronom remplace un nom ou un groupe du nom, ou désigne la personne qui parle ou à qui l’on parle. '
               'Attention : un petit mot placé devant un nom est un déterminant; placé devant un verbe, c’est souvent un pronom.',
               'A pronoun replaces a noun or noun phrase, or refers to the speaker or the listener. Careful: a small '
               'word right before a noun is a determiner; right before a verb, it is often a pronoun.'),
    'adverbe': ('Cherche le mot invariable qui précise un verbe, un adjectif ou un autre adverbe. Il répond '
                'souvent à « comment? », « quand? », « où? » ou « à quel point? ».',
                'Look for the word that never changes and adds meaning to a verb, an adjective or another adverb. '
                'It often answers "how?", "when?", "where?" or "how much?".'),
    'preposition': ('Cherche le petit mot invariable placé devant un groupe de mots qu’il introduit (souvent un '
                    'groupe du nom qui dit où, quand, avec qui ou pour qui).',
                    'Look for the small word that never changes and introduces the group of words after it (often '
                    'a noun phrase telling where, when, with whom or for whom).'),
    'conjonction': ('Cherche le mot invariable qui relie deux mots, deux groupes ou deux phrases qui ont le même rôle.',
                    'Look for the word that never changes and joins two words, groups or clauses that play the same role.'),
}

# Sentence levels used for each difficulty, in order of preference
_LEVELS = {'easy': (1,), 'medium': (2, 1), 'hard': (3, 2)}
_PUNCT = '.,?!;:'
_VOWELS = 'aeiouyàâäéèêëîïôöùûüh'
_OBJ_PRON = {'me', 'te', 'se', 'le', 'la', 'les', 'lui', 'leur', 'nous', 'vous'}


def _clean(text):
    return text.rstrip(_PUNCT)


def _sents():
    return filter_variant(load_data('classes_sentences.json')['sentences'])


def _eligible(pred, level, prefer=None):
    """Sentences matching pred at this level; ``prefer`` (a stricter predicate) is tried first."""
    sents = [s for s in _sents() if pred(s)]
    tries = ([prefer] if prefer else []) + [None]
    for extra in tries:
        for lv in _LEVELS.get(level, (2, 1)):
            pool = [s for s in sents if s.get('level', 2) == lv and (extra is None or extra(s))]
            if pool:
                return pool
    return sents


def _count(s, cls):
    return sum(1 for t in s['tokens'] if t['cls'] == cls)


def _neg_demo(toks, i):
    """« ne dort pas », « n’aime pas », « ne la trouve pas » for the verb token i."""
    verb = _clean(toks[i]['text']).lower()
    obj = []
    j = i - 1
    while j >= 0 and toks[j]['cls'] == 'pronom':
        j -= 1
    prons = [_clean(t['text']).lower() for t in toks[j + 1:i]]
    if len(prons) >= 2:
        obj = prons[1:]
    elif len(prons) == 1 and j >= 0 and toks[j]['cls'] in ('nom_commun', 'nom_propre', 'pronom') \
            and prons[0] in _OBJ_PRON:
        obj = prons
    first = (obj[0] if obj else verb)
    ne = 'n’' if first[0] in _VOWELS else 'ne '
    return f'{ne}{" ".join(obj + [verb])} pas'


def _why(s, i):
    """(fr, en) clause saying why token i has its class in this sentence."""
    toks = s['tokens']
    t = toks[i]
    c, w, ref = t['cls'], _clean(t['text']), t.get('ref')
    if c == 'determinant':
        return (f'il accompagne le nom « {ref} » et en reçoit le genre et le nombre',
                f'it introduces the noun "{ref}" and takes its gender and number')
    if c == 'adjectif':
        prev = [x for x in toks[:i] if x['cls'] != 'adverbe']
        after_verb = bool(prev) and prev[-1]['cls'] == 'verbe'
        fr = f'il précise le nom « {ref} » et en reçoit le genre et le nombre'
        en = f'it describes the noun "{ref}" and takes its gender and number'
        if after_verb:
            fr += f', même s’il est placé après le verbe « {_clean(prev[-1]["text"])} »'
            en += f', even though it comes after the verb "{_clean(prev[-1]["text"])}"'
        return fr, en
    if c == 'adverbe':
        rc = next((x['cls'] for x in toks if _clean(x['text']) == ref), 'verbe')
        lab = {'verbe': ('le verbe', 'the verb'), 'adjectif': ('l’adjectif', 'the adjective'),
               'adverbe': ('l’adverbe', 'the adverb')}.get(rc, ('le verbe', 'the verb'))
        return (f'il est invariable et précise {lab[0]} « {ref} »',
                f'it never changes and modifies {lab[1]} "{ref}"')
    if c == 'preposition':
        return (f'elle est invariable et introduit « {ref} »',
                f'it never changes and introduces "{ref}"')
    if c == 'conjonction':
        a, b = ref
        clauses = any(x['cls'] == 'verbe' for x in toks[:i]) and any(x['cls'] == 'verbe' for x in toks[i + 1:])
        what = (('deux phrases', 'two clauses') if clauses
                else ('deux mots', 'two words') if ' ' not in a and ' ' not in b
                else ('deux groupes de mots', 'two groups of words'))
        return (f'elle est invariable et relie {what[0]}, « {a} » et « {b} »',
                f'it never changes and joins {what[1]}, "{a}" and "{b}"')
    if c == 'pronom':
        low = w.lower()
        codes = {
            '@1s': ('il désigne la personne qui parle', 'it refers to the speaker'),
            '@1s_dat': ('il désigne la personne qui parle (il veut dire « à moi »)',
                        'it refers to the speaker (it means "to me")'),
            '@2s': ('il désigne la personne à qui l’on parle', 'it refers to the person spoken to'),
            '@1p': ('il désigne un groupe qui inclut la personne qui parle',
                    'it refers to a group that includes the speaker'),
            '@1p_dat': ('il désigne un groupe qui inclut la personne qui parle (il veut dire « à nous »)',
                        'it refers to a group that includes the speaker (it means "to us")'),
            '@2p': ('il désigne les personnes à qui l’on parle', 'it refers to the people spoken to'),
            '@3': ('il remplace une personne, un animal ou une chose dont on parle',
                   'it stands for a person, animal or thing being talked about'),
            '@on': ('il désigne des personnes sans dire lesquelles', 'it refers to people without saying who'),
            '=se': ('il est placé devant le verbe et renvoie au sujet de la phrase',
                    'it comes before the verb and refers back to the subject'),
        }
        if ref == '@3_dat':
            meaning = ('« à eux » ou « à elles »', '"to them"') if low == 'leur' else ('« à lui » ou « à elle »', '"to him" or "to her"')
            return (f'il est placé devant le verbe et veut dire {meaning[0]}',
                    f'it comes before the verb and means {meaning[1]}')
        if ref in codes:
            return codes[ref]
        if ref and ref.startswith('='):
            return f'il remplace « {ref[1:]} »', f'it stands for "{ref[1:]}"'
        return f'il remplace « {ref} »', f'it stands for "{ref}"'
    if c == 'nom_propre':
        kind = {'lieu': ('un lieu précis', 'one specific place'), 'fleuve': ('un fleuve précis', 'one specific river')}
        k = kind.get(ref, ('une personne précise', 'one specific person'))
        return (f'il désigne {k[0]} et prend une majuscule', f'it names {k[1]} and is capitalized')
    if c == 'nom_commun':
        det = next((_clean(x['text']) for x in toks if x['cls'] == 'determinant' and x.get('ref') == w), None)
        if det:
            return (f'il est accompagné du déterminant « {det.lower()} »',
                    f'it comes with the determiner "{det.lower()}"')
        return ('il désigne une chose, un moment ou une idée en général',
                'it names a thing, a time or an idea in general')
    if c == 'verbe':
        demo = _neg_demo(toks, i)
        return (f'il se conjugue; on peut l’encadrer par « ne … pas » (« {demo} »)',
                f'it is conjugated; it can be wrapped with ne … pas ("{demo}")')
    return '', ''


def _vp(s, i):
    """The _why clause without its leading pronoun: « précise le verbe « cours » » / "modifies the verb"."""
    fr, en = _why(s, i)
    for p in ('il ', 'elle '):
        if fr.startswith(p):
            fr = fr[len(p):]
    return fr, (en[3:] if en.startswith('it ') else en)


def _pron(cls):
    return 'elle' if cls in ('preposition', 'conjonction') else 'il'


def _explain(s, picks, cls):
    """Explanation for the answer tokens ``picks`` (indices) of class ``cls``."""
    words = [_clean(s['tokens'][i]['text']) for i in picks]
    art_fr, art_en = _ART[cls]
    note = (s.get('notes') or {}).get(cls)
    covered = {w for w in words if note and f'« {w.lower()} »' in note['fr'].lower()}
    if len(picks) == 1:
        fr, en = f'**{words[0]}** est {art_fr}', f'**{words[0]}** is {art_en}'
        if words[0] in covered:
            fr, en = f'{fr}. {note["fr"]}', f'{en}. {note["en"]}'
        else:
            vf, ve = _vp(s, picks[0])
            fr, en = f'{fr} : {_pron(cls)} {vf}.', f'{en}: it {ve}.'
    else:
        plur = _TARGET[cls][1].split('**')[1]
        listed = ', '.join(f'« {w} »' for w in words)
        fr = f'Il y a {len(words)} {plur} : **{listed}**.'
        en = f'There are {len(words)} {_TARGET[cls][2]}: **{", ".join(words)}**.'
        for i, w in zip(picks, words):
            if w not in covered:
                vf, ve = _vp(s, i)
                fr += f' « {w} » {vf}.'
                en += f' "{w}" {ve}.'
        if covered:
            fr, en = f'{fr} {note["fr"]}', f'{en} {note["en"]}'
    return f'{fr} {_RULE[cls][0]}', f'{en} {_RULE[cls][1]}'


def _token_select_class(target_cls, level='medium', prefer=None, hint=None):
    s = random.choice(_eligible(lambda s: any(t['cls'] == target_cls for t in s['tokens']), level, prefer))
    tokens = [{'id': f't{i}', 'text': t['text']} for i, t in enumerate(s['tokens'])]
    picks = [i for i, t in enumerate(s['tokens']) if t['cls'] == target_cls]
    sing, plur, _ = _TARGET[target_cls]
    one = len(picks) == 1
    prompt = f'Touche {sing if one else plur} dans cette phrase.'
    expl_fr, expl_en = _explain(s, picks, target_cls)
    hint_fr, hint_en = hint or _HINT[target_cls]
    return fr_tokens(prompt, tokens, [f't{i}' for i in picks], hint_fr, hint_en, expl_fr, expl_en,
                     multi=not one, error_type='class_confusion')


def _nom_mc(word, ans, why_fr, why_en, context=None):
    wrong = 'Nom commun' if ans == 'Nom propre' else 'Nom propre'
    prompt = (f'Dans la phrase « {context} », le mot **{word}** est-il un nom commun ou un nom propre?' if context
              else f'Le mot **{word}** est-il un nom commun ou un nom propre?')
    expl_fr = f'**{word}** est un {ans.lower()} : {why_fr}'
    expl_en = f'**{word}** is a {"proper" if ans == "Nom propre" else "common"} noun: {why_en}'
    hint_fr = ('Demande-toi si le mot désigne une personne, un animal ou un lieu précis, ou bien n’importe lequel. '
               'Attention : le premier mot d’une phrase prend toujours une majuscule.')
    hint_en = ('Ask yourself whether the word names one specific person, animal or place, or any one at all. '
               'Careful: the first word of a sentence always has a capital letter.')
    return fr_mc(prompt, ans, [(wrong, 'class_confusion', expl_fr, expl_en)], hint_fr, hint_en, expl_fr, expl_en)


_NOM_EASY = [
    ('Montréal', 'Nom propre', 'c’est le nom d’une ville précise, il prend une majuscule.', 'it names one specific city, so it is capitalized.', None),
    ('Gaspésie', 'Nom propre', 'c’est le nom d’une région précise du Québec, elle prend une majuscule.', 'it names one specific region of Québec, so it is capitalized.', None),
    ('Léa', 'Nom propre', 'c’est le prénom d’une personne précise, il prend une majuscule.', 'it is the first name of one specific person, so it is capitalized.', None),
    ('Saint-Laurent', 'Nom propre', 'c’est le nom d’un fleuve précis, il prend une majuscule.', 'it names one specific river, so it is capitalized.', None),
    ('Canada', 'Nom propre', 'c’est le nom d’un pays précis, il prend une majuscule.', 'it names one specific country, so it is capitalized.', None),
    ('rivière', 'Nom commun', 'il désigne n’importe quelle rivière; on peut dire « une rivière ».', 'it names any river: "une rivière".', None),
    ('école', 'Nom commun', 'il désigne n’importe quelle école; on peut dire « une école ».', 'it names any school: "une école".', None),
    ('forêt', 'Nom commun', 'il désigne n’importe quelle forêt; on peut dire « une forêt ».', 'it names any forest: "une forêt".', None),
    ('patinoire', 'Nom commun', 'il désigne n’importe quelle patinoire; on peut dire « une patinoire ».', 'it names any skating rink: "une patinoire".', None),
    ('ville', 'Nom commun', 'il désigne n’importe quelle ville; on peut dire « une ville ».', 'it names any city: "une ville".', None),
    ('Mardi', 'Nom commun', 'les jours de la semaine sont des noms communs. Ici, la majuscule vient seulement du début de la phrase.',
     'days of the week are common nouns in French. Here the capital only comes from the start of the sentence.',
     'Mardi, nous irons à la piscine.'),
    ('Juillet', 'Nom commun', 'les mois de l’année sont des noms communs. Ici, la majuscule vient seulement du début de la phrase.',
     'months are common nouns in French. Here the capital only comes from the start of the sentence.',
     'Juillet est le mois de mes vacances.'),
    ('Gatineau', 'Nom propre', 'c’est le nom d’une ville précise; il garde sa majuscule même au milieu de la phrase.',
     'it names one specific city; it keeps its capital even in the middle of the sentence.',
     'Samedi, nous irons à Gatineau.'),
]


def fr_g3_nom_commun_propre_gen(level='medium'):
    """FR-CLASS-001/002 — Reconnaître le nom commun et le nom propre."""
    if level == 'easy':
        return _nom_mc(*random.choice(_NOM_EASY))
    target = 'nom_propre' if random.random() < 0.45 else 'nom_commun'
    prefer = None
    if target == 'nom_propre' and level == 'hard':
        # the proper noun is never simply the capitalized first word
        prefer = lambda s: s['tokens'][0]['cls'] != 'nom_propre'
    return _token_select_class(target, level, prefer)


def fr_g3_determinant_gen(level='medium'):
    """FR-CLASS-003 — Reconnaître le déterminant."""
    return _token_select_class('determinant', level)


def fr_g3_adjectif_gen(level='medium'):
    """FR-CLASS-004 — Reconnaître l’adjectif."""
    return _token_select_class('adjectif', level)


def fr_g3_verbe_classe_gen(level='medium'):
    """FR-CLASS-005 — Reconnaître le verbe dans une phrase."""
    return _token_select_class('verbe', level)


def fr_g4_pronom_gen(level='medium'):
    """FR-CLASS-006 — Reconnaître le pronom."""
    prefer = None
    if level == 'medium':   # the pronoun is not simply the first word
        prefer = lambda s: s['tokens'][0]['cls'] != 'pronom'
    return _token_select_class('pronom', level, prefer)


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
    other = 'preposition' if target == 'adverbe' else 'adverbe'
    if level == 'easy':        # one target, no word of the other class to confuse it with
        prefer = lambda s: _count(s, target) == 1 and _count(s, other) == 0
    elif level == 'medium':    # one target next to a word of the other class
        prefer = lambda s: _count(s, target) == 1 and _count(s, other) >= 1
    else:                      # several targets, or a target among the other class
        prefer = lambda s: _count(s, other) >= 1 or _count(s, target) >= 2
    return _token_select_class(target, level, prefer)


# Words whose form never changes although their class is variable (chaque, trois, pronoun leur…):
# kept out of the « mots invariables » task so the class rule gives the only defensible answer.
_FORM_INVARIABLE = {'chaque', 'trois', 'quelques', 'leur', 'se', 'on'}


def _invariables_gen(level):
    def ok(s):
        words = {_clean(t['text']).lower() for t in s['tokens']}
        inv = [t for t in s['tokens'] if t['cls'] in ('adverbe', 'preposition', 'conjonction')]
        return len(inv) >= 2 and not (words & _FORM_INVARIABLE)
    s = random.choice(_eligible(ok, level))
    tokens = [{'id': f't{i}', 'text': t['text']} for i, t in enumerate(s['tokens'])]
    picks = [i for i, t in enumerate(s['tokens']) if t['cls'] in ('adverbe', 'preposition', 'conjonction')]
    words = [_clean(s['tokens'][i]['text']) for i in picks]
    parts_fr = [f'« {w} » est {_ART[s["tokens"][i]["cls"]][0]}' for i, w in zip(picks, words)]
    parts_en = [f'"{w}" is {_ART[s["tokens"][i]["cls"]][1]}' for i, w in zip(picks, words)]
    expl_fr = (f'Les mots invariables de cette phrase sont **{", ".join(words)}** : ' + '; '.join(parts_fr)
               + '. Les adverbes, les prépositions et les conjonctions ne changent jamais de forme. Les noms, '
               'les déterminants, les adjectifs, les pronoms et les verbes sont des mots variables.')
    expl_en = (f'The invariable words are **{", ".join(words)}**: ' + '; '.join(parts_en)
               + '. Adverbs, prepositions and conjunctions never change form. Nouns, determiners, adjectives, '
               'pronouns and verbs are variable words.')
    hint_fr = ('Les noms, les déterminants, les adjectifs, les pronoms et les verbes sont variables. Cherche les mots '
               'qui ne changent jamais de forme : les adverbes, les prépositions et les conjonctions.')
    hint_en = ('Nouns, determiners, adjectives, pronouns and verbs are variable. Look for the words that never '
               'change form: adverbs, prepositions and conjunctions.')
    return fr_tokens('Touche tous les **mots invariables** dans cette phrase.', tokens, [f't{i}' for i in picks],
                     hint_fr, hint_en, expl_fr, expl_en, multi=True, error_type='class_confusion')


_VAR_EASY = [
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


def fr_g5_conjonction_invariables_gen(level='medium'):
    """FR-CLASS-009/012/013 — Conjonctions et mots variables vs invariables."""
    if level == 'easy':
        word, ans, why_fr, why_en = random.choice(_VAR_EASY)
        wrong = 'Mot variable' if ans == 'Mot invariable' else 'Mot invariable'
        expl_fr = f'**{word}** est un {ans.lower()}. {why_fr}'
        expl_en = f'**{word}** is {"an invariable" if ans == "Mot invariable" else "a variable"} word. {why_en}'
        prompt = f'Le mot **{word}** est-il un mot variable ou un mot invariable?'
        hint_fr = 'Les noms, déterminants, adjectifs, pronoms et verbes sont variables; les adverbes, prépositions et conjonctions sont invariables.'
        hint_en = 'Nouns, determiners, adjectives, pronouns and verbs change form; adverbs, prepositions and conjunctions never do.'
        return fr_mc(prompt, ans, [(wrong, 'class_confusion', expl_fr, expl_en)], hint_fr, hint_en, expl_fr, expl_en)
    if level == 'hard' and random.random() < 0.5:
        return _invariables_gen(level)
    return _token_select_class('conjonction', level)


# Short identification questions for the mix & match hint, per class present in the item
_ASK = {
    'nom_commun': ('Quel mot désigne quelque chose en général?', 'Which word names something in general?'),
    'nom_propre': ('Quel mot désigne une personne ou un lieu précis (la majuscule du début de phrase ne compte pas)?',
                   'Which word names one specific person or place (the capital at the start of a sentence does not count)?'),
    'determinant': ('Quel mot introduit un nom, au début du groupe du nom?', 'Which word introduces a noun at the start of the noun phrase?'),
    'adjectif': ('Quel mot précise un nom et s’accorde avec lui?', 'Which word describes a noun and agrees with it?'),
    'verbe': ('Quel mot peut-on encadrer par « ne … pas »?', 'Which word can be wrapped with "ne … pas"?'),
    'pronom': ('Quel mot remplace un nom ou désigne la personne qui parle ou à qui l’on parle?',
               'Which word replaces a noun or refers to the speaker or listener?'),
    'adverbe': ('Quel mot invariable précise un verbe, un adjectif ou un adverbe?', 'Which word never changes and modifies a verb, adjective or adverb?'),
    'preposition': ('Quel mot invariable introduit un groupe de mots?', 'Which word never changes and introduces a group of words?'),
    'conjonction': ('Quel mot invariable relie deux mots ou deux phrases?', 'Which word never changes and joins two words or clauses?'),
}


def fr_g6_classer_mots_contexte_gen(level='medium'):
    """FR-CLASS-010/014 — Classer les mots en contexte (mix_match)."""
    s = random.choice(_eligible(lambda s: len({t['cls'] for t in s['tokens']}) >= 4, level))
    # A surface form that appears with two different classes in the sentence (« la » déterminant
    # and « la » pronom) would make the match ambiguous: never ask about it.
    seen = {}
    for t in s['tokens']:
        seen.setdefault(_clean(t['text']).lower(), set()).add(t['cls'])
    by_class = {}
    for i, t in enumerate(s['tokens']):
        w = _clean(t['text'])
        if len(seen[w.lower()]) == 1 and w not in [x for x, _ in by_class.get(t['cls'], [])]:
            by_class.setdefault(t['cls'], []).append((w, i))
    distinct = [(random.choice(items), cls) for cls, items in by_class.items()]
    picked = pick_distinct(distinct, min(len(distinct), {'easy': 3, 'medium': 4, 'hard': 5}.get(level, 4)))
    extra = [c for c in CLASS_LABELS if c not in {cls for _, cls in picked}]
    all_opts = sorted({CLASS_LABELS[c] for _, c in picked} | {CLASS_LABELS[c] for c in pick_distinct(extra, 2)})
    pairs = [{'left': w, 'right': CLASS_LABELS[c], 'options': all_opts} for (w, _), c in picked]
    prompt = f'Associe chacun des mots proposés à sa classe de mots. Phrase : « {s["text"]} »'
    order = [c for c in CLASS_LABELS if c in {cls for _, cls in picked}]
    hint_fr = 'Observe le rôle de chaque mot dans la phrase. ' + ' '.join(_ASK[c][0] for c in order)
    hint_en = 'Look at the role of each word in the sentence. ' + ' '.join(_ASK[c][1] for c in order)
    expl_fr, expl_en = [], []
    notes, used = s.get('notes') or {}, set()
    for (w, i), c in picked:
        note = notes.get(c)
        if note and f'« {w.lower()} »' in note['fr'].lower():
            # the curated note explains this word (homograph, attribut, « la » pronom…)
            expl_fr.append(f'**{w}** est {_ART[c][0]}.' + ('' if c in used else ' ' + note['fr']))
            expl_en.append(f'**{w}** is {_ART[c][1]}.' + ('' if c in used else ' ' + note['en']))
            used.add(c)
            continue
        vf, ve = _vp(s, i)
        expl_fr.append(f'**{w}** est {_ART[c][0]} : {_pron(c)} {vf}.')
        expl_en.append(f'**{w}** is {_ART[c][1]}: it {ve}.')
    return fr_match(prompt, pairs, hint_fr, hint_en, ' '.join(expl_fr), ' '.join(expl_en))
