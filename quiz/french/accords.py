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

# Elision before a vowel. 'h' is deliberately absent: the only h-word in the lexicon
# (hibou) has an h aspiré (le hibou, ce hibou).
_VOWELS = 'aeiouyéèêëàâîïôûœ'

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
    return bool(word) and word[0].lower() in _VOWELS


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

def fr_g3_genre_nombre_nom_gen(level='medium'):
    """FR-AGR-001/002 — Identifier le genre et le nombre du nom."""
    nouns, _ = _lex()
    n = random.choice(nouns)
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
    g_ans = _G_FR[n['gender']]
    if level == 'easy':
        ans = _cap(g_ans)
        wrong = 'Féminin' if n['gender'] == 'm' else 'Masculin'
        prompt = f'Quel est le **genre** du nom dans le groupe du nom **{phrase}**?'
        hint_fr = f'Essaie de dire « un {n["sg"]} » et « une {n["sg"]} » : lequel se dit bien?'
        hint_en = f'Try saying "un {n["sg"]}" (masculine) and "une {n["sg"]}" (feminine): which one sounds right?'
        expl_fr = f'On dit « {n["det_indef"]} {n["sg"]} » : le nom « {n["sg"]} » est **{g_ans}**.'
        expl_en = f'We say "{n["det_indef"]} {n["sg"]}", so the noun is **{_G_EN[n["gender"]]}**.'
        return fr_mc(prompt, ans, [(wrong, 'agr_gender', f'On dit « {n["det_indef"]} {n["sg"]} ».', f'We say "{n["det_indef"]} {n["sg"]}".')],
                     hint_fr, hint_en, expl_fr, expl_en)
    nb = _N_FR[number]
    ans = f'{_cap(g_ans)} {nb}'
    all_opts = ['Masculin singulier', 'Féminin singulier', 'Masculin pluriel', 'Féminin pluriel']
    prompt = f'Indique le **genre** et le **nombre** du nom dans le groupe du nom **{phrase}**.'
    hint_fr = (f'Pour le genre, essaie « un {n["sg"]} » ou « une {n["sg"]} ». '
               'Pour le nombre, regarde le déterminant : un seul ou plusieurs?')
    hint_en = (f'For gender, try "un {n["sg"]}" or "une {n["sg"]}". '
               'For number, look at the determiner: one or several?')
    nb_why = f'le déterminant « {det} » indique ' + ('un seul' if number == 'sg' else 'plusieurs')
    expl_fr = (f'On dit « {n["det_indef"]} {n["sg"]} » : le nom est {g_ans}. '
               f'De plus, {nb_why}. « {phrase} » est donc **{ans.lower()}**.')
    expl_en = (f'We say "{n["det_indef"]} {n["sg"]}" ({_G_EN[n["gender"]]}), and the determiner "{det}" shows '
               f'{"one" if number == "sg" else "several"}: **{_G_EN[n["gender"]]} {_N_EN[number]}**.')
    distractors = []
    for o in all_opts:
        if o != ans:
            err = 'agr_gender' if o.endswith(nb) else 'agr_number'
            distractors.append((o, err, 'Vérifie à la fois le genre et le nombre.', 'Check both gender and number.'))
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
    adj = random.choice([a for a in adjs if a['regular']])
    plural = level == 'hard'
    frame, _n = _fem_frame(adj, nouns, plural=plural)
    target = adj['fp'] if plural else adj['fs']
    if plural:
        prompt = f'Écris l’adjectif **{adj["ms"]}** au féminin pluriel : {frame}.'
        hint_fr = 'Forme d’abord le féminin, puis ajoute la marque du pluriel.'
        hint_en = 'First make it feminine, then add the plural mark.'
        expl_fr = f'Au féminin, on ajoute un -e, et au pluriel, un -s : « {adj["ms"]} » devient **{target}**.'
        expl_en = f'Feminine adds -e, plural adds -s: "{adj["ms"]}" becomes **{target}**.'
    else:
        prompt = f'Écris l’adjectif **{adj["ms"]}** au féminin singulier : {frame}.'
        hint_fr = 'Pour former le féminin de la plupart des adjectifs, on ajoute une lettre à la fin.'
        hint_en = 'To make most adjectives feminine, you add one letter at the end.'
        expl_fr = f'Au féminin, on ajoute un -e : « {adj["ms"]} » devient **{target}**.'
        expl_en = f'For the feminine, add -e: "{adj["ms"]}" becomes **{target}**.'
    if level == 'easy':
        return fr_mc(prompt, target, [
            (adj['ms'], 'agr_gender', 'N’oublie pas la marque du féminin (-e).', 'Remember the feminine -e.'),
            (adj['fp'], 'agr_number', 'Il y a une seule chose : pas de -s du pluriel.', 'There is only one: no plural -s.'),
            (adj['mp'], 'agr_gender', 'C’est le masculin pluriel.', 'That is the masculine plural.'),
        ], hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [target], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


def fr_g3_pluriel_regulier_gen(level='medium'):
    """FR-AGR-005 — Former le pluriel régulier (+s)."""
    nouns, _ = _lex()
    n = random.choice([x for x in nouns if x['pl_rule'] == 's'])
    prompt = f'Écris le nom **{n["sg"]}** au pluriel : des ___.'
    hint_fr = 'Pour former le pluriel de la plupart des noms, on ajoute une lettre muette à la fin.'
    hint_en = 'To make most nouns plural, you add a silent letter at the end.'
    expl_fr = f'Au pluriel, on ajoute un -s : un {n["sg"]} → des **{n["pl"]}**.' if n['gender'] == 'm' \
        else f'Au pluriel, on ajoute un -s : une {n["sg"]} → des **{n["pl"]}**.'
    expl_en = f'Regular plural adds -s: des **{n["pl"]}**.'
    if level == 'easy':
        sg = n['sg']
        distractors = [(sg, 'agr_number', 'N’oublie pas la marque du pluriel.', 'Remember the plural mark.')]
        if sg.endswith('e'):
            distractors.append((sg + 'nt', 'agr_number', 'La terminaison -nt est celle des verbes (ils chantent). Un nom prend un -s au pluriel.',
                                '-nt is a verb ending; a noun takes -s in the plural.'))
        else:
            distractors.append((sg + 'es', 'agr_number', 'Il suffit d’ajouter -s.', 'Simply add -s.'))
        if sg[-1] in 'aiouéy':
            distractors.append((sg + 'x', 'agr_number', 'Ce nom prend un -s au pluriel, pas un -x.', 'This noun takes -s, not -x.'))
        return fr_mc(prompt, n['pl'], distractors, hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [n['pl']], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


def fr_g3_accord_determinant_gen(level='medium'):
    """FR-AGR-007 — Accorder le déterminant avec le nom."""
    nouns, _ = _lex()
    # Invariable nouns (souris, nez…) are excluded: « ___ souris » would accept both « ma » and « mes ».
    consonant = [x for x in nouns if x['pl_rule'] != 'inv' and x['det_sg'] != 'l’']
    vowel = [x for x in nouns if x['pl_rule'] != 'inv' and x['det_sg'] == 'l’']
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
    g_txt, nb_txt = _G_FR[n['gender']], _N_FR[number]
    extra_fr = ''
    labels = [m_d, f_d, pl_d]
    if number == 'pl':
        ans = pl_d
        extra_fr = f' Au pluriel, « {pl_d} » est le même au masculin et au féminin.'
    elif is_vowel and m_d in ('mon', 'ton'):
        ans = m_d
        if n['gender'] == 'f':
            extra_fr = (f' Attention : devant un nom féminin qui commence par une voyelle, on écrit « {m_d} » '
                        f'et non « {f_d} » (on ne dit pas « {f_d} {word} »).')
    elif is_vowel and m_d == 'ce' and n['gender'] == 'm':
        ans = 'cet'
        labels.append('cet')
        extra_fr = ' Attention : devant un nom masculin qui commence par une voyelle, « ce » devient « cet ».'
    else:
        ans = m_d if n['gender'] == 'm' else f_d
    prompt = f'Choisis le bon déterminant pour accorder le groupe du nom : **___ {word}**.'
    hint_fr = 'Le nom est le donneur d’accord : trouve son genre (un ou une?) et son nombre (un seul ou plusieurs?).'
    hint_en = 'The noun gives the agreement: find its gender (un or une?) and its number (one or several?).'
    expl_fr = f'Le nom donneur « {word} » est {g_txt} {nb_txt} : on écrit **{ans} {word}**.{extra_fr}'
    expl_en = f'"{word}" is {_G_EN[n["gender"]]} {_N_EN[number]}: write **{ans} {word}**.'
    distractors = []
    for d in labels:
        if d == ans:
            continue
        if d == pl_d or number == 'pl':
            err, fb_fr, fb_en = 'agr_number', f'« {d} » ne va pas avec le nombre du nom ({nb_txt}).', 'Check the number (singular/plural).'
        elif is_vowel and n['gender'] == 'f' and d in ('ma', 'ta'):
            err, fb_fr, fb_en = 'agr_gender', f'Devant une voyelle, on écrit « {m_d} {word} », même au féminin.', f'Before a vowel, use "{m_d}" even for a feminine noun.'
        elif d == 'ce' and ans == 'cet':
            err, fb_fr, fb_en = 'agr_gender', f'Devant un nom masculin qui commence par une voyelle, on écrit « cet {word} ».', 'Before a vowel, "ce" becomes "cet".'
        else:
            err, fb_fr, fb_en = 'agr_gender', f'« {d} » ne va pas avec le genre du nom ({g_txt}).', 'Check the gender (masculine/feminine).'
        distractors.append((d, err, fb_fr, fb_en))
    return fr_mc(prompt, ans, distractors, hint_fr, hint_en, expl_fr, expl_en)


# ── Grade 4 ──────────────────────────────────────────────────────────────────

_FEM_RULES = {
    'eux_euse': ('Les adjectifs en -eux font leur féminin en -euse.', 'Adjectives ending in -eux become -euse in the feminine.'),
    'f_ve': ('Les adjectifs en -f font leur féminin en -ve.', 'Adjectives ending in -f become -ve in the feminine.'),
    'double': ('Cet adjectif double sa consonne finale devant le -e du féminin.', 'This adjective doubles its final consonant before the feminine -e.'),
    'er_ere': ('Les adjectifs en -er font leur féminin en -ère (avec un accent grave).', 'Adjectives ending in -er become -ère (grave accent) in the feminine.'),
}


def fr_g4_feminin_particulier_gen(level='medium'):
    """FR-AGR-004 — Former le féminin particulier (-eux/-euse, -f/-ve, -er/-ère, double consonne)."""
    nouns, adjs = _lex()
    adj = random.choice([a for a in adjs if not a['regular']])
    plural = level == 'hard'
    frame, _n = _fem_frame(adj, nouns, plural=plural)
    target = adj['fp'] if plural else adj['fs']
    if adj['fem_rule'] == 'irreg':
        rule_fr, rule_en = adj['fem_note']
        hint_fr = 'Ce féminin ne se forme pas seulement en ajoutant un -e. Dis le groupe du nom à voix haute pour l’entendre.'
        hint_en = 'This feminine is not made by just adding -e. Say the noun phrase aloud to hear it.'
    else:
        rule_fr, rule_en = _FEM_RULES[adj['fem_rule']]
        m_ms, m_fs = adj['model']
        hint_fr = f'Observe la fin de l’adjectif. Un autre adjectif qui se termine de la même façon : « {m_ms} → {m_fs} ».'
        hint_en = f'Look at the ending. Another adjective with the same ending: "{m_ms} → {m_fs}".'
    if plural:
        prompt = f'Écris l’adjectif **{adj["ms"]}** au féminin pluriel : {frame}.'
        expl_fr = f'{rule_fr} Au pluriel, on ajoute un -s : **{target}**.'
        expl_en = f'{rule_en} Plural adds -s: **{target}**.'
    else:
        prompt = f'Écris l’adjectif **{adj["ms"]}** au féminin singulier : {frame}.'
        expl_fr = f'{rule_fr} Réponse : **{target}**.'
        expl_en = f'{rule_en} Answer: **{target}**.'
    if level == 'easy':
        cands = [
            (adj['ms'] + 'e', 'agr_gender', 'Ce féminin ne se forme pas seulement en ajoutant -e.', 'This feminine is not just -e.'),
            (adj['ms'], 'agr_gender', 'Il faut la forme du féminin.', 'Use the feminine form.'),
            (adj['fp'], 'agr_number', 'Il y a une seule chose : pas de -s du pluriel.', 'Only one thing: no plural -s.'),
        ]
        distractors = [c for c in cands if c[0] != target]
        return fr_mc(prompt, target, distractors, hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [target], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


def fr_g4_pluriel_particulier_gen(level='medium'):
    """FR-AGR-006 — Former le pluriel particulier (-eau→-eaux, -al→-aux, -ou→-oux, invariables)."""
    nouns, _ = _lex()
    n = random.choice([x for x in nouns if x['pl_rule'] != 's'])
    rules = {
        'eau_x': ('Les noms en -eau prennent un -x au pluriel.', 'Nouns ending in -eau take -x in the plural.'),
        'al_aux': ('La plupart des noms en -al forment leur pluriel en -aux.', 'Most nouns ending in -al change to -aux in the plural.'),
        'ou_x': ('Ce nom fait partie des 7 noms en -ou qui prennent un -x au pluriel (bijou, caillou, chou, genou, hibou, joujou, pou).',
                 'This noun is one of the 7 nouns ending in -ou that take -x in the plural.'),
        'inv': ('Les noms déjà terminés par -s, -x ou -z au singulier ne changent pas au pluriel.',
                'Nouns already ending in -s, -x or -z do not change in the plural.'),
    }
    r_fr, r_en = rules[n['pl_rule']]
    prompt = f'Écris le nom **{n["sg"]}** au pluriel : des ___.'
    hint_fr = 'Regarde bien la fin du nom au singulier : certaines finales (-eau, -al, -ou, -s, -x, -z) ont un pluriel particulier.'
    hint_en = 'Look closely at how the singular noun ends: some endings (-eau, -al, -ou, -s, -x, -z) have a special plural.'
    expl_fr = f'{r_fr} Réponse : des **{n["pl"]}**.'
    expl_en = f'{r_en} Answer: des **{n["pl"]}**.'
    if level == 'easy':
        sg = n['sg']
        wrong = {
            'eau_x': [sg + 's', sg[:-3] + 'aux'],          # oiseaus, oisaux (same sound, wrong spelling)
            'al_aux': [sg + 's', sg[:-2] + 'eaux'],         # chevals, cheveaux
            'ou_x': [sg + 's'],                             # hibous
            'inv': [sg + 's', sg + 'es'],                   # nezs, sourises
        }[n['pl_rule']]
        distractors = [(w, 'agr_number', r_fr, r_en) for w in list(dict.fromkeys(wrong)) if w != n['pl']]
        return fr_mc(prompt, n['pl'], distractors[:3], hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [n['pl']], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


def _adj_feature_err(adj, form, gender, number):
    """Tag a wrong adjective form: number error if no form with the right number matches, else gender."""
    for g in ('m', 'f'):
        if _adj_form(adj, g, number) == form:
            return 'agr_gender'
    return 'agr_number'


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
    prompt = f'Accorde l’adjectif « {adj["ms"]} » dans le groupe du nom : **{frame}**.'
    g_fr, nb_fr = _G_FR[n['gender']], _N_FR[number]
    hint_fr = f'Le nom « {noun_w} » est le donneur d’accord. Est-il masculin ou féminin? singulier ou pluriel?'
    hint_en = f'The noun "{noun_w}" gives the agreement. Is it masculine or feminine? Singular or plural?'
    expl_fr = f'Le nom donneur « {noun_w} » est {g_fr} {nb_fr} : l’adjectif receveur s’écrit **{ans}** (« {full} »).'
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


def fr_g4_accord_gn_gen(level='medium'):
    """FR-AGR-010/011/012 — Accorder le groupe du nom (donneur et receveurs)."""
    nouns, adjs = _lex()
    if level == 'easy':
        pairs = _pairs(nouns, adjs, adj_filter=lambda a: a['regular'])
    else:
        pairs = _pairs(nouns, adjs)
    n, adj = random.choice(pairs)
    g = n['gender']
    g_fr, g_en = _G_FR[g], _G_EN[g]

    if level == 'hard':
        sg_gn = _def_gn(n, adj, g, 'sg', 'sg', g, 'sg')
        pl_words = _gn_words(n['pl'], _adj_form(adj, g, 'pl'), adj)
        ans_words = ' '.join(pl_words)
        prompt = f'Écris ce groupe du nom au pluriel : **{sg_gn}** → les ___'
        hint_fr = 'Le nom est le donneur d’accord : écris d’abord ce nom au pluriel, puis accorde l’adjectif receveur avec lui.'
        hint_en = 'The noun gives the agreement: make it plural, then agree the adjective with it.'
        expl_fr = (f'Le nom donneur « {n["pl"]} » est {g_fr} pluriel : le déterminant et l’adjectif (les receveurs) '
                   f's’accordent avec lui → **les {ans_words}**.')
        expl_en = f'The head noun "{n["pl"]}" is {g_en} plural; the determiner and adjective agree with it → **les {ans_words}**.'
        return fr_typed(prompt, [ans_words, f'les {ans_words}'], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')

    number = random.choice(['sg', 'pl'])
    ans = _def_gn(n, adj, g, number, number, g, number)
    valid = {_def_gn(n, adj, g, x, x, g, x) for x in ('sg', 'pl')}
    nb_fr = _N_FR[number]
    singles, doubles = [], []
    other = {'sg': 'pl', 'pl': 'sg'}
    for d_num, n_num, a_g, a_num in itertools.product(('sg', 'pl'), ('sg', 'pl'), ('m', 'f'), ('sg', 'pl')):
        s = _def_gn(n, adj, g, d_num, n_num, a_g, a_num)
        if s in valid:
            continue
        wrong_parts = []
        if d_num != number:
            wrong_parts.append('det')
        if n_num != number:
            wrong_parts.append('nom')
        if a_g != g or a_num != number:
            wrong_parts.append('adj')
        if not wrong_parts:
            continue
        err = 'agr_number' if (d_num != number or n_num != number or a_num != number) else 'agr_gender'
        bad_noun = _noun_form(n, n_num)
        bad_adj = _adj_form(adj, a_g, a_num)
        if 'nom' in wrong_parts and n['sg'] != n['pl']:
            fb_fr = (f'Le nom donneur « {bad_noun} » est au {_N_FR[n_num]} : le déterminant et l’adjectif '
                     f'doivent être au {_N_FR[n_num]} aussi.')
        elif 'det' in wrong_parts:
            fb_fr = f'Le déterminant n’a pas le même nombre que le nom donneur « {bad_noun} ».'
        else:
            fb_fr = f'L’adjectif « {bad_adj} » n’a pas le même genre ou le même nombre que le nom donneur « {bad_noun} ».'
        item = (s, err, fb_fr, 'Every word of the noun phrase must agree with the head noun.')
        (singles if len(wrong_parts) == 1 else doubles).append(item)
    singles = list({x[0]: x for x in singles}.values())
    doubles = list({x[0]: x for x in doubles}.values())
    distractors = pick_distinct(singles, 3)
    if len(distractors) < 3:
        distractors += pick_distinct(doubles, 3 - len(distractors))
    prompt = 'Quel groupe du nom est bien accordé?'
    hint_fr = 'Trouve le nom donneur, puis vérifie que le déterminant et l’adjectif ont le même genre et le même nombre que lui.'
    hint_en = 'Find the head noun, then check that the determiner and the adjective have its gender and number.'
    expl_fr = (f'Le nom donneur « {_noun_form(n, number)} » est {g_fr} {nb_fr} : le déterminant et l’adjectif (les receveurs) '
               f'prennent ce genre et ce nombre → **{ans}**.')
    expl_en = f'The head noun is {g_en} {_N_EN[number]}; the determiner and adjective agree with it → **{ans}**.'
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
    prompt = f'Accorde le verbe avec son sujet (au présent) : {sent}'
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
    prompt = f'Accorde le mot entre parenthèses : {sent}'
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
