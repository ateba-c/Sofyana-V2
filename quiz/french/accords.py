"""
Deterministic French agreement (Accords) generators (Grades 3-6, PFEQ).

Uses curated noun & adjective tables from quiz/french/data/lexicon.json with
explicit gender/number features and donneur/receveur explanations. Nouns list the
adjectives they combine with naturally (``adjs``) so no generated noun phrase is
nonsensical, and adjectives carry their usual position (``pos``: before/after the noun).
"""
import itertools
import random

from .kit import fr_mc, fr_typed, pick_distinct
from .variant import filter_variant, load_data

_KEEP_CIRCUMFLEX = {'dû', 'mûr', 'mûre', 'mûrs', 'mûres', 'sûr', 'sûre', 'sûrs', 'sûres', 'jeûne', 'jeûnes'}


def _with_rectified(form):
    """Accepted spellings: the traditional one first, plus the 1990 rectified one (î/û → i/u), taught in Québec."""
    if form in _KEEP_CIRCUMFLEX or not any(c in form for c in 'îû'):
        return [form]
    return [form, form.replace('î', 'i').replace('û', 'u')]


# Elision before a vowel or a mute h. 'hibou' has an h aspiré (le hibou, ce hibou), so it is not
# listed; the mute-h words of the lexicon are listed by their beginning.
_VOWELS = 'aeiouyéèêëàâîïôûœ'
_H_MUET = ('histoire', 'horloge', 'heure', 'heureu', 'hiver', 'herbe')

_G_FR = {'m': 'masculin', 'f': 'féminin'}
_N_FR = {'sg': 'singulier', 'pl': 'pluriel'}
_G_EN = {'m': 'masculine', 'f': 'feminine'}
_N_EN = {'sg': 'singular', 'pl': 'plural'}


def _lex():
    data = load_data('lexicon.json')
    nouns, adjs = filter_variant(data['nouns']), filter_variant(data['adjectives'])
    return nouns, adjs


def _adj_by_ms(adjs):
    return {a['ms']: a for a in adjs}


def _pairs(nouns, adjs, adj_filter=None, noun_filter=None):
    """All natural (noun, adjective) pairs, in deterministic order."""
    by_ms = _adj_by_ms(adjs)
    out = []
    for n in nouns:
        if noun_filter and not noun_filter(n):
            continue
        for ms in n.get('adjs', []):
            a = by_ms.get(ms)
            if a is None or (adj_filter and not adj_filter(a)):
                continue
            out.append((n, a))
    return out


def _adj_form(adj, gender, number):
    key = ('m' if gender == 'm' else 'f') + ('s' if number == 'sg' else 'p')
    return adj[key]


def _starts_vowel(word):
    w = (word or '').lower()
    return bool(w) and (w[0] in _VOWELS or w.startswith(_H_MUET))


def _gn_article(noun, number, definite=True):
    if number == 'pl':
        return 'les' if definite else 'des'
    return noun['det_sg'] if definite else noun['det_indef']


def _join_det(det, word):
    return f'{det}{word}' if det.endswith('’') else f'{det} {word}'


def _noun_form(noun, number):
    return noun['sg'] if number == 'sg' else noun['pl']


def _def_det(gender, number, next_word):
    if number == 'pl':
        return 'les'
    if _starts_vowel(next_word):
        return 'l’'
    return 'le' if gender == 'm' else 'la'


def _gn_words(noun_w, adj_w, adj):
    return [adj_w, noun_w] if adj.get('pos') == 'pre' else [noun_w, adj_w]


def _gn_string(det, words):
    return _join_det(det, ' '.join(words))


def _cap(s):
    return s[:1].upper() + s[1:]


# ── Grade 3 ──────────────────────────────────────────────────────────────────

def _agr_code(gender_wrong, number_wrong):
    """Error code of a wrong agreement: gender, number or both."""
    if gender_wrong and number_wrong:
        return 'agr_gender_number'
    return 'agr_gender' if gender_wrong else 'agr_number'


def _one_gender(nouns):
    """Nouns whose gender can be found without context (no « le livre / la livre »)."""
    return [n for n in nouns if not n.get('two_genders')]


def _pl_mark(noun):
    """The plural mark seen at the end of the plural noun, or '' if it does not change."""
    if noun['sg'] == noun['pl']:
        return ''
    return '-x' if noun['pl'].endswith('x') else '-s'


def fr_g3_genre_nombre_nom_gen(level='medium'):
    """FR-AGR-001/002 — Identifier le genre et le nombre du nom."""
    nouns, _ = _lex()
    n = random.choice(_one_gender(nouns))
    number = random.choice(['sg', 'pl'])
    word = _noun_form(n, number)
    if level == 'hard':
        # The determiner no longer shows the gender (les, leurs, leur, l’): the child must know it.
        if number == 'pl':
            det = random.choice(['les', 'leurs', 'mes'])
        else:
            det = 'l’' if n['det_sg'] == 'l’' else 'leur'
    else:
        det = _gn_article(n, number, definite=(number == 'pl' or n['det_sg'] != 'l’'))
    phrase = _join_det(det, word)
    g, g_ans = n['gender'], _G_FR[n['gender']]
    test = f'{n["det_indef"]} {n["sg"]}'
    other_test = f'{"une" if g == "m" else "un"} {n["sg"]}'
    if level == 'easy':
        ans = _cap(g_ans)
        wrong = 'Féminin' if g == 'm' else 'Masculin'
        prompt = f'Quel est le **genre** du nom dans le groupe du nom **{phrase}**?'
        hint_fr = f'Essaie de dire « un {n["sg"]} » et « une {n["sg"]} » : lequel se dit bien?'
        hint_en = f'Try saying "un {n["sg"]}" (masculine) and "une {n["sg"]}" (feminine): which one sounds right?'
        expl_fr = (f'On dit « {test} » et non « {other_test} » : le nom « {word} » est **{g_ans}**. '
                   'Le genre du nom ne change pas : c’est lui qui le donne au déterminant.')
        expl_en = (f'We say "{test}", not "{other_test}", so the noun "{word}" is **{_G_EN[g]}**. '
                   'A noun’s gender never changes: the noun passes it on to the determiner.')
        return fr_mc(prompt, ans, [(wrong, 'agr_gender', f'On ne dit pas « {other_test} », mais « {test} ».',
                                    f'We do not say "{other_test}", but "{test}".')],
                     hint_fr, hint_en, expl_fr, expl_en)

    nb = _N_FR[number]
    ans = f'{_cap(g_ans)} {nb}'
    all_opts = [('m', 'sg'), ('f', 'sg'), ('m', 'pl'), ('f', 'pl')]
    prompt = f'Indique le **genre** et le **nombre** du nom dans le groupe du nom **{phrase}**.'
    if level == 'hard':
        hint_fr = (f'Ici, le déterminant ne montre pas le genre : essaie « un {n["sg"]} » ou « une {n["sg"]} ». '
                   'Pour le nombre, observe bien la fin du déterminant et celle du nom.')
        hint_en = (f'Here the determiner does not show the gender: try "un {n["sg"]}" or "une {n["sg"]}". '
                   'For the number, look closely at how the determiner and the noun end.')
    else:
        hint_fr = (f'Pour le genre, essaie « un {n["sg"]} » ou « une {n["sg"]} ». '
                   'Pour le nombre, regarde le déterminant : un seul ou plusieurs?')
        hint_en = (f'For gender, try "un {n["sg"]}" or "une {n["sg"]}". '
                   'For number, look at the determiner: one or several?')
    # Why this number, shown on THIS group.
    if n['sg'] == n['pl']:
        nb_fr = (f'le nom « {word} » s’écrit de la même façon au singulier et au pluriel ; c’est le déterminant '
                 f'« {det} » qui montre qu’il y en a {"un seul" if number == "sg" else "plusieurs"}.')
        nb_en = (f'"{word}" is spelled the same in the singular and the plural; the determiner "{det}" shows '
                 f'{"one" if number == "sg" else "several"}.')
    elif number == 'pl':
        nb_fr = f'le déterminant « {det} » indique plusieurs, et le nom porte la marque du pluriel ({_pl_mark(n)}).'
        nb_en = f'the determiner "{det}" shows several, and the noun has the plural mark ({_pl_mark(n)}).'
    elif det == 'leur':
        nb_fr = '« leur », sans -s, indique un seul, et le nom n’a pas de marque du pluriel.'
        nb_en = '"leur" without -s means one, and the noun has no plural mark.'
    else:
        nb_fr = f'le déterminant « {det} » indique un seul, et le nom n’a pas de marque du pluriel.'
        nb_en = f'the determiner "{det}" shows one, and the noun has no plural mark.'
    expl_fr = (f'Genre : on dit « {test} », donc le nom est {g_ans}. Nombre : {nb_fr} '
               f'Le nom « {word} » est donc **{ans.lower()}**.')
    expl_en = (f'Gender: we say "{test}", so the noun is {_G_EN[g]}. Number: {nb_en} '
               f'So "{word}" is **{_G_EN[g]} {_N_EN[number]}**.')
    distractors = []
    for og, on in all_opts:
        if (og, on) == (g, number):
            continue
        g_wrong, n_wrong = og != g, on != number
        fb_fr = ' '.join(([f'On dit « {test} » : le nom est {g_ans}.'] if g_wrong else [])
                         + ([_cap(nb_fr)] if n_wrong else []))
        fb_en = ' '.join(([f'We say "{test}": the noun is {_G_EN[g]}.'] if g_wrong else [])
                         + ([f'The noun is {_N_EN[number]}.'] if n_wrong else []))
        distractors.append((f'{_cap(_G_FR[og])} {_N_FR[on]}', _agr_code(g_wrong, n_wrong), fb_fr, fb_en))
    return fr_mc(prompt, ans, distractors, hint_fr, hint_en, expl_fr, expl_en)


def _fem_frame(adj, nouns, plural=False):
    """A natural feminine noun phrase frame for this adjective, e.g. 'une tuque ___' / 'les ___ fleurs'."""
    fem = [n for n in nouns if n['gender'] == 'f' and adj['ms'] in n.get('adjs', [])]
    n = random.choice(fem)
    if plural:
        det, noun_w = 'les', n['pl']
    else:
        det, noun_w = 'une', n['sg']
    if adj.get('pos') == 'pre':
        return f'{det} ___ {noun_w}', n
    return f'{det} {noun_w} ___', n


def fr_g3_feminin_regulier_gen(level='medium'):
    """FR-AGR-003 — Former le féminin régulier (+e)."""
    nouns, adjs = _lex()
    adj = random.choice([a for a in adjs if a['regular']
                         and any(n['gender'] == 'f' and a['ms'] in n.get('adjs', []) for n in nouns)])
    plural = level == 'hard'
    frame, n = _fem_frame(adj, nouns, plural=plural)
    target = adj['fp'] if plural else adj['fs']
    noun_w = n['pl'] if plural else n['sg']
    filled = frame.replace('___', target)
    verb = 'Choisis' if level == 'easy' else 'Écris'
    if plural:
        prompt = f'{verb} l’adjectif **{adj["ms"]}** au féminin pluriel : {frame}.'
        hint_fr = 'Le nom est féminin et pluriel : forme d’abord le féminin de l’adjectif, puis ajoute la marque du pluriel.'
        hint_en = 'The noun is feminine and plural: first make the adjective feminine, then add the plural mark.'
        expl_fr = (f'Le nom « {noun_w} » est féminin pluriel : l’adjectif receveur prend un -e pour le féminin, '
                   f'puis un -s pour le pluriel. « {adj["ms"]} » devient **{target}** ({filled}).')
        expl_en = (f'The noun "{noun_w}" is feminine plural: the adjective takes -e for the feminine, then -s for '
                   f'the plural. "{adj["ms"]}" becomes **{target}** ({filled}).')
    else:
        prompt = f'{verb} l’adjectif **{adj["ms"]}** au féminin singulier : {frame}.'
        hint_fr = 'Pour former le féminin de la plupart des adjectifs, on ajoute une lettre à la fin.'
        hint_en = 'To make most adjectives feminine, you add one letter at the end.'
        expl_fr = (f'Le nom « {noun_w} » est féminin singulier : l’adjectif receveur prend la marque du féminin, '
                   f'un -e. « {adj["ms"]} » devient **{target}** ({filled}).')
        expl_en = (f'The noun "{noun_w}" is feminine singular: the adjective takes the feminine -e. '
                   f'"{adj["ms"]}" becomes **{target}** ({filled}).')
    if level == 'easy':
        return fr_mc(prompt, target, [
            (adj['ms'], 'agr_gender', 'C’est le masculin : il manque la marque du féminin (-e).', 'That is the masculine: the feminine -e is missing.'),
            (adj['fp'], 'agr_number', 'Il y a une seule chose : pas de -s du pluriel.', 'There is only one: no plural -s.'),
            (adj['mp'], 'agr_gender_number', 'C’est le masculin pluriel : ni le genre ni le nombre ne conviennent.',
             'That is the masculine plural: both gender and number are wrong.'),
        ], hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [target], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


_PL_FRAMES = {
    'person': ('J’ai salué trois ___ ({sg}) dans la rue.', 'trois'),
    'animal': ('Ce matin, j’ai vu trois ___ ({sg}) près de la maison.', 'trois'),
}
_PL_FRAME_DEFAULT = ('Sur l’image, je compte quatre ___ ({sg}).', 'quatre')


def fr_g3_pluriel_regulier_gen(level='medium'):
    """FR-AGR-005 — Former le pluriel régulier (+s)."""
    nouns, _ = _lex()
    pool = [x for x in nouns if x['pl_rule'] == 's' and x['category'] not in ('time', 'event')]
    if level == 'hard':
        # Nouns ending in a mute -e or -é: tempting « -ent » (verb ending) or no mark at all.
        tricky = [x for x in pool if x['sg'][-1] in 'eé']
        n = random.choice(tricky if random.random() < 0.7 else pool)
        frame, num = _PL_FRAMES.get(n['category'], _PL_FRAME_DEFAULT)
        sent = frame.format(sg=n['sg'])
        prompt = f'Écris le nom entre parenthèses au pluriel : {sent}'
        hint_fr = f'Le mot « {num} » montre qu’il y en a plusieurs. Que faut-il ajouter à un nom au pluriel?'
        hint_en = f'The word "{num}" shows there are several. What do you add to a plural noun?'
        expl_fr = (f'« {_cap(num)} » indique plusieurs : le nom « {n["sg"]} » se met au pluriel. Comme la plupart des noms, '
                   f'il prend un -s, qui ne s’entend pas : {num} **{n["pl"]}**.')
        expl_en = (f'"{num}" means several, so "{n["sg"]}" goes in the plural. Like most nouns, it takes a silent -s: '
                   f'{num} **{n["pl"]}**.')
        if n['sg'].endswith('e') and not n['sg'].endswith('ée'):
            expl_fr += (f' Attention : n’écris pas « {n["sg"]}nt » : -nt est une terminaison de verbe '
                        '(ils chantent), jamais une marque du pluriel des noms.')
            expl_en += ' Careful: -nt is a verb ending, not a noun ending.'
        return fr_typed(prompt, _with_rectified(n['pl']), hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')
    n = random.choice(pool)
    det = n['det_indef']
    hint_fr = 'Pour former le pluriel de la plupart des noms, on ajoute une lettre muette à la fin.'
    hint_en = 'To make most nouns plural, you add a silent letter at the end.'
    expl_fr = (f'« Des » indique plusieurs : le nom se met au pluriel. Comme la plupart des noms, il prend un -s, '
               f'qui ne s’entend pas : {det} {n["sg"]} → des **{n["pl"]}**.')
    expl_en = f'"Des" means several, so the noun goes in the plural. Like most nouns, it takes a silent -s: des **{n["pl"]}**.'
    if level == 'easy':
        prompt = f'Choisis le nom **{n["sg"]}** au pluriel : des ___.'
        sg = n['sg']
        distractors = [(sg, 'agr_number', 'Il manque la marque du pluriel.', 'The plural mark is missing.')]
        if sg.endswith('ée'):
            distractors.append((sg[:-1] + 's', 'orth_silent_letter', 'Le -e muet reste : on ajoute seulement un -s à la fin du nom.',
                                'The silent -e stays: just add -s at the end.'))
        elif sg.endswith('e'):
            distractors.append((sg + 'nt', 'class_confusion', 'La terminaison -nt est celle des verbes (ils chantent). Un nom prend un -s au pluriel.',
                                '-nt is a verb ending; a noun takes -s in the plural.'))
        else:
            distractors.append((sg + 'es', 'orth_silent_letter', 'On ajoute seulement un -s, pas de -e.', 'Only add -s, no -e.'))
        if sg[-1] in 'aiouéy':
            distractors.append((sg + 'x', 'agr_number', 'Ce nom prend un -s au pluriel, pas un -x.', 'This noun takes -s, not -x.'))
        return fr_mc(prompt, n['pl'], distractors, hint_fr, hint_en, expl_fr, expl_en)
    prompt = f'Écris le nom **{n["sg"]}** au pluriel : des ___.'
    return fr_typed(prompt, _with_rectified(n['pl']), hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


def fr_g3_accord_determinant_gen(level='medium'):
    """FR-AGR-007 — Accorder le déterminant avec le nom."""
    nouns, _ = _lex()
    # Invariable nouns (souris, nez…) are excluded: « ___ souris » would accept both « ma » and « mes ».
    # Two-gender nouns (le livre / la livre) are excluded: both « le » and « la » would be right.
    nouns = [x for x in _one_gender(nouns) if x['pl_rule'] != 'inv']
    consonant = [x for x in nouns if x['det_sg'] != 'l’']
    vowel = [x for x in nouns if x['det_sg'] == 'l’']
    if level == 'hard' and random.random() < 0.6:
        n = random.choice(vowel)
    else:
        n = random.choice(consonant)
    is_vowel = n['det_sg'] == 'l’'
    number = random.choice(['sg', 'pl'])
    word = _noun_form(n, number)
    if level == 'easy':
        det_sets = [('mon', 'ma', 'mes'), ('le', 'la', 'les'), ('un', 'une', 'des')]
    else:
        det_sets = [('mon', 'ma', 'mes'), ('ton', 'ta', 'tes'), ('ce', 'cette', 'ces'), ('le', 'la', 'les'), ('un', 'une', 'des')]
    if is_vowel:
        det_sets = [s for s in det_sets if s[0] != 'le']          # l’ is not one of the three choices
    m_d, f_d, pl_d = random.choice(det_sets)
    g, g_txt, nb_txt = n['gender'], _G_FR[n['gender']], _N_FR[number]
    extra_fr = extra_en = ''
    labels = [m_d, f_d, pl_d]
    if number == 'pl':
        ans = pl_d
        extra_fr = f' Au pluriel, « {pl_d} » est le même au masculin et au féminin.'
        extra_en = f' In the plural, "{pl_d}" is the same for masculine and feminine.'
    elif is_vowel and m_d in ('mon', 'ton'):
        ans = m_d
        if g == 'f':
            extra_fr = (f' Attention : devant un nom féminin qui commence par une voyelle ou un h muet, on écrit « {m_d} » '
                        f'et non « {f_d} » (on ne dit pas « {f_d} {word} »).')
            extra_en = f' Careful: before a feminine noun starting with a vowel sound, use "{m_d}", not "{f_d}".'
    elif is_vowel and m_d == 'ce' and g == 'm':
        ans = 'cet'
        labels.append('cet')
        extra_fr = ' Attention : devant un nom masculin qui commence par une voyelle, « ce » devient « cet ».'
        extra_en = ' Careful: before a masculine noun starting with a vowel, "ce" becomes "cet".'
    else:
        ans = m_d if g == 'm' else f_d
    test = f'{n["det_indef"]} {n["sg"]}'
    if number == 'pl':
        nb_fr = f'il porte la marque du pluriel ({_pl_mark(n)}), donc il y en a plusieurs'
        nb_en = f'it has the plural mark ({_pl_mark(n)}), so there are several'
    else:
        nb_fr = f'il n’a pas de marque du pluriel, donc il y en a {"une seule" if g == "f" else "un seul"}'
        nb_en = 'it has no plural mark, so there is only one'
    prompt = f'Choisis le bon déterminant pour accorder le groupe du nom : « ___ {word} ».'
    hint_fr = 'Le nom est le donneur d’accord : trouve son genre (un ou une?) et son nombre (un seul ou plusieurs?).'
    hint_en = 'The noun gives the agreement: find its gender (un or une?) and its number (one or several?).'
    expl_fr = (f'Le nom « {word} » est le donneur d’accord. Genre : on dit « {test} », il est {g_txt}. '
               f'Nombre : {nb_fr}. Le déterminant receveur prend ce genre et ce nombre : **{ans} {word}**.{extra_fr}')
    expl_en = (f'The noun "{word}" gives the agreement. Gender: we say "{test}", so it is {_G_EN[g]}. '
               f'Number: {nb_en}. The determiner takes that gender and number: **{ans} {word}**.{extra_en}')
    distractors = []
    for d in labels:
        if d == ans:
            continue
        if d == pl_d:
            err, fb_fr, fb_en = 'agr_number', f'« {d} » est pluriel, mais le nom « {word} » est singulier.', 'Check the number (singular/plural).'
        elif number == 'pl':
            # « mon » before a feminine vowel noun has the right gender form (mon amie): number error only.
            right_gender = (d == m_d) == (g == 'm') or (is_vowel and g == 'f' and d in ('mon', 'ton'))
            err = _agr_code(not right_gender, True)
            fb_fr, fb_en = f'« {d} » est singulier, mais le nom « {word} » est pluriel.', 'Check the number (singular/plural).'
        elif is_vowel and g == 'f' and d in ('ma', 'ta'):
            err, fb_fr, fb_en = 'agr_gender', f'Devant une voyelle, on écrit « {m_d} {word} », même au féminin.', f'Before a vowel, use "{m_d}" even for a feminine noun.'
        elif d == 'ce' and ans == 'cet':
            err, fb_fr, fb_en = 'agr_gender', f'Devant un nom masculin qui commence par une voyelle, on écrit « cet {word} ».', 'Before a vowel, "ce" becomes "cet".'
        else:
            err, fb_fr, fb_en = 'agr_gender', f'« {d} » ne va pas avec le genre du nom ({g_txt} : on dit « {test} »).', 'Check the gender (masculine/feminine).'
        distractors.append((d, err, fb_fr, fb_en))
    return fr_mc(prompt, ans, distractors, hint_fr, hint_en, expl_fr, expl_en)


# ── Grade 4 ──────────────────────────────────────────────────────────────────

_FEM_RULES = {
    'eux_euse': ('Les adjectifs en -eux font leur féminin en -euse.', 'Adjectives ending in -eux become -euse in the feminine.'),
    'f_ve': ('Les adjectifs en -f font leur féminin en -ve.', 'Adjectives ending in -f become -ve in the feminine.'),
    'double': ('Cet adjectif double sa consonne finale devant le -e du féminin.', 'This adjective doubles its final consonant before the feminine -e.'),
    'er_ere': ('Les adjectifs en -er font leur féminin en -ère (avec un accent grave).', 'Adjectives ending in -er become -ère (grave accent) in the feminine.'),
}

# The plausible wrong feminine for each adjective family: (form, error_type, feedback_fr, feedback_en).
_NAIVE_FEM = {
    'beau': ('bel', 'agr_gender', '« bel » est une forme masculine (un bel oiseau), pas le féminin.', '"bel" is a masculine form, not the feminine.'),
    'long': ('longe', 'orth_grapheme', 'Sans le u, on n’entendrait plus le son « g » : il faut -gue.', 'Without the u, the g would not sound hard: write -gue.'),
    'doux': ('douse', 'orth_grapheme', 'Le -x final devient -ce, pas -se.', 'Final -x becomes -ce, not -se.'),
    'blanc': ('blance', 'orth_grapheme', 'Le -c final devient -che.', 'Final -c becomes -che.'),
}


def _naive_fem(adj):
    ms = adj['ms']
    if ms in _NAIVE_FEM:
        return _NAIVE_FEM[ms]
    rule = adj['fem_rule']
    if rule == 'eux_euse':
        return (ms[:-1] + 'sse', 'orth_grapheme', 'Le -x devient -se (avec un seul s) : on entend le son « z ».', 'The -x becomes -se (one s): it sounds like "z".')
    if rule == 'double':
        return (ms + 'e', 'orth_grapheme', 'Il faut doubler la consonne finale avant le -e.', 'Double the final consonant before the -e.')
    if rule == 'er_ere':
        return (ms[:-2] + 'ere', 'orth_accent', 'Il manque l’accent grave : -ère.', 'The grave accent is missing: -ère.')
    return (ms + 'e', 'agr_gender', 'Ce féminin ne se forme pas seulement en ajoutant -e.', 'This feminine is not just -e.')


def fr_g4_feminin_particulier_gen(level='medium'):
    """FR-AGR-004 — Former le féminin particulier (-eux/-euse, -f/-ve, -er/-ère, double consonne)."""
    nouns, adjs = _lex()
    adj = random.choice([a for a in adjs if not a['regular']
                         and any(n['gender'] == 'f' and a['ms'] in n.get('adjs', []) for n in nouns)])
    plural = level == 'hard'
    frame, n = _fem_frame(adj, nouns, plural=plural)
    target = adj['fp'] if plural else adj['fs']
    noun_w = n['pl'] if plural else n['sg']
    filled = frame.replace('___', target)
    if adj['fem_rule'] == 'irreg':
        rule_fr, rule_en = adj['fem_note']
        hint_fr = 'Ce féminin ne se forme pas seulement en ajoutant un -e. Dis le groupe du nom à voix haute pour l’entendre.'
        hint_en = 'This feminine is not made by just adding -e. Say the noun phrase aloud to hear it.'
    else:
        rule_fr, rule_en = _FEM_RULES[adj['fem_rule']]
        if level == 'easy':
            m_ms, m_fs = adj['model']
            hint_fr = f'Observe la fin de l’adjectif. Un autre adjectif qui se termine de la même façon : « {m_ms} → {m_fs} ».'
            hint_en = f'Look at the ending. Another adjective with the same ending: "{m_ms} → {m_fs}".'
        else:
            end = {'eux_euse': 'eux', 'f_ve': 'f', 'er_ere': 'er'}.get(adj['fem_rule'], adj['ms'][-2:])
            hint_fr = (f'Observe la fin de l’adjectif (-{end}). Rappelle-toi comment les adjectifs qui se terminent ainsi '
                       'forment leur féminin : il ne suffit pas d’ajouter un -e.')
            hint_en = f'Look at the ending (-{end}). Remember how adjectives with this ending form their feminine: just adding -e is not enough.'
    if plural:
        # Hard: no model given; the child must recall the feminine rule, then add the plural.
        hint_fr = ('Le nom est féminin et pluriel. Forme d’abord le féminin (attention : il ne suffit pas d’ajouter un -e), '
                   'puis ajoute la marque du pluriel.')
        hint_en = 'The noun is feminine and plural. First make the feminine (just adding -e is not enough), then add the plural mark.'
        prompt = f'Écris l’adjectif **{adj["ms"]}** au féminin pluriel : {frame}.'
        expl_fr = (f'Le nom « {noun_w} » est féminin pluriel. {rule_fr} Au pluriel, on ajoute ensuite un -s : '
                   f'**{target}** ({filled}).')
        expl_en = f'"{noun_w}" is feminine plural. {rule_en} Then add the plural -s: **{target}** ({filled}).'
    else:
        verb = 'Choisis' if level == 'easy' else 'Écris'
        prompt = f'{verb} l’adjectif **{adj["ms"]}** au féminin singulier : {frame}.'
        if adj['fem_rule'] == 'irreg':
            expl_fr = f'Le nom « {noun_w} » est féminin singulier. {rule_fr} Réponse : **{target}** ({filled}).'
        else:
            expl_fr = f'Le nom « {noun_w} » est féminin singulier. {rule_fr} « {adj["ms"]} » devient donc **{target}** ({filled}).'
        expl_en = f'"{noun_w}" is feminine singular. {rule_en} So "{adj["ms"]}" becomes **{target}** ({filled}).'
    if level == 'easy':
        cands = [
            _naive_fem(adj),
            (adj['ms'], 'agr_gender', 'C’est le masculin : il faut la forme du féminin.', 'That is the masculine: use the feminine form.'),
            (adj['fp'], 'agr_number', 'Il y a une seule chose : pas de -s du pluriel.', 'Only one thing: no plural -s.'),
        ]
        distractors = [c for c in cands if c[0] != target]
        return fr_mc(prompt, target, distractors, hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [target], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


_EXC_OU = 'bijou, caillou, chou, genou, hibou, joujou, pou'


def _pl_rule_text(n):
    """(rule_fr, rule_en) for this noun's plural, stated on the noun itself."""
    sg, pl = n['sg'], n['pl']
    r = n['pl_rule']
    if r == 'eau_x':
        return (f'Les noms en -eau prennent un -x au pluriel : un {sg} → des **{pl}**.',
                f'Nouns ending in -eau take -x in the plural: des **{pl}**.')
    if r == 'eu_x':
        return (f'La plupart des noms en -eu prennent un -x au pluriel (sauf pneu et bleu) : un {sg} → des **{pl}**.',
                f'Most nouns ending in -eu take -x in the plural (except pneu and bleu): des **{pl}**.')
    if r == 'eu_s':
        return (f'Les noms en -eu prennent en général un -x (des jeux, des cheveux), mais « {sg} » est une exception : '
                f'il prend un -s → des **{pl}**.',
                f'Nouns ending in -eu usually take -x, but "{sg}" is an exception: it takes -s → des **{pl}**.')
    if r == 'al_aux':
        return (f'La plupart des noms en -al forment leur pluriel en -aux : un {sg} → des **{pl}**. '
                'Quelques exceptions prennent un -s (des bals, des festivals, des carnavals).',
                f'Most nouns ending in -al change to -aux: des **{pl}**. A few exceptions take -s (bals, festivals, carnavals).')
    if r == 'al_s':
        return (f'La plupart des noms en -al font -aux (des chevaux), mais « {sg} » fait partie des exceptions qui prennent '
                f'un -s (bal, carnaval, chacal, festival, récital, régal) → des **{pl}**.',
                f'Most nouns ending in -al change to -aux, but "{sg}" is one of the exceptions that take -s → des **{pl}**.')
    if r == 'ou_x':
        return (f'La plupart des noms en -ou prennent un -s, mais « {sg} » fait partie des 7 exceptions qui prennent '
                f'un -x ({_EXC_OU}) → des **{pl}**.',
                f'Most nouns ending in -ou take -s, but "{sg}" is one of the 7 exceptions that take -x → des **{pl}**.')
    if r == 'ou_s':
        return (f'Les noms en -ou prennent en général un -s : un {sg} → des **{pl}**. Seuls 7 noms prennent un -x '
                f'({_EXC_OU}), et « {sg} » n’en fait pas partie.',
                f'Nouns ending in -ou usually take -s: des **{pl}**. Only 7 nouns take -x, and "{sg}" is not one of them.')
    return (f'Le nom « {sg} » se termine déjà par -{sg[-1]} au singulier : il ne change pas au pluriel (des **{pl}**).',
            f'"{sg}" already ends in -{sg[-1]}, so it does not change in the plural (des **{pl}**).')


def _pl_rule_hint(n):
    sg, r = n['sg'], n['pl_rule']
    if r == 'eau_x':
        return ('Ce nom se termine par -eau. Rappelle-toi quelle lettre muette prennent les noms en -eau au pluriel.',
                'This noun ends in -eau. Remember which silent letter -eau nouns take in the plural.')
    if r in ('eu_x', 'eu_s'):
        return ('Ce nom se termine par -eu. Rappelle-toi la règle des noms en -eu… et ses exceptions.',
                'This noun ends in -eu. Remember the rule for -eu nouns… and its exceptions.')
    if r in ('al_aux', 'al_s'):
        return (f'Dis « un {sg}, des… » à voix haute : est-ce que la fin du mot change de son au pluriel?',
                f'Say "un {sg}, des…" aloud: does the end of the word sound different in the plural?')
    if r in ('ou_x', 'ou_s'):
        return ('Ce nom se termine par -ou. La plupart des noms en -ou prennent un -s, sauf 7 exceptions : est-il l’une d’elles?',
                'This noun ends in -ou. Most -ou nouns take -s, except 7: is this one of them?')
    return ('Regarde la dernière lettre du nom au singulier : peut-on encore lui ajouter une marque du pluriel?',
            'Look at the last letter of the singular noun: can it still take a plural mark?')


def fr_g4_pluriel_particulier_gen(level='medium'):
    """FR-AGR-006 — Former le pluriel particulier (-eau→-eaux, -al→-aux, -ou→-oux, invariables)."""
    nouns, _ = _lex()
    rules = {'easy': ('eau_x', 'al_aux', 'inv'),
             'medium': ('eau_x', 'eu_x', 'al_aux', 'ou_x', 'inv'),
             'hard': ('ou_x', 'ou_s', 'al_s', 'eu_s', 'al_aux', 'eu_x')}.get(level, ('eau_x', 'eu_x', 'al_aux', 'ou_x', 'inv'))
    rule = random.choice([r for r in rules if any(x['pl_rule'] == r for x in nouns)])
    n = random.choice([x for x in nouns if x['pl_rule'] == rule])
    sg, pl = n['sg'], n['pl']
    expl_fr, expl_en = _pl_rule_text(n)
    hint_fr, hint_en = _pl_rule_hint(n)
    if level == 'easy':
        prompt = f'Choisis le pluriel du nom **{sg}** : des ___.'
        if rule == 'eau_x':
            wrong = [(sg + 's', 'agr_number'), (sg[:-3] + 'aux', 'orth_grapheme')]
        elif rule == 'al_aux':
            wrong = [(sg + 's', 'agr_number'), (sg[:-2] + 'eaux', 'orth_grapheme')]
        elif sg.endswith('s'):
            wrong = [(sg + 'es', 'agr_number'), (sg[:-1] + 'x', 'agr_number')]
        else:
            wrong = [(sg + 's', 'agr_number'), (sg[:-1] + 's', 'agr_number')]
        fb = {'agr_number': ('Ce n’est pas la bonne marque du pluriel pour ce nom.', 'That is not the right plural mark for this noun.'),
              'orth_grapheme': ('Le son est bon, mais l’orthographe de la finale est fausse.', 'It sounds right, but the ending is misspelled.')}
        distractors = [(w, e, fb[e][0], fb[e][1]) for w, e in dict(wrong).items() if w != pl]
        return fr_mc(prompt, pl, distractors, hint_fr, hint_en, expl_fr, expl_en)
    prompt = f'Écris le nom **{sg}** au pluriel : des ___.'
    return fr_typed(prompt, [pl], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


def _adj_feature_err(adj, form, gender, number):
    """Tag a wrong adjective form by comparing its gender and number with the expected ones."""
    feats = [(g, nb) for g in ('m', 'f') for nb in ('sg', 'pl') if _adj_form(adj, g, nb) == form]
    if any(nb == number for g, nb in feats):
        return 'agr_gender'
    if any(g == gender for g, nb in feats):
        return 'agr_number'
    return 'agr_gender_number'


def fr_g4_accord_adjectif_gen(level='medium'):
    """FR-AGR-008/009 — Accorder l’adjectif en genre et en nombre (dans le groupe du nom)."""
    nouns, adjs = _lex()
    if level == 'easy':
        pairs = _pairs(nouns, adjs, adj_filter=lambda a: a['regular'])
    elif level == 'hard':
        pairs = _pairs(nouns, adjs, adj_filter=lambda a: not a['regular'])
    else:
        pairs = _pairs(nouns, adjs)
    n, adj = random.choice(pairs)
    number = random.choice(['sg', 'pl']) if level != 'hard' else random.choice(['sg', 'pl', 'pl'])
    ans = _adj_form(adj, n['gender'], number)
    noun_w = _noun_form(n, number)
    det = n['det_indef'] if number == 'sg' else 'les'
    frame_words = ['___', noun_w] if adj.get('pos') == 'pre' else [noun_w, '___']
    frame = f'{det} {" ".join(frame_words)}'
    full = f'{det} {" ".join(_gn_words(noun_w, ans, adj))}'
    verb = 'Choisis' if level == 'easy' else 'Écris'
    prompt = f'{verb} l’adjectif « {adj["ms"]} » bien accordé dans le groupe du nom : « {frame} ».'
    g_fr, nb_fr = _G_FR[n['gender']], _N_FR[number]
    hint_fr = f'Le nom « {noun_w} » est le donneur d’accord. Est-il masculin ou féminin? singulier ou pluriel?'
    hint_en = f'The noun "{noun_w}" gives the agreement. Is it masculine or feminine? Singular or plural?'
    expl_fr = (f'Le nom donneur « {noun_w} » est {g_fr} {nb_fr} (on dit « {n["det_indef"]} {n["sg"]} »). '
               f'L’adjectif receveur prend ce genre et ce nombre : **{ans}** (« {full} »).')
    expl_en = f'The noun "{noun_w}" is {_G_EN[n["gender"]]} {_N_EN[number]}, so the adjective is **{ans}** ("{full}").'
    if level == 'easy':
        forms = list(dict.fromkeys([adj['ms'], adj['fs'], adj['mp'], adj['fp']]))
        distractors = [(f, _adj_feature_err(adj, f, n['gender'], number),
                        f'Le nom « {noun_w} » est {g_fr} {nb_fr}.', 'Check both gender and number.')
                       for f in forms if f != ans]
        return fr_mc(prompt, ans, distractors, hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [ans], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


def _def_gn(n, adj, gender, d_num, n_num, a_g, a_num):
    noun_w = _noun_form(n, n_num)
    adj_w = _adj_form(adj, a_g, a_num)
    words = _gn_words(noun_w, adj_w, adj)
    return _gn_string(_def_det(gender, d_num, words[0]), words)


def _special_plural(n, adj, gender):
    """True if the plural of this noun phrase is not just « add -s » everywhere."""
    a_sg, a_pl = _adj_form(adj, gender, 'sg'), _adj_form(adj, gender, 'pl')
    return n['pl_rule'] != 's' or a_pl != a_sg + 's'


def _gn_plural_notes(n, adj, gender):
    """Sentences explaining the non-regular plurals in this noun phrase (fr, en)."""
    fr, en = [], []
    if n['pl_rule'] != 's':
        if n['sg'] == n['pl']:
            fr.append(f'Le nom « {n["sg"]} » se termine déjà par -{n["sg"][-1]} : il ne change pas au pluriel.')
            en.append(f'"{n["sg"]}" already ends in -{n["sg"][-1]}, so it does not change in the plural.')
        else:
            mark = 'x' if n['pl'].endswith('x') else 's'
            fr.append(f'Le nom « {n["sg"]} » fait son pluriel en « {n["pl"]} » (avec un -{mark}).')
            en.append(f'"{n["sg"]}" becomes "{n["pl"]}" in the plural.')
    a_sg, a_pl = _adj_form(adj, gender, 'sg'), _adj_form(adj, gender, 'pl')
    if a_pl == a_sg:
        fr.append(f'L’adjectif « {a_sg} » se termine déjà par -{a_sg[-1]} : il ne change pas au pluriel.')
        en.append(f'The adjective "{a_sg}" already ends in -{a_sg[-1]}, so it does not change in the plural.')
    elif a_pl != a_sg + 's':
        fr.append(f'L’adjectif « {a_sg} » prend un -x au pluriel : « {a_pl} ».')
        en.append(f'The adjective "{a_sg}" takes -x in the plural: "{a_pl}".')
    return ' '.join(fr), ' '.join(en)


def fr_g4_accord_gn_gen(level='medium'):
    """FR-AGR-010/011/012 — Accorder le groupe du nom (donneur et receveurs)."""
    nouns, adjs = _lex()
    if level == 'easy':
        pairs = _pairs(nouns, adjs, adj_filter=lambda a: a['regular'], noun_filter=lambda x: x['pl_rule'] == 's')
    elif level == 'hard':
        # Real difficulty: a special plural in the noun (-eau, -al, -ou, invariable…) or in the adjective (beaux, heureux, gros).
        pairs = [(n, a) for n, a in _pairs(nouns, adjs) if _special_plural(n, a, n['gender'])]
    else:
        pairs = _pairs(nouns, adjs)
    n, adj = random.choice(pairs)
    g = n['gender']
    g_fr, g_en = _G_FR[g], _G_EN[g]
    test = f'{n["det_indef"]} {n["sg"]}'

    if level == 'hard':
        sg_gn = _def_gn(n, adj, g, 'sg', 'sg', g, 'sg')
        pl_words = _gn_words(n['pl'], _adj_form(adj, g, 'pl'), adj)
        ans_words = ' '.join(pl_words)
        notes_fr, notes_en = _gn_plural_notes(n, adj, g)
        prompt = f'Écris ce groupe du nom au pluriel : **{sg_gn}** → les ___'
        hint_fr = ('Le nom est le donneur d’accord : écris d’abord ce nom au pluriel, puis accorde l’adjectif receveur avec lui. '
                   'Attention aux mots qui ont un pluriel particulier.')
        hint_en = 'The noun gives the agreement: make it plural, then agree the adjective with it. Watch for special plurals.'
        expl_fr = (f'Le nom donneur « {n["pl"]} » est {g_fr} pluriel : le déterminant et l’adjectif (les receveurs) '
                   f's’accordent avec lui. {notes_fr} Réponse : **les {ans_words}**.').replace('  ', ' ')
        expl_en = (f'The head noun "{n["pl"]}" is {g_en} plural; the determiner and adjective agree with it. {notes_en} '
                   f'Answer: **les {ans_words}**.').replace('  ', ' ')
        return fr_typed(prompt, [ans_words, f'les {ans_words}'], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')

    number = random.choice(['sg', 'pl'])
    ans = _def_gn(n, adj, g, number, number, g, number)
    noun_w = _noun_form(n, number)
    valid = {_def_gn(n, adj, g, x, x, g, x) for x in ('sg', 'pl')}
    nb_fr = _N_FR[number]
    singles, doubles = [], []
    for d_num, n_num, a_g, a_num in itertools.product(('sg', 'pl'), ('sg', 'pl'), ('m', 'f'), ('sg', 'pl')):
        s = _def_gn(n, adj, g, d_num, n_num, a_g, a_num)
        if s in valid:
            continue
        feats_wrong = (d_num != number) + (n_num != number) + (a_g != g) + (a_num != number)
        if not feats_wrong:
            continue
        g_wrong = a_g != g
        n_wrong = d_num != number or n_num != number or a_num != number
        err = _agr_code(g_wrong, n_wrong)
        bad_adj = _adj_form(adj, a_g, a_num)
        bad_noun = _noun_form(n, n_num)
        if d_num != n_num:
            fb_fr = (f'Le déterminant est au {_N_FR[d_num]}, mais le nom donneur « {bad_noun} » est au {_N_FR[n_num]} : '
                     'les receveurs doivent prendre le nombre du nom.')
        elif n_num != number and n['sg'] != n['pl']:
            fb_fr = f'L’adjectif « {bad_adj} » n’a pas le genre ou le nombre du nom donneur « {bad_noun} ».'
        else:
            fb_fr = f'L’adjectif « {bad_adj} » n’a pas le genre ou le nombre du nom donneur « {bad_noun} » ({g_fr} {_N_FR[n_num]}).'
        item = (s, err, fb_fr, 'Every word of the noun phrase must agree with the head noun.')
        (singles if feats_wrong == 1 else doubles).append(item)
    singles = list({x[0]: x for x in singles}.values())
    doubles = list({x[0]: x for x in doubles}.values())
    distractors = pick_distinct(singles, 3)
    if len(distractors) < 3:
        distractors += pick_distinct(doubles, 3 - len(distractors))
    prompt = 'Choisis le groupe du nom bien accordé.'
    hint_fr = 'Trouve le nom donneur, puis vérifie que le déterminant et l’adjectif ont le même genre et le même nombre que lui.'
    hint_en = 'Find the head noun, then check that the determiner and the adjective have its gender and number.'
    if n['sg'] == n['pl']:
        nb_why_fr = (f'Le nom « {noun_w} » s’écrit pareil au singulier et au pluriel ; ici, c’est le déterminant qui '
                     f'montre qu’il y en a {"un seul" if number == "sg" else "plusieurs"}. ')
        nb_why_en = f'"{noun_w}" is spelled the same in the singular and plural; here the determiner shows the number. '
    else:
        nb_why_fr = nb_why_en = ''
    notes_fr, notes_en = _gn_plural_notes(n, adj, g) if number == 'pl' else ('', '')
    expl_fr = (f'Le nom donneur « {noun_w} » est {g_fr} {nb_fr} (on dit « {test} »). {nb_why_fr}Le déterminant et '
               f'l’adjectif (les receveurs) prennent ce genre et ce nombre. {notes_fr} Réponse : **{ans}**.').replace('  ', ' ')
    expl_en = (f'The head noun is {g_en} {_N_EN[number]}. {nb_why_en}The determiner and adjective agree with it. '
               f'{notes_en} Answer: **{ans}**.').replace('  ', ' ')
    return fr_mc(prompt, ans, distractors, hint_fr, hint_en, expl_fr, expl_en)


# ── Grade 5 ──────────────────────────────────────────────────────────────────

# (level, sentence with ___, infinitive, correct, wrongs, subject, pronoun, noyau or None)
_SV_CASES = [
    (1, 'Les enfants ___ (jouer) dans la cour.', 'jouer', 'jouent', ['joue', 'joues', 'jouons'], 'Les enfants', 'ils', None),
    (1, 'La petite fille ___ (chanter) une chanson.', 'chanter', 'chante', ['chantent', 'chantes', 'chantons'], 'La petite fille', 'elle', None),
    (1, 'Les oiseaux bleus ___ (voler) au-dessus du lac.', 'voler', 'volent', ['vole', 'voles', 'volez'], 'Les oiseaux bleus', 'ils', None),
    (1, 'Mon chien ___ (dormir) près du foyer.', 'dormir', 'dort', ['dorment', 'dors', 'dormons'], 'Mon chien', 'il', None),
    (1, 'Ma sœur ___ (aimer) les crêpes.', 'aimer', 'aime', ['aiment', 'aimes', 'aimons'], 'Ma sœur', 'elle', None),
    (1, 'Les élèves ___ (écouter) l’enseignante.', 'écouter', 'écoutent', ['écoute', 'écoutes', 'écoutez'], 'Les élèves', 'ils ou elles', None),
    (1, 'Nos voisins ___ (finir) leur cabane.', 'finir', 'finissent', ['finit', 'finis', 'finissez'], 'Nos voisins', 'ils', None),
    (2, 'Les amis de mon frère ___ (arriver) à l’heure.', 'arriver', 'arrivent', ['arrive', 'arrives', 'arrivons'], 'Les amis de mon frère', 'ils', 'amis'),
    (2, 'La couverture des livres ___ (être) colorée.', 'être', 'est', ['sont', 'es', 'êtes'], 'La couverture des livres', 'elle', 'couverture'),
    (2, 'Le chef des pompiers ___ (parler) aux élèves.', 'parler', 'parle', ['parlent', 'parles', 'parlons'], 'Le chef des pompiers', 'il', 'chef'),
    (2, 'Les feuilles de l’érable ___ (tomber) dans la cour.', 'tomber', 'tombent', ['tombe', 'tombes', 'tombons'], 'Les feuilles de l’érable', 'elles', 'feuilles'),
    (2, 'Le sac de mes cousins ___ (être) très lourd.', 'être', 'est', ['sont', 'es', 'êtes'], 'Le sac de mes cousins', 'il', 'sac'),
    (2, 'Les joueurs de l’équipe ___ (gagner) la partie.', 'gagner', 'gagnent', ['gagne', 'gagnes', 'gagnez'], 'Les joueurs de l’équipe', 'ils', 'joueurs'),
    (2, 'La mère des petits canards ___ (nager) devant eux.', 'nager', 'nage', ['nagent', 'nages', 'nageons'], 'La mère des petits canards', 'elle', 'mère'),
    (3, 'Léa et Samir ___ (préparer) une affiche.', 'préparer', 'préparent', ['prépare', 'prépares', 'préparons'], 'Léa et Samir', 'ils', None),
    (3, 'Toi et ton cousin ___ (finir) le casse-tête.', 'finir', 'finissez', ['finissent', 'finis', 'finit'], 'Toi et ton cousin', 'vous', None),
    (3, 'Mon ami et moi ___ (choisir) un roman québécois.', 'choisir', 'choisissons', ['choisissent', 'choisis', 'choisit'], 'Mon ami et moi', 'nous', None),
    (3, 'Ma sœur et ma cousine ___ (partir) en camping.', 'partir', 'partent', ['part', 'pars', 'partons'], 'Ma sœur et ma cousine', 'elles', None),
    (3, 'Toi et moi ___ (aller) à la bibliothèque.', 'aller', 'allons', ['allez', 'vont', 'va'], 'Toi et moi', 'nous', None),
    (3, 'Le chat et la souris ___ (courir) dans la maison.', 'courir', 'courent', ['court', 'cours', 'courons'], 'Le chat et la souris', 'ils', None),
    (3, 'Mes parents et moi ___ (faire) une randonnée.', 'faire', 'faisons', ['font', 'faites', 'fait'], 'Mes parents et moi', 'nous', None),
]


def fr_g5_accord_sujet_verbe_gen(level='medium'):
    """FR-AGR-013/014/015 — Accorder le verbe avec un sujet simple, développé ou coordonné."""
    if level == 'easy':
        pool = [c for c in _SV_CASES if c[0] == 1]
    elif level == 'medium':
        pool = [c for c in _SV_CASES if c[0] <= 2]
    else:
        pool = [c for c in _SV_CASES if c[0] >= 2]
    lvl, sent, inf, ans, wrongs, subj, pron, noyau = random.choice(pool)
    if level == 'easy':
        prompt = f'Choisis le verbe bien accordé avec son sujet (au présent) : {sent}'
    else:
        prompt = f'Écris le verbe bien accordé avec son sujet (au présent) : {sent}'
    hint_fr = 'Trouve le sujet avec « Qui est-ce qui…? », puis remplace-le par un pronom (il, elle, nous, vous, ils, elles).'
    hint_en = 'Find the subject ("Who is it that…?"), then replace it with a pronoun (il, elle, nous, vous, ils, elles).'
    if lvl == 2:
        hint_fr += ' Attention : c’est le noyau du sujet qui donne l’accord, pas le nom qui le complète.'
        hint_en += ' Careful: the head noun of the subject controls the verb, not the noun that completes it.'
    elif lvl == 3:
        hint_fr += ' Quand le sujet est formé de plusieurs noms ou pronoms unis par « et », pense à « nous », « vous », « ils » ou « elles ».'
        hint_en += ' When the subject joins several nouns or pronouns with "et", think "nous", "vous", "ils" or "elles".'
    pron_txt = ' ou '.join(f'« {p} »' for p in pron.split(' ou '))
    pron_en = pron.replace(' ou ', '/')
    if noyau:
        expl_fr = (f'Le noyau du sujet est « {noyau} ». On peut remplacer « {subj} » par {pron_txt} : '
                   f'le verbe s’écrit **{ans}**.')
        expl_en = f'The head of the subject is "{noyau}"; "{subj}" = "{pron_en}", so the verb is **{ans}**.'
    else:
        expl_fr = f'On peut remplacer le sujet « {subj} » par {pron_txt} : le verbe s’écrit **{ans}**.'
        expl_en = f'The subject "{subj}" can be replaced by "{pron_en}", so the verb is **{ans}**.'
    if level == 'easy':
        return fr_mc(prompt, ans,
                     [(w, 'agr_subject_verb', f'Remplace « {subj} » par un pronom pour choisir la terminaison.',
                       f'Replace "{subj}" with a pronoun to choose the ending.') for w in wrongs],
                     hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [ans], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


# ── Grade 6 ──────────────────────────────────────────────────────────────────

# (level, sentence, answer, [(wrong, error_type)], subject, 'genre nombre', kind, word_in_parentheses, attributive verb or aux)
_ATTR_CASES = [
    (1, 'Mes cousins sont ___ (partir) en camping.', 'partis',
     [('parti', 'agr_number'), ('partie', 'agr_gender'), ('parties', 'agr_gender')], 'Mes cousins', 'masculin pluriel', 'pp', 'partir', 'sont'),
    (1, 'Maya est ___ (arriver) la première à la patinoire.', 'arrivée',
     [('arrivé', 'agr_gender'), ('arrivées', 'agr_number'), ('arriver', 'conj_participle')], 'Maya', 'féminin singulier', 'pp', 'arriver', 'est'),
    (1, 'Les joueuses sont ___ (devenir) très rapides.', 'devenues',
     [('devenu', 'agr_gender'), ('devenue', 'agr_number'), ('devenus', 'agr_gender')], 'Les joueuses', 'féminin pluriel', 'pp', 'devenir', 'sont'),
    (1, 'Mes sœurs sont ___ (aller) à la bibliothèque.', 'allées',
     [('allé', 'agr_gender'), ('allée', 'agr_number'), ('allés', 'agr_gender')], 'Mes sœurs', 'féminin pluriel', 'pp', 'aller', 'sont'),
    (1, 'La neige est ___ (tomber) toute la nuit.', 'tombée',
     [('tombé', 'agr_gender'), ('tombées', 'agr_number'), ('tomber', 'conj_participle')], 'La neige', 'féminin singulier', 'pp', 'tomber', 'est'),
    (1, 'Ma grand-mère est ___ (naître) en Gaspésie.', 'née',
     [('né', 'agr_gender'), ('nées', 'agr_number'), ('nés', 'agr_gender')], 'Ma grand-mère', 'féminin singulier', 'pp', 'naître', 'est'),
    (1, 'Les pommes du verger semblent ___ (mûr).', 'mûres',
     [('mûr', 'agr_gender'), ('mûre', 'agr_number'), ('mûrs', 'agr_gender')], 'Les pommes du verger', 'féminin pluriel', 'attr', 'mûr', 'semblent'),
    (1, 'La rivière semble ___ (gelé) ce matin.', 'gelée',
     [('gelé', 'agr_gender'), ('gelées', 'agr_number'), ('gelés', 'agr_gender')], 'La rivière', 'féminin singulier', 'attr', 'gelé', 'semble'),
    (1, 'Les chemins forestiers restent ___ (glissant) en hiver.', 'glissants',
     [('glissant', 'agr_number'), ('glissante', 'agr_gender'), ('glissantes', 'agr_gender')], 'Les chemins forestiers', 'masculin pluriel', 'attr', 'glissant', 'restent'),
    (1, 'Cette tarte aux bleuets est ___ (délicieux).', 'délicieuse',
     [('délicieux', 'agr_gender'), ('délicieuses', 'agr_number')], 'Cette tarte aux bleuets', 'féminin singulier', 'attr', 'délicieux', 'est'),
    (2, 'Les nuages deviennent ___ (gris) avant l’orage.', 'gris',
     [('grise', 'agr_gender'), ('grises', 'agr_gender')], 'Les nuages', 'masculin pluriel', 'attr', 'gris', 'deviennent'),
    (2, 'Léa et Samir sont ___ (venir) en autobus.', 'venus',
     [('venu', 'agr_number'), ('venue', 'agr_gender'), ('venues', 'agr_gender')], 'Léa et Samir', 'masculin pluriel (un nom féminin + un nom masculin)', 'pp', 'venir', 'sont'),
    (2, 'Ma sœur et ma cousine sont ___ (rentrer) tard.', 'rentrées',
     [('rentré', 'agr_gender'), ('rentrés', 'agr_gender'), ('rentrée', 'agr_number')], 'Ma sœur et ma cousine', 'féminin pluriel', 'pp', 'rentrer', 'sont'),
    (2, 'Les fenêtres de la classe restent ___ (ouvert).', 'ouvertes',
     [('ouvert', 'agr_gender'), ('ouverts', 'agr_gender'), ('ouverte', 'agr_number')], 'Les fenêtres de la classe', 'féminin pluriel (noyau « fenêtres »)', 'attr', 'ouvert', 'restent'),
    (2, 'Mes amies paraissent ___ (fatigué) après la course.', 'fatiguées',
     [('fatigué', 'agr_gender'), ('fatigués', 'agr_gender'), ('fatiguée', 'agr_number')], 'Mes amies', 'féminin pluriel', 'attr', 'fatigué', 'paraissent'),
    (2, 'La boîte de crayons est ___ (tomber) par terre.', 'tombée',
     [('tombé', 'agr_gender'), ('tombés', 'agr_gender'), ('tombées', 'agr_number')], 'La boîte de crayons', 'féminin singulier (noyau « boîte »)', 'pp', 'tomber', 'est'),
]


def fr_g6_accord_attribut_pp_gen(level='medium'):
    """FR-AGR-016/017 — Accorder l’attribut du sujet et le participe passé employé avec être."""
    if level == 'easy':
        pool = [c for c in _ATTR_CASES if c[0] == 1]
    elif level == 'hard':
        pool = [c for c in _ATTR_CASES if c[0] == 2]
    else:
        pool = _ATTR_CASES
    _lvl, sent, ans, wrongs, subj, gn, kind, word, verb = random.choice(pool)
    if level == 'easy':
        prompt = f'Choisis la forme bien accordée du mot entre parenthèses : {sent}'
    else:
        prompt = f'Écris le mot entre parenthèses bien accordé : {sent}'
    if kind == 'pp':
        hint_fr = 'Le participe passé employé avec l’auxiliaire « être » s’accorde avec le sujet. Trouve le sujet, puis son genre et son nombre.'
        hint_en = 'A past participle used with "être" agrees with the subject. Find the subject, then its gender and number.'
        expl_fr = (f'« {ans} » est le participe passé de « {word} », employé avec l’auxiliaire « être » ({verb}) : '
                   f'il s’accorde avec le sujet « {subj} », {gn} → **{ans}**.')
        expl_en = f'"{ans}" is a past participle used with "être", so it agrees with the subject "{subj}" → **{ans}**.'
    else:
        hint_fr = (f'« {verb} » est un verbe attributif : l’adjectif attribut du sujet s’accorde avec le sujet. '
                   'Trouve le sujet, puis son genre et son nombre.')
        hint_en = f'"{verb}" is a linking verb: the subject complement agrees with the subject. Find the subject, then its gender and number.'
        expl_fr = (f'« {ans} » est attribut du sujet (après le verbe attributif « {verb} ») : '
                   f'il s’accorde avec le sujet « {subj} », {gn} → **{ans}**.')
        expl_en = f'"{ans}" is a subject complement (after the linking verb "{verb}"), so it agrees with "{subj}" → **{ans}**.'
    if level == 'easy':
        fb = {
            'agr_gender': ('Vérifie le genre du sujet.', 'Check the gender of the subject.'),
            'agr_number': ('Vérifie le nombre du sujet.', 'Check the number of the subject.'),
            'conj_participle': ('Après « être », on n’écrit pas l’infinitif (-er) : on écrit le participe passé.',
                                'After "être", use the past participle, not the infinitive.'),
        }
        return fr_mc(prompt, ans, [(w, e, fb[e][0], fb[e][1]) for w, e in wrongs], hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [ans], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')
