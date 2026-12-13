"""
Deterministic French conjugation generators (Grades 3-6, PFEQ).

All inflected forms come from the curated verb table in quiz/french/data/verbs.json
(never naive suffix guessing for irregular verbs).

The subject pronoun is chosen ONCE per question (il/elle, ils/elles) and reused in the
prompt, hint and explanation so the three always agree.
"""
import random

from .kit import elide_je, fr_mc, fr_tokens, fr_typed, pick_distinct
from .variant import filter_variant, load_data

PERSONS = [
    ('Je', '1re personne du singulier', '1st person singular'),
    ('Tu', '2e personne du singulier', '2nd person singular'),
    ('Il', '3e personne du singulier', '3rd person singular'),
    ('Nous', '1re personne du pluriel', '1st person plural'),
    ('Vous', '2e personne du pluriel', '2nd person plural'),
    ('Ils', '3e personne du pluriel', '3rd person plural'),
]
_PRON_GROUP = ['je', 'tu', 'il/elle', 'nous', 'vous', 'ils/elles']

_TENSE_LABELS = {
    'present': ('au présent de l’indicatif', 'in the present tense'),
    'imparfait': ('à l’imparfait', 'in the imperfect tense'),
    'futur': ('au futur simple', 'in the simple future'),
    'conditionnel': ('au conditionnel présent', 'in the present conditional'),
}

_AUX_PRES = {
    'avoir': ['ai', 'as', 'a', 'avons', 'avez', 'ont'],
    'être': ['suis', 'es', 'est', 'sommes', 'êtes', 'sont'],
}

_VOWELS = 'aeiouyéèêàâîôûh'


def _verbs(regular=None, max_grade=6, group=None, with_imperatif=False):
    raw = filter_variant(load_data('verbs.json')['verbs'])
    out = []
    for v in raw:
        if v.get('min_grade', 3) > max_grade:
            continue
        if regular is not None and v.get('regular') != regular:
            continue
        if group is not None and v.get('group') != group:
            continue
        if with_imperatif and not v.get('imperatif'):
            continue
        out.append(v)
    return out


def _cap(s):
    return s[:1].upper() + s[1:]


def _pick_subject(idx):
    """Choose the displayed subject pronoun once: returns (Pronoun, gender or None)."""
    if idx == 2:
        return ('Elle', 'f') if random.random() < 0.5 else ('Il', 'm')
    if idx == 5:
        return ('Elles', 'f') if random.random() < 0.5 else ('Ils', 'm')
    return PERSONS[idx][0], None


def _subj_blank(idx, pron, first_word):
    if idx == 0:
        return 'J’___' if first_word[:1].lower() in _VOWELS else 'Je ___'
    return f'{pron} ___'


def _subj_full(idx, pron, verb_form):
    if idx == 0:
        return _cap(elide_je(verb_form))
    return f'{pron} {verb_form}'


def _pron_low(idx, pron):
    return 'je' if idx == 0 else pron.lower()


def _spelling_note(v, form):
    """Explain -ger / -cer spelling changes when they occur."""
    inf = v['infinitive']
    if inf.endswith('ger') and ('gea' in form or 'geo' in form):
        return (' On ajoute un « e » après le « g » devant a ou o pour garder le son « j ».',
                ' An "e" is added after "g" before a or o to keep the soft g sound.')
    if inf.endswith('cer') and 'ç' in form:
        return (' On met une cédille sous le « c » devant a ou o pour conserver le son « s ».',
                ' A cedilla goes under "c" before a or o to keep the s sound.')
    return '', ''


def _person_owner(v, tense, form):
    idxs = [i for i in range(6) if v[tense][i] == form]
    return ' ou '.join(f'« {_PRON_GROUP[i]} »' for i in idxs)


_PRESENT_ENDINGS = {
    1: ('-e, -es, -e, -ons, -ez, -ent', 'aimer'),
    2: ('-is, -is, -it, -issons, -issez, -issent', 'finir'),
}


def _iss_note(v, tense, idx):
    """2nd-group verbs (finir) insert -iss- in the present plural and the whole imparfait."""
    if v.get('group') != 2 or not (tense == 'imparfait' or (tense == 'present' and idx >= 3)):
        return '', ''
    stem = v['infinitive'][:-2]
    if tense == 'present':
        return (f' Au pluriel, les verbes comme « finir » ajoutent « -iss- » avant la terminaison : '
                f'nous {stem}issons, vous {stem}issez, ils {stem}issent.',
                ' In the plural, verbs like "finir" add "-iss-" before the ending.')
    return (f' À l’imparfait, les verbes comme « finir » gardent « -iss- » à toutes les personnes ({v[tense][idx]}).',
            ' In the imperfect, verbs like "finir" keep "-iss-" for every person.')


_FUT_ENDINGS = ['ai', 'as', 'a', 'ons', 'ez', 'ont']
_COND_ENDINGS = ['ais', 'ais', 'ait', 'ions', 'iez', 'aient']


def _future_stem_help(v, tense, idx):
    """Futur simple / conditionnel: name the stem (saur-, verr-, pourr-…) and show stem + ending.

    Returns (hint_fr, hint_en, expl_fr, expl_en); empty strings for the other tenses.
    """
    if tense not in ('futur', 'conditionnel'):
        return '', '', '', ''
    ends = _FUT_ENDINGS if tense == 'futur' else _COND_ENDINGS
    form = v[tense][idx]
    end = ends[idx]
    stem = form[:-len(end)]
    inf = v['infinitive']
    regular_stem = inf[:-1] if inf.endswith('re') else inf
    ends_txt = ', '.join('-' + e for e in ends)
    if tense == 'futur':
        rule_fr = f'Au futur simple, on ajoute au radical du futur les terminaisons {ends_txt}.'
        rule_en = f'In the simple future, add {ends_txt} to the future stem.'
        stem_word_fr, stem_word_en = 'radical du futur', 'future stem'
    else:
        rule_fr = (f'Au conditionnel présent, on prend le même radical qu’au futur simple et on ajoute '
                   f'les terminaisons de l’imparfait : {ends_txt}.')
        rule_en = f'In the present conditional, take the future stem and add the imperfect endings: {ends_txt}.'
        stem_word_fr, stem_word_en = 'radical du futur', 'future stem'
    if stem != regular_stem:
        if tense == 'futur':
            tip_fr, tip_en = 'il se termine quand même par la lettre r', 'it still ends with the letter r'
        else:
            tip_fr, tip_en = 'pense au futur simple : « demain, je … »', 'think of the simple future: "demain, je …"'
        hint_fr = (f' Attention : « {inf} » est irrégulier. Son {stem_word_fr} ne ressemble pas à l’infinitif '
                   f'({tip_fr}). {rule_fr}')
        hint_en = (f' Careful: "{inf}" is irregular. Its {stem_word_en} does not look like the infinitive '
                   f'({tip_en}). {rule_en}')
        expl_fr = (f' « {inf} » est irrégulier : son {stem_word_fr} est « {stem}- » (pas « {regular_stem}- »). '
                   f'{stem} + -{end} = {form}.')
        expl_en = f' "{inf}" is irregular: its {stem_word_en} is "{stem}-". {stem} + -{end} = {form}.'
    else:
        if inf.endswith('re'):
            base_fr = f'l’infinitif sans son « e » final (« {stem}- »)'
            base_en = f'the infinitive without its final e ("{stem}-")'
        else:
            base_fr = f'l’infinitif « {inf} »'
            base_en = f'the infinitive "{inf}"'
        hint_fr = f' {rule_fr} Pour ce verbe, le radical est {"l’infinitif sans son « e » final" if inf.endswith("re") else "l’infinitif"}.'
        hint_en = f' {rule_en} For this verb, the stem is the infinitive{" without its final e" if inf.endswith("re") else ""}.'
        expl_fr = f' Radical : {base_fr}, puis la terminaison -{end} : {stem} + -{end} = {form}.'
        expl_en = f' Stem: {base_en}, then the ending -{end}: {stem} + -{end} = {form}.'
    return hint_fr, hint_en, expl_fr, expl_en


def _conjugate_exercise(v, tense, level, idx=None):
    if idx is None:
        if level == 'hard':
            # Plural persons and tu carry the endings children miss most (-ons, -ez, -ent, -s).
            idx = random.choice([1, 3, 4, 5, 3, 4, 5])
        else:
            idx = random.randrange(6)
    correct = v[tense][idx]
    obj = random.choice(v.get('objects') or [v['object']])
    pron, _g = _pick_subject(idx)
    p_low = _pron_low(idx, pron)
    t_fr, t_en = _TENSE_LABELS[tense]
    blank = _subj_blank(idx, pron, correct)
    typed = level != 'easy'
    prompt = f'Conjugue le verbe **{v["infinitive"]}** {t_fr} : {blank} {obj}.'
    if typed:
        hint_fr = (f'Pronom de conjugaison : « {p_low} » ({PERSONS[idx][1]}). '
                   f'Écris le verbe avec la terminaison {t_fr} qui va avec cette personne.')
        hint_en = f'Subject pronoun: "{p_low}" ({PERSONS[idx][2]}). Write the verb with the ending {t_en} that goes with this person.'
    else:
        hint_fr = (f'Pronom de conjugaison : « {p_low} » ({PERSONS[idx][1]}). '
                   f'Choisis la terminaison {t_fr} qui va avec cette personne.')
        hint_en = f'Subject pronoun: "{p_low}" ({PERSONS[idx][2]}). Pick the ending {t_en} that goes with this person.'
    if tense == 'present' and v.get('regular') and v.get('group') in _PRESENT_ENDINGS:
        endings, model = _PRESENT_ENDINGS[v['group']]
        hint_fr += f' Au présent, les verbes comme « {model} » se terminent par {endings}.'
        hint_en += f' In the present, verbs like "{model}" end in {endings}.'
    if _spelling_note(v, correct)[0]:
        if v['infinitive'].endswith('ger'):
            hint_fr += ' Attention : devant a ou o, les verbes en -ger ont besoin d’un « e » après le « g » pour garder le son « j ».'
            hint_en += ' Careful: before a or o, -ger verbs need an "e" after the "g" to keep the soft g sound.'
        else:
            hint_fr += ' Attention : devant a ou o, les verbes en -cer ont besoin d’une cédille pour garder le son « s ».'
            hint_en += ' Careful: before a or o, -cer verbs need a cedilla to keep the s sound.'
    fh_fr, fh_en, fe_fr, fe_en = _future_stem_help(v, tense, idx)
    hint_fr += fh_fr
    hint_en += fh_en
    full = _subj_full(idx, pron, correct)
    note_fr, note_en = _spelling_note(v, correct)
    iss_fr, iss_en = _iss_note(v, tense, idx)
    expl_fr = (f'Avec « {p_low} » ({PERSONS[idx][1]}), le verbe « {v["infinitive"]} » {t_fr} s’écrit **{correct}** : '
               f'« {full} {obj}. »{note_fr}{iss_fr}{fe_fr}')
    expl_en = (f'With "{p_low}" ({PERSONS[idx][2]}), "{v["infinitive"]}" {t_en} is **{correct}**: '
               f'"{full} {obj}."{note_en}{iss_en}{fe_en}')

    if level == 'easy':
        other_persons = list(dict.fromkeys(v[tense][i] for i in range(6) if v[tense][i] != correct))
        if tense == 'conditionnel':
            tense_pool = ('futur', 'imparfait')
        else:
            tense_pool = tuple(t for t in ('present', 'imparfait', 'futur') if t != tense)
        other_tenses = []
        for t in tense_pool:
            f = v[t][idx]
            if f != correct and f not in other_persons and f not in [x[0] for x in other_tenses]:
                other_tenses.append((f, t))
        distractors = []
        for d in pick_distinct(other_persons, 2):
            distractors.append((d, 'conj_person', f'« {d} » va avec {_person_owner(v, tense, d)}, pas avec « {p_low} ».',
                                'This ending belongs to another person.'))
        for d, t in pick_distinct(other_tenses, 1):
            distractors.append((d, 'conj_tense', f'« {d} » est {_TENSE_LABELS[t][0]}, pas {t_fr}.',
                                f'This form is {_TENSE_LABELS[t][1]}, not {t_en}.'))
        return fr_mc(prompt, correct, distractors, hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [correct], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


def _sentence_with(v, tense, idx, pron):
    form = v[tense][idx]
    return f'{_subj_full(idx, pron, form)} {v["object"]}.', form


# A believable wrong infinitive for each irregular verb: (word, error code, why fr, why en).
_INF_TRAPS = {
    'être': ('étre', 'orth_accent', '« être » s’écrit avec un accent circonflexe sur le e.', '"être" takes a circumflex accent.'),
    'avoir': ('avoire', 'conj_infinitive', 'Les verbes en -oir ne prennent pas de e final : avoir.', '-oir verbs have no final e: avoir.'),
    'aller': ('allir', 'conj_infinitive', 'On dit « il faut aller », pas « allir » : c’est un verbe en -er.', 'We say "il faut aller".'),
    'faire': ('fair', 'orth_silent_letter', 'L’infinitif « faire » se termine par un e qu’on n’entend pas.', '"faire" ends with a silent e.'),
    'dire': ('dir', 'orth_silent_letter', 'L’infinitif « dire » se termine par un e qu’on n’entend pas.', '"dire" ends with a silent e.'),
    'venir': ('viendre', 'conj_infinitive', 'On dit « il faut venir » : l’infinitif ne garde pas le radical « viend- » du futur.', 'We say "il faut venir".'),
    'voir': ('voyer', 'conj_infinitive', 'On dit « il faut voir » : « voy- » est un radical de conjugaison, pas l’infinitif.', 'We say "il faut voir".'),
    'pouvoir': ('pouvir', 'conj_infinitive', 'On dit « il faut pouvoir » : ce verbe se termine par -oir.', 'This verb ends in -oir.'),
    'vouloir': ('voulir', 'conj_infinitive', 'On dit « vouloir » : ce verbe se termine par -oir.', 'This verb ends in -oir.'),
    'prendre': ('prender', 'conj_infinitive', 'On dit « il faut prendre » : ce verbe se termine par -re.', 'This verb ends in -re.'),
    'savoir': ('savir', 'conj_infinitive', 'On dit « il faut savoir » : ce verbe se termine par -oir.', 'This verb ends in -oir.'),
    'devoir': ('devir', 'conj_infinitive', 'On dit « devoir » : ce verbe se termine par -oir.', 'This verb ends in -oir.'),
    'mettre': ('mettir', 'conj_infinitive', 'On dit « il faut mettre » : ce verbe se termine par -re.', 'This verb ends in -re.'),
    'partir': ('parter', 'conj_infinitive', 'On dit « il faut partir » : ce verbe se termine par -ir.', 'This verb ends in -ir.'),
    'lire': ('lir', 'orth_silent_letter', 'L’infinitif « lire » se termine par un e qu’on n’entend pas.', '"lire" ends with a silent e.'),
    'écrire': ('écrir', 'orth_silent_letter', 'L’infinitif « écrire » se termine par un e qu’on n’entend pas.', '"écrire" ends with a silent e.'),
}

# Irregular verbs whose conjugated forms keep a stem close to the infinitive (dire → dit, lire → lisons).
_INF_EASY_IRREG = {'dire', 'lire', 'écrire', 'partir', 'mettre'}


def _infinitive_trap(v):
    inf = v['infinitive']
    if inf in _INF_TRAPS:
        return _INF_TRAPS[inf]
    stem = inf[:-2]
    if v['group'] == 1:
        wrong = stem + 'ir'
        return (wrong, 'conj_infinitive', f'On dit « il faut {inf} », pas « il faut {wrong} » : c’est un verbe en -er.',
                f'We say "il faut {inf}": it is an -er verb.')
    wrong = stem + 'er'
    return (wrong, 'conj_infinitive', f'On dit « il faut {inf} », pas « il faut {wrong} » : c’est un verbe en -ir, comme finir.',
            f'We say "il faut {inf}": it is an -ir verb like finir.')


def _verb_family_fr(v):
    inf = v['infinitive']
    if v.get('regular') and v['group'] == 1:
        m = 'aimer' if inf != 'aimer' else 'chanter'
        return f'C’est un verbe en -er, comme « {m} ».', f'It is an -er verb like "{m}".'
    if v.get('regular') and v['group'] == 2:
        m = 'finir' if inf != 'finir' else 'choisir'
        return f'C’est un verbe en -ir, comme « {m} ».', f'It is an -ir verb like "{m}".'
    return (f'Attention : « {inf} » est un verbe irrégulier, son radical change selon la personne et le temps.',
            f'Careful: "{inf}" is irregular; its stem changes with the person and tense.')


def fr_g3_infinitif_gen(level='medium'):
    """FR-CONJ-001 — Identifier l’infinitif d’un verbe conjugué."""
    # easy: regular verbs in the present; medium: regular verbs in other tenses or irregular verbs whose
    # stem stays close; hard (typed): irregular verbs whose stem changes (viendrons, pourront, va).
    if level == 'easy':
        pool, tenses = _verbs(regular=True, max_grade=3), ['present']
    elif level == 'medium':
        pool = _verbs(regular=True, max_grade=4) + [v for v in _verbs(regular=False, max_grade=4)
                                                     if v['infinitive'] in _INF_EASY_IRREG]
        tenses = ['present', 'imparfait', 'futur']
    else:
        pool = [v for v in _verbs(regular=False, max_grade=6) if v['infinitive'] not in _INF_EASY_IRREG]
        tenses = ['present', 'imparfait', 'futur']
    v = random.choice(pool)
    tense = random.choice(tenses)
    if level == 'medium' and v.get('regular') and tense == 'present':
        tense = random.choice(['imparfait', 'futur'])
    idx = random.randrange(6)
    pron, _g = _pick_subject(idx)
    sentence, form = _sentence_with(v, tense, idx, pron)
    inf = v['infinitive']
    obj_inf = v.get('obj_inf')
    prompt = f'Lis la phrase : « {sentence} » Quel est l’infinitif du verbe conjugué?'
    hint_fr = ('Trouve d’abord le verbe conjugué (c’est lui qu’on peut encadrer par « ne … pas »). '
               'Puis dis « il faut… » devant ce verbe : la forme que tu dois employer après « il faut » est l’infinitif.')
    hint_en = ('First find the conjugated verb (the one you can wrap with "ne … pas"). '
               'Then say "il faut…" (one must…) before it: the form you need after "il faut" is the infinitive.')
    if obj_inf:
        hint_fr += ' Attention : cette phrase contient deux verbes, et l’un d’eux est déjà à l’infinitif.'
        hint_en += ' Careful: this sentence has two verbs, and one is already an infinitive.'
    elif not v.get('regular'):
        ex = 'il va → aller' if inf != 'aller' else 'nous ferons → faire'
        hint_fr += f' Attention : certains verbes changent beaucoup de radical ({ex}).'
        hint_en += f' Careful: some verbs change their stem a lot ({ex}).'
    ne = 'n’' if form[:1].lower() in _VOWELS else 'ne '
    neg = f'{"Je" if idx == 0 else pron} {ne}{form}'
    fam_fr, fam_en = _verb_family_fr(v)
    expl_fr = (f'Le verbe conjugué est « {form} » : on peut l’encadrer (« {neg} pas… »). '
               f'On dit « il faut {inf} » : son infinitif est **{inf}**. {fam_fr}')
    expl_en = (f'The conjugated verb is "{form}" (it can be wrapped with "ne … pas"). '
               f'We say "il faut {inf}": its infinitive is **{inf}**. {fam_en}')
    if obj_inf:
        expl_fr += f' « {obj_inf} » est déjà à l’infinitif : ce n’est pas le verbe conjugué.'
        expl_en += f' "{obj_inf}" is already an infinitive: it is not the conjugated verb.'
    if level == 'hard':
        return fr_typed(prompt, [inf], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')
    # Distractors: what a child really answers for this verb.
    distractors = [(form, 'conj_infinitive',
                    f'« {form} » est la forme conjuguée qu’on lit dans la phrase : après « il faut », on ne dit pas « {form} ».',
                    f'"{form}" is the conjugated form from the sentence, not the infinitive.')]
    used = {inf, form}
    extra = []
    if obj_inf and obj_inf not in used:
        extra.append((obj_inf, 'conj_infinitive',
                      f'« {obj_inf} » est bien un infinitif, mais c’est l’autre verbe de la phrase : il n’est pas conjugué.',
                      f'"{obj_inf}" is an infinitive, but it is the other verb of the sentence.'))
    pp = v['pp']
    if pp not in used:
        extra.append((pp, 'conj_participle',
                      f'« {pp} » est le participe passé (on dit « j’ai {pp} »), pas l’infinitif.' if v['aux'] == 'avoir'
                      else f'« {pp} » est le participe passé, pas l’infinitif.',
                      f'"{pp}" is the past participle, not the infinitive.'))
    trap = _infinitive_trap(v)
    if trap[0] not in used:
        extra.append(trap)
    if obj_inf and len(extra) == 3 and random.random() < 0.5:
        extra[1], extra[2] = extra[2], extra[1]          # participle or misspelled infinitive, in turn
    for t in ('present', 'futur', 'imparfait'):
        f = v[t][idx]
        if f not in used and f not in [e[0] for e in extra]:
            extra.append((f, 'conj_infinitive', f'« {f} » est une autre forme conjuguée de ce verbe, pas l’infinitif.',
                          f'"{f}" is another conjugated form of this verb.'))
    for e in extra:
        if len(distractors) == 3:
            break
        if e[0] not in [d[0] for d in distractors] and e[0] not in used:
            distractors.append(e)
    return fr_mc(prompt, inf, distractors, hint_fr, hint_en, expl_fr, expl_en)


_NAMES_3SG = ['Léa', 'Samir', 'Maya', 'Félix']


def _generated_verb_sentence(tense, with_infinitive):
    """A simple 'Sujet + verbe conjugué + complément.' sentence built from verbs.json."""
    pool = [v for v in _verbs(max_grade=4) if bool(v.get('obj_inf')) == with_infinitive]
    v = random.choice(pool)
    idx = random.randrange(6)
    form = v[tense][idx]
    if idx == 0 and form[:1].lower() in _VOWELS:
        idx = 1                                      # avoid « J’aime » (pronoun and verb in one token)
        form = v[tense][idx]
    if idx == 2:
        subj = random.choice(_NAMES_3SG + ['Il', 'Elle'])
    elif idx == 5:
        subj = random.choice(['Ils', 'Elles', 'Les élèves'])
    else:
        subj = PERSONS[idx][0]
    words = subj.split() + [form] + v['object'].split()
    words[-1] += '.'
    verb_pos = len(subj.split())
    tokens = [{'text': w, 'cls': 'verbe' if i == verb_pos else 'autre'} for i, w in enumerate(words)]
    # Tense-change test: the same sentence at another time (only the conjugated verb changes).
    if tense == 'present':
        other, marker, marker_en = v['imparfait'][idx], 'Hier', 'Yesterday'
    else:
        other, marker, marker_en = v['present'][idx], 'Aujourd’hui', 'Today'
    rest = ' '.join(words[verb_pos + 1:])
    subj_low = subj if subj in _NAMES_3SG else subj.lower()
    changed = f'{marker}, {subj_low} {other} {rest}'
    tense_test = {'form': form, 'other': other, 'sentence': changed, 'marker_en': marker_en,
                  'inf': v.get('obj_inf')}
    return tokens, v.get('obj_inf'), tense_test


# Small pronouns that can sit between the subject and the verb (« Mon ami me prête », « je la verrai »).
_CLITICS = {'me', 'te', 'se', 'le', 'la', 'les', 'lui', 'leur', 'nous', 'vous', 'y', 'en'}
_CLAUSE_START = {'et', 'mais', 'car', 'ou', 'donc', 'puis'}


def _clitics_before(words, i):
    """Index of the first object pronoun glued before the verb at position i (i if there is none)."""
    j = i
    while j - 1 >= 1 and words[j - 1].lower() in _CLITICS:
        before = words[j - 2]
        if before.endswith(',') or before.lower() in _CLAUSE_START:
            break                                      # « Demain, nous visiterons » : « nous » is the subject
        j -= 1
    return j


def _negated(words, i):
    """« Le renard ne se cache pas… » — ne … pas wrapped around the verb (and its object pronouns)."""
    j = _clitics_before(words, i)
    verb = words[i].rstrip('.,?!')
    first = words[j].lower() if j < i else verb.lower()
    ne = 'n’' if first[:1] in _VOWELS else 'ne '
    if j < i:
        group = ' '.join([w if k else w.lower() for k, w in enumerate(words[j:i])] + [verb])
    else:
        group = verb
    head = ' '.join(words[:j])
    trail = '…' if words[i + 1:] else words[i][len(verb):]
    out = f'{head} {ne}{group} pas{trail}'.strip()
    return _cap(out), j < i, ' '.join(words[j:i])


def fr_g3_verbe_conjugue_gen(level='medium'):
    """FR-CONJ-002 — Repérer le verbe conjugué dans une phrase (select_tokens)."""
    sents = filter_variant(load_data('classes_sentences.json')['sentences'])

    def n_verbs(s):
        return sum(1 for t in s['tokens'] if t['cls'] == 'verbe')
    # easy: short present sentences with one verb; medium: longer sentences or other tenses;
    # hard: two verbs, an object pronoun before the verb, or an infinitive next to the conjugated verb.
    easy = [s for s in sents if n_verbs(s) == 1 and s.get('level', 1) == 1]
    medium = [s for s in sents if n_verbs(s) == 1 and s.get('level', 1) == 2]
    hard = [s for s in sents if n_verbs(s) >= 1 and (n_verbs(s) > 1 or s.get('level', 1) == 3)]
    inf_word = tense_test = None
    roll = random.random()
    if level == 'easy':
        if roll < 0.5:
            raw_tokens, inf_word, tense_test = _generated_verb_sentence('present', False)
        else:
            raw_tokens = random.choice(easy)['tokens']
    elif level == 'medium':
        if roll < 0.4:
            raw_tokens, inf_word, tense_test = _generated_verb_sentence(random.choice(['imparfait', 'futur']), False)
        else:
            raw_tokens = random.choice(medium)['tokens']
    else:
        if roll < 0.3:
            raw_tokens, inf_word, tense_test = _generated_verb_sentence(random.choice(['present', 'imparfait', 'futur']), True)
        else:
            raw_tokens = random.choice(hard)['tokens']
    tokens = [{'id': f't{i}', 'text': t['text']} for i, t in enumerate(raw_tokens)]
    words = [t['text'] for t in raw_tokens]
    v_pos = [i for i, t in enumerate(raw_tokens) if t['cls'] == 'verbe']
    v_ids = [f't{i}' for i in v_pos]
    v_words = [words[i].rstrip('.,?!') for i in v_pos]
    multi = len(v_ids) > 1
    tests = [_negated(words, i) for i in v_pos]
    has_clitic = any(t[1] for t in tests)
    prompt = 'Touche tous les verbes conjugués dans cette phrase.' if multi else 'Touche le verbe conjugué dans cette phrase.'
    if multi:
        hint_fr = ('Essaie d’encadrer chaque mot avec « ne … pas », ou mets la phrase à un autre temps (passé, présent, futur) : '
                   'les mots qui changent sont les verbes conjugués. Cette phrase en contient plus d’un.')
        hint_en = ('Try wrapping each word with "ne … pas", or put the sentence in another tense (past, present, future): '
                   'the words that change are the conjugated verbs. This sentence has more than one.')
    else:
        hint_fr = ('Essaie d’encadrer un mot avec « ne … pas », ou mets la phrase à un autre temps (passé, présent, futur) : '
                   'le mot qui change est le verbe conjugué.')
        hint_en = ('Try wrapping a word with "ne … pas", or put the sentence in another tense (past, present, future): '
                   'the word that changes is the conjugated verb.')
    if has_clitic:
        hint_fr += (' Attention : un petit pronom (comme « me », « la », « se ») peut se placer juste devant le verbe; '
                    '« ne … pas » l’encadre avec le verbe, mais il ne fait pas partie du verbe.')
        hint_en += (' Careful: a small pronoun (like "me", "la", "se") can sit right before the verb; '
                    '"ne … pas" wraps it together with the verb, but it is not part of the verb.')
    if inf_word:
        hint_fr += ' Un verbe à l’infinitif ne change pas quand on change le temps.'
        hint_en += ' An infinitive does not change when the tense changes.'

    parts_fr, parts_en, clit_notes = [], [], []
    for w, (neg, clit, clit_words) in zip(v_words, tests):
        parts_fr.append(f'**{w}** (« {neg} »)')
        parts_en.append(f'**{w}** ("{neg}")')
        if clit:
            clit_notes.append(f' Le pronom « {clit_words} » reste collé devant le verbe dans le test, '
                              f'mais il ne fait pas partie du verbe : le verbe conjugué est seulement « {w} ».')
    rule_fr = ' Règle : le verbe conjugué est le mot qu’on peut encadrer par « ne … pas » et qui change quand on change le temps.'
    rule_en = ' Rule: the conjugated verb is the word you can wrap with "ne … pas" and that changes when the tense changes.'
    if multi:
        listed_fr = ', '.join(parts_fr[:-1]) + ' et ' + parts_fr[-1]
        expl_fr = (f'Cette phrase contient {len(v_words)} verbes conjugués; chacun peut être encadré par '
                   f'« ne … pas » : {listed_fr}.')
        expl_en = (f'This sentence has {len(v_words)} conjugated verbs; each can be wrapped with "ne … pas": '
                   + ', '.join(parts_en) + '.')
    else:
        expl_fr = f'Le verbe conjugué est **{v_words[0]}** : on peut l’encadrer par « ne … pas » (« {tests[0][0]} »).'
        expl_en = f'The conjugated verb is **{v_words[0]}**: it can be wrapped with "ne … pas" ("{tests[0][0]}").'
    expl_fr += ''.join(clit_notes)
    if clit_notes:
        expl_en += ' The small pronoun before the verb is not part of the verb.'
    if tense_test:
        expl_fr += (f' On peut aussi changer le temps : « {tense_test["sentence"]} » — '
                    f'« {tense_test["form"]} » devient « {tense_test["other"]} ».')
        expl_en += (f' We can also change the tense ({tense_test["marker_en"]}): "{tense_test["form"]}" becomes '
                    f'"{tense_test["other"]}".')
    if inf_word:
        expl_fr += f' « {inf_word} », lui, ne change pas : c’est un verbe à l’infinitif, il n’est pas conjugué.'
        expl_en += f' "{inf_word}" does not change: it is an infinitive, so it is not conjugated.'
    expl_fr += rule_fr
    expl_en += rule_en
    return fr_tokens(prompt, tokens, v_ids, hint_fr, hint_en, expl_fr, expl_en,
                     multi=multi, error_type='class_confusion')


# (subject, pronoun, explanation fr, explanation en, level)
_PRON_CASES = [
    ('Léa', 'elle', '« Léa » est un nom propre féminin singulier', '"Léa" is a feminine singular name', 1),
    ('Samir', 'il', '« Samir » est un nom propre masculin singulier', '"Samir" is a masculine singular name', 1),
    ('Le petit chien', 'il', 'c’est un groupe du nom masculin singulier', 'it is a masculine singular noun phrase', 1),
    ('La grande forêt', 'elle', 'c’est un groupe du nom féminin singulier', 'it is a feminine singular noun phrase', 1),
    ('Les joueurs de hockey', 'ils', 'c’est un groupe du nom masculin pluriel', 'it is a masculine plural noun phrase', 1),
    ('Les fleurs jaunes', 'elles', 'c’est un groupe du nom féminin pluriel', 'it is a feminine plural noun phrase', 1),
    ('Le soleil', 'il', 'c’est un groupe du nom masculin singulier', 'it is a masculine singular noun phrase', 1),
    ('Mes amies', 'elles', 'c’est un groupe du nom féminin pluriel', 'it is a feminine plural noun phrase', 1),
    ('Ma tante', 'elle', 'c’est un groupe du nom féminin singulier', 'it is a feminine singular noun phrase', 1),
    ('Les garçons', 'ils', 'c’est un groupe du nom masculin pluriel', 'it is a masculine plural noun phrase', 1),
    ('Maya et moi', 'nous', 'une autre personne + moi = 1re personne du pluriel', 'someone + moi = nous (1st person plural)', 2),
    ('Papa et moi', 'nous', 'une autre personne + moi = 1re personne du pluriel', 'someone + moi = nous (1st person plural)', 2),
    ('Toi et ton frère', 'vous', 'toi + une autre personne = 2e personne du pluriel', 'toi + someone else = vous (2nd person plural)', 2),
    ('Ta sœur et toi', 'vous', 'toi + une autre personne = 2e personne du pluriel', 'toi + someone else = vous (2nd person plural)', 2),
    ('Léa et Maya', 'elles', 'deux noms féminins = 3e personne du pluriel au féminin', 'two feminine names = elles', 2),
    ('Ma mère et ma tante', 'elles', 'deux noms féminins = 3e personne du pluriel au féminin', 'two feminine nouns = elles', 2),
    ('Samir et Léa', 'ils', 'un nom masculin + un nom féminin = ils', 'a masculine + a feminine noun = ils', 2),
    ('Le chat et la souris', 'ils', 'un nom masculin + un nom féminin = ils', 'a masculine + a feminine noun = ils', 2),
]

_PRON_CONFUSIONS = {
    'il': [('elle', 'agr_gender'), ('ils', 'agr_number'), ('elles', 'agr_number')],
    'elle': [('il', 'agr_gender'), ('elles', 'agr_number'), ('ils', 'agr_number')],
    'ils': [('elles', 'agr_gender'), ('il', 'agr_number'), ('nous', 'conj_person')],
    'elles': [('ils', 'agr_gender'), ('elle', 'agr_number'), ('vous', 'conj_person')],
    'nous': [('vous', 'conj_person'), ('ils', 'conj_person'), ('je', 'agr_number')],
    'vous': [('nous', 'conj_person'), ('ils', 'conj_person'), ('tu', 'agr_number')],
}


def fr_g3_personne_pronom_gen(level='medium'):
    """FR-CONJ-003/004 — Associer un sujet au bon pronom de conjugaison."""
    pool = [c for c in _PRON_CASES if c[4] == 1] if level == 'easy' else _PRON_CASES
    subj, pron, why_fr, why_en, _lvl = random.choice(pool)
    prompt = f'Par quel pronom de conjugaison peut-on remplacer le sujet **{subj}**?'
    hint_fr = 'Demande-toi si le sujet est masculin ou féminin, singulier ou pluriel, et s’il contient « moi » ou « toi ».'
    hint_en = 'Is the subject masculine or feminine, singular or plural? Does it include "moi" (me) or "toi" (you)?'
    expl_fr = f'On remplace « {subj} » par **{pron}** : {why_fr}.'
    expl_en = f'Replace "{subj}" with **{pron}**: {why_en}.'
    if level == 'hard':
        return fr_typed(prompt, [pron], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')
    fb = {
        'agr_gender': ('Vérifie le genre du sujet (masculin ou féminin).', 'Check the gender of the subject.'),
        'agr_number': ('Vérifie le nombre : une seule personne ou chose, ou plusieurs?', 'Check the number: one or several?'),
        'conj_person': ('Vérifie la personne : est-ce que « moi » ou « toi » fait partie du sujet?', 'Check the person: does the subject include "moi" or "toi"?'),
    }
    distractors = [(p, e, fb[e][0], fb[e][1]) for p, e in _PRON_CONFUSIONS[pron]]
    return fr_mc(prompt, pron, distractors, hint_fr, hint_en, expl_fr, expl_en)


# (sentence, answer, time words or None, verb, tense fr, tense en, level)
# level 1: a time word at the start + a simple tense; level 2: a time word with an irregular verb, a compound
# tense or a time word placed later; level 3: no time word, only the verb tells.
_TIME_ITEMS = [
    ('Autrefois, mon grand-père marchait jusqu’à l’école.', 'Passé', 'Autrefois', 'marchait', 'imparfait', 'imperfect', 1),
    ('Hier soir, nous regardions les étoiles.', 'Passé', 'Hier soir', 'regardions', 'imparfait', 'imperfect', 1),
    ('L’hiver dernier, mes cousins patinaient sur le lac.', 'Passé', 'L’hiver dernier', 'patinaient', 'imparfait', 'imperfect', 1),
    ('En ce moment, Léa lit un roman captivant.', 'Présent', 'En ce moment', 'lit', 'présent', 'present', 1),
    ('Aujourd’hui, les élèves chantent dans le gymnase.', 'Présent', 'Aujourd’hui', 'chantent', 'présent', 'present', 1),
    ('Maintenant, je range ma chambre.', 'Présent', 'Maintenant', 'range', 'présent', 'present', 1),
    ('La semaine prochaine, tu finiras ton projet.', 'Futur', 'La semaine prochaine', 'finiras', 'futur simple', 'simple future', 1),
    ('Ce soir, mon père préparera une soupe.', 'Futur', 'Ce soir', 'préparera', 'futur simple', 'simple future', 1),
    ('Demain, Samir jouera au hockey.', 'Futur', 'Demain', 'jouera', 'futur simple', 'simple future', 1),
    ('Hier, nous avons patiné sur le lac.', 'Passé', 'Hier', 'avons patiné', 'passé composé', 'passé composé', 2),
    ('L’été dernier, nous sommes allés au camp de jour.', 'Passé', 'L’été dernier', 'sommes allés', 'passé composé', 'passé composé', 2),
    ('L’an passé, j’ai appris à nager.', 'Passé', 'L’an passé', 'ai appris', 'passé composé', 'passé composé', 2),
    ('Nous sommes à la bibliothèque en ce moment.', 'Présent', 'en ce moment', 'sommes', 'présent', 'present', 2),
    ('Tous les jours, mon chien fait une longue promenade.', 'Présent', 'Tous les jours', 'fait', 'présent', 'present', 2),
    ('Aujourd’hui, vous prenez l’autobus avec vos amis.', 'Présent', 'Aujourd’hui', 'prenez', 'présent', 'present', 2),
    ('Demain, nous irons à la cabane à sucre.', 'Futur', 'Demain', 'irons', 'futur simple', 'simple future', 2),
    ('Dans deux jours, vous ferez une sortie au musée.', 'Futur', 'Dans deux jours', 'ferez', 'futur simple', 'simple future', 2),
    ('Ma tante viendra nous visiter la semaine prochaine.', 'Futur', 'la semaine prochaine', 'viendra', 'futur simple', 'simple future', 2),
    ('Le chat dormait tranquillement sur le tapis.', 'Passé', None, 'dormait', 'imparfait', 'imperfect', 3),
    ('Mon oncle a pêché une grosse truite.', 'Passé', None, 'a pêché', 'passé composé', 'passé composé', 3),
    ('Les enfants glissaient sur la butte.', 'Passé', None, 'glissaient', 'imparfait', 'imperfect', 3),
    ('Les joueurs sont arrivés à l’aréna.', 'Passé', None, 'sont arrivés', 'passé composé', 'passé composé', 3),
    ('Les oiseaux reviendront dans notre jardin.', 'Futur', None, 'reviendront', 'futur simple', 'simple future', 3),
    ('Nous construirons un fort de neige.', 'Futur', None, 'construirons', 'futur simple', 'simple future', 3),
    ('Tu verras de belles aurores boréales.', 'Futur', None, 'verras', 'futur simple', 'simple future', 3),
    ('Vous choisissez un livre à la bibliothèque.', 'Présent', None, 'choisissez', 'présent', 'present', 3),
    ('Ma sœur prépare des crêpes pour le déjeuner.', 'Présent', None, 'prépare', 'présent', 'present', 3),
    ('Elles écrivent une lettre à leur correspondante.', 'Présent', None, 'écrivent', 'présent', 'present', 3),
]

_TENSE_CLUE = {
    'imparfait': ('l’imparfait est un temps du passé (terminaisons -ais, -ait, -ions, -iez, -aient)',
                  'the imperfect is a past tense'),
    'passé composé': ('le passé composé (auxiliaire « avoir » ou « être » + participe passé) est un temps du passé',
                      'the passé composé (auxiliary + past participle) is a past tense'),
    'présent': ('le présent de l’indicatif dit ce qui se passe maintenant ou souvent', 'the present tells what happens now or often'),
    'futur simple': ('le futur simple (terminaisons -rai, -ras, -ra, -rons, -rez, -ront) dit ce qui va se passer',
                     'the simple future (endings -rai, -ras, -ra, -rons, -rez, -ront) tells what will happen'),
}
_AU = {'imparfait': 'à l’imparfait', 'passé composé': 'au passé composé', 'présent': 'au présent',
       'futur simple': 'au futur simple'}
_WHEN_FR = {'Passé': 'dans le passé', 'Présent': 'dans le présent', 'Futur': 'dans le futur'}
_WHEN_EN = {'Passé': 'in the past', 'Présent': 'in the present', 'Futur': 'in the future'}


def fr_g3_temps_ppf_gen(level='medium'):
    """FR-CONJ-007 — Distinguer passé, présent et futur en contexte."""
    lvl = {'easy': 1, 'medium': 2, 'hard': 3}.get(level, 2)
    sent, ans, marker, verb, t_fr, t_en, _lvl = random.choice([i for i in _TIME_ITEMS if i[6] == lvl])
    prompt = f'Lis la phrase : « {sent} » À quel moment se passe l’action?'
    if marker:
        hint_fr = ('Cherche dans la phrase un mot ou un groupe de mots qui indique le moment, '
                   'puis vérifie avec le temps du verbe.')
        hint_en = 'Look for a word or group of words that tells when, then check it against the verb tense.'
        clue_fr, clue_en = _TENSE_CLUE[t_fr]
        expl_fr = (f'Le repère de temps « {marker} » indique le moment, et le verbe « {verb} » est {_AU[t_fr]} : '
                   f'l’action se passe {_WHEN_FR[ans]}. Réponse : **{ans}**.')
        expl_en = (f'The time word "{marker}" tells when, and the verb "{verb}" is in the {t_en}: the action happens '
                   f'{_WHEN_EN[ans]}. Answer: **{ans}**.')
    else:
        hint_fr = ('Aucun mot de la phrase n’indique le moment : observe le verbe. Sa terminaison, ou un petit verbe '
                   '(un auxiliaire) placé devant lui, te dit si l’action est passée, présente ou future.')
        hint_en = ('No word in the sentence tells when: look at the verb. Its ending, or a small helping verb before it, '
                   'tells you whether the action is past, present or future.')
        clue_fr, clue_en = _TENSE_CLUE[t_fr]
        expl_fr = (f'Aucun mot n’indique le moment : c’est le verbe qui le dit. « {verb} » est {_AU[t_fr]}; '
                   f'{clue_fr}. Réponse : **{ans}**.')
        expl_en = f'No time word here: the verb tells. "{verb}" is in the {t_en}; {clue_en}. Answer: **{ans}**.'
    distractors = [(t, 'conj_tense', f'Relis le verbe « {verb} » : il est {_AU[t_fr]}, donc l’action ne se passe pas {_WHEN_FR[t]}.',
                    f'Look again at "{verb}": it is in the {t_en}.')
                   for t in ('Passé', 'Présent', 'Futur') if t != ans]
    return fr_mc(prompt, ans, distractors, hint_fr, hint_en, expl_fr, expl_en)


def fr_g3_etre_avoir_present_gen(level='medium'):
    """FR-CONJ-008/009 — Conjuguer être et avoir au présent."""
    v = random.choice([x for x in _verbs(max_grade=3) if x['infinitive'] in ('être', 'avoir')])
    return _conjugate_exercise(v, 'present', level)


def fr_g3_present_reguliers_gen(level='medium'):
    """FR-CONJ-010 — Conjuguer les verbes réguliers (-er, -ir) au présent."""
    # easy: choose among forms (-er verbs, any person; -ir verbs, singular only)
    # medium: write it (-er verbs any person, -ir verbs singular)
    # hard: write it where children slip: -ir plural (-iss-), -ger/-cer with « nous », other plurals
    if level == 'hard':
        pool = _verbs(regular=True, max_grade=4)
        v = random.choice(pool)
        if v['group'] == 2 or v['infinitive'][-3:] in ('ger', 'cer'):
            idx = 3 if v['group'] == 1 else random.choice([3, 4, 5])
        else:
            idx = random.choice([1, 4, 5])
    else:
        v = random.choice(_verbs(regular=True, max_grade=3 if level == 'easy' else 4))
        idx = random.randrange(6) if v['group'] == 1 else random.randrange(3)
    return _conjugate_exercise(v, 'present', level, idx=idx)


def fr_g4_present_irreguliers_gen(level='medium'):
    """FR-CONJ-011 — Conjuguer les verbes fréquents irréguliers au présent."""
    pool = _verbs(regular=False, max_grade=4 if level != 'hard' else 6)
    return _conjugate_exercise(random.choice(pool), 'present', level)


def fr_g4_imparfait_gen(level='medium'):
    """FR-CONJ-012 — Conjuguer à l’imparfait."""
    if level == 'easy':
        pool = _verbs(regular=True, max_grade=4)
    else:
        pool = _verbs(max_grade=4 if level == 'medium' else 6)
    return _conjugate_exercise(random.choice(pool), 'imparfait', level)


def fr_g4_futur_simple_gen(level='medium'):
    """FR-CONJ-013 — Conjuguer au futur simple."""
    if level == 'easy':
        pool = _verbs(regular=True, max_grade=4)
    else:
        pool = _verbs(max_grade=4 if level == 'medium' else 6)
    return _conjugate_exercise(random.choice(pool), 'futur', level)


def _pp_agreed(pp, gender, plural):
    out = pp + ('e' if gender == 'f' else '')
    if plural and not out.endswith(('s', 'x')):
        out += 's'
    return out


def fr_g5_passe_compose_gen(level='medium'):
    """FR-CONJ-014/015/016 — Conjuguer au passé composé (auxiliaire + participe passé)."""
    pool = _verbs(max_grade=5)
    if level == 'hard':
        # Être verbs (agreement) and irregular participles are the hard part.
        hard_pool = [x for x in pool if x['aux'] == 'être' or not x['regular']]
        pool = hard_pool or pool
    v = random.choice(pool)
    idx = random.randrange(6)
    pron, gender = _pick_subject(idx)
    p_low = _pron_low(idx, pron)
    aux = v['aux']
    aux_form = _AUX_PRES[aux][idx]
    plural = idx >= 3
    if aux == 'être':
        pp = _pp_agreed(v['pp'], gender, plural)          # gender None (je/tu/nous/vous) → masculine shown
    else:
        pp = v['pp']
    correct = f'{aux_form} {pp}'
    accepted = [correct]
    alt_note_fr = alt_note_en = ''
    if aux == 'être' and gender is None:
        if idx in (0, 1):
            fem = f'{aux_form} {_pp_agreed(v["pp"], "f", False)}'
            accepted.append(fem)
            alt_note_fr = f' Si c’est une fille qui parle, on écrit « {fem} ».' if idx == 0 \
                else f' Si on parle à une fille, on écrit « {fem} ».'
            alt_note_en = f' For a girl: "{fem}".'
        else:
            fem = f'{aux_form} {_pp_agreed(v["pp"], "f", True)}'
            accepted.append(fem)
            alt_note_fr = f' Pour un groupe de filles, on écrit « {fem} ».'
            alt_note_en = f' For a group of girls: "{fem}".'
            if idx == 4:
                # vous de politesse (one person) is also correct
                accepted += [f'{aux_form} {v["pp"]}', f'{aux_form} {_pp_agreed(v["pp"], "f", False)}']
    if idx == 0:
        # « J’___ » vs « Je ___ » would reveal the auxiliary (ai / suis): the child writes the pronoun too.
        prompt = f'Conjugue le verbe **{v["infinitive"]}** au passé composé avec le pronom « je » : ___ {v["object"]}.'
    else:
        prompt = f'Conjugue le verbe **{v["infinitive"]}** au passé composé : {pron} ___ {v["object"]}.'
    ex = ('j’ai chanté', 'je suis tombé') if v['infinitive'] != 'chanter' else ('j’ai mangé', 'je suis tombé')
    hint_fr = (f'Le passé composé = l’auxiliaire « avoir » ou « être » au présent + le participe passé '
               f'(ex. : « {ex[0]} », « {ex[1]} »). Choisis le bon auxiliaire pour « {v["infinitive"]} ».')
    hint_en = (f'Passé composé = "avoir" or "être" in the present + past participle '
               f'(e.g. "{ex[0]}", "{ex[1]}"). Choose the right auxiliary for "{v["infinitive"]}".')
    full = _subj_full(idx, pron, correct)
    agree_fr = agree_en = ''
    if aux == 'être':
        agree_fr = ' Avec l’auxiliaire « être », le participe passé s’accorde avec le sujet.'
        agree_en = ' With "être", the past participle agrees with the subject.'
    shown = elide_je(correct) if idx == 0 else correct
    expl_fr = (f'« {v["infinitive"]} » se conjugue avec l’auxiliaire « {aux} » : **{shown}** '
               f'(« {full} {v["object"]} »).{agree_fr}{alt_note_fr}')
    expl_en = (f'"{v["infinitive"]}" takes the auxiliary "{aux}": **{shown}** ("{full} {v["object"]}").'
               f'{agree_en}{alt_note_en}')
    if level == 'easy':
        wrong_aux = 'être' if aux == 'avoir' else 'avoir'
        d1 = f'{_AUX_PRES[wrong_aux][idx]} {v["pp"]}'
        other_idx = {0: 2, 1: 0, 2: 5, 3: 4, 4: 3, 5: 2}[idx]
        d2 = f'{_AUX_PRES[aux][other_idx]} {pp}'
        d3 = f'{aux_form} {v["infinitive"]}'
        distractors = [
            (d1, 'conj_auxiliary', f'« {v["infinitive"]} » se conjugue avec l’auxiliaire « {aux} » au passé composé.',
             f'"{v["infinitive"]}" takes the auxiliary "{aux}".'),
            (d2, 'conj_person', f'L’auxiliaire doit être conjugué avec « {p_low} ».', 'The auxiliary must agree with the subject.'),
            (d3, 'conj_participle', 'Après l’auxiliaire, on écrit le participe passé, pas l’infinitif.',
             'After the auxiliary, use the past participle, not the infinitive.'),
        ]
        if aux == 'être' and gender == 'f':
            distractors.append((f'{aux_form} {_pp_agreed(v["pp"], "m", plural)}', 'agr_gender',
                                f'Le sujet « {p_low} » est féminin : le participe passé prend un -e.',
                                'The subject is feminine: the participle takes -e.'))
        distractors = [d for d in distractors if d[0] not in accepted]
        if idx == 0:
            distractors = [(elide_je(d[0]),) + tuple(d[1:]) for d in distractors]
            return fr_mc(prompt, elide_je(correct), distractors, hint_fr, hint_en, expl_fr, expl_en)
        return fr_mc(prompt, correct, distractors, hint_fr, hint_en, expl_fr, expl_en)
    if idx == 0:
        accepted = [elide_je(a) for a in accepted] + accepted      # « j’ai eu » (asked) or « ai eu »
    return fr_typed(prompt, list(dict.fromkeys(accepted)), hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


_IMP_PERSONS = [
    ('tu', 1, '2e personne du singulier (tu)', '2nd person singular (tu)'),
    ('nous', 3, '1re personne du pluriel (nous)', '1st person plural (nous)'),
    ('vous', 4, '2e personne du pluriel (vous)', '2nd person plural (vous)'),
]


def _imperatif_help(v, pers_key, p_idx, correct):
    """Hint and rule for the imperative, matched to the verb group and the person asked."""
    inf = v['infinitive']
    ind = v['present'][p_idx]
    base_fr = ('À l’impératif, il n’y a pas de pronom sujet : c’est la terminaison qui indique la personne. '
               f'Pars du présent de l’indicatif (« {pers_key} … ») et enlève le pronom.')
    base_en = ('The imperative has no subject pronoun: the ending shows the person. '
               f'Start from the present indicative ("{pers_key} …") and drop the pronoun.')
    er_like = v['group'] == 1 or inf == 'aller'
    if inf in ('être', 'avoir'):
        hint_fr = (f'À l’impératif, il n’y a pas de pronom sujet. Attention : « {inf} » est un verbe très irrégulier; '
                   'son impératif ne vient pas du présent de l’indicatif, c’est une forme spéciale à retenir.')
        hint_en = (f'The imperative has no subject pronoun. Careful: "{inf}" is very irregular; '
                   'its imperative does not come from the present indicative, it is a special form to memorize.')
        forms = ', '.join(v['imperatif'][k] for k in ('tu', 'nous', 'vous'))
        rule_fr = (f' « {inf} » a un impératif spécial ({forms}), '
                   f'différent du présent (« {pers_key} {ind} »).')
        rule_en = f' "{inf}" has a special imperative, different from the present ("{pers_key} {ind}").'
    elif er_like and pers_key == 'tu':
        hint_fr = base_fr + (' Puis demande-toi si la terminaison reste la même : à cette personne, les verbes en -er '
                             '(et « aller ») suivent une règle spéciale.')
        hint_en = base_en + ' Then ask whether the ending stays the same: -er verbs (and "aller") follow a special rule for this person.'
        rule_fr = (f' Règle : à la 2e personne du singulier, les verbes en -er{" et « aller »" if inf == "aller" else ""} '
                   f'perdent le -s du présent (comme quelques verbes en -rir : ouvre, offre) : « tu {ind} » → {correct}.')
        rule_en = f' Rule: in the tu form, -er verbs (and "aller") drop the -s of the present: "tu {ind}" → {correct}.'
    elif v['group'] == 2 and pers_key == 'tu':
        hint_fr = base_fr + ' Attention : le -s ne tombe pas pour tous les verbes. Demande-toi à quel groupe appartient ce verbe.'
        hint_en = base_en + ' Careful: the -s does not drop for every verb. Ask yourself which group this verb belongs to.'
        rule_fr = (f' Règle : les verbes en -ir comme « finir » gardent le -s à la 2e personne du singulier : '
                   f'« tu {ind} » → {correct}.')
        rule_en = f' Rule: -ir verbs like "finir" keep the -s in the tu form: "tu {ind}" → {correct}.'
    elif v['group'] == 2:
        model = 'finir' if inf != 'finir' else 'choisir'
        mstem = model[:-2]
        hint_fr = base_fr + (f' Les verbes en -ir comme « {model} » ajoutent « -iss- » devant -ons et -ez '
                             f'({mstem}issons, {mstem}issez).')
        hint_en = base_en + f' -ir verbs like "{model}" add "-iss-" before -ons and -ez ({mstem}issons, {mstem}issez).'
        stem = inf[:-2]
        end = correct[len(stem) + 3:]
        rule_fr = (f' Règle : au pluriel, les verbes en -ir comme « finir » ajoutent « -iss- » : '
                   f'{stem} + iss + {end} = {correct}.')
        rule_en = f' Rule: in the plural, -ir verbs like "finir" add "-iss-": {stem} + iss + {end} = {correct}.'
    elif er_like:
        hint_fr = base_fr
        hint_en = base_en
        rule_fr = f' On prend le présent sans le pronom : « {pers_key} {ind} » → {correct}.'
        rule_en = f' Take the present without the pronoun: "{pers_key} {ind}" → {correct}.'
    else:
        hint_fr = base_fr + ' Ce verbe est irrégulier : regarde bien son radical au présent.'
        hint_en = base_en + ' This verb is irregular: look carefully at its present-tense stem.'
        rule_fr = f' On prend le présent sans le pronom, avec le même radical : « {pers_key} {ind} » → {correct}.'
        rule_en = f' Take the present without the pronoun, same stem: "{pers_key} {ind}" → {correct}.'
    return hint_fr, hint_en, rule_fr, rule_en


def fr_g5_imperatif_gen(level='medium'):
    """FR-CONJ-017 — Conjuguer à l’impératif présent."""
    # easy: choose among forms, regular verbs; medium: write it, regular verbs without the two traps;
    # hard: write it where children slip: tu + -er (no -s), -ir plural (-iss-), irregular verbs.
    pool = [v for v in _verbs(max_grade=5 if level != 'hard' else 6, with_imperatif=True) if not v.get('no_imp')]
    regular = [v for v in pool if v['regular']]
    if level == 'easy':
        v = random.choice(regular)
        pers = random.choice(_IMP_PERSONS)
    elif level == 'medium':
        v = random.choice(regular)
        pers = random.choice(_IMP_PERSONS[1:]) if v['group'] == 1 else _IMP_PERSONS[0]
    else:
        if random.random() < 0.5:
            v = random.choice([x for x in pool if not x['regular']])
            pers = random.choice(_IMP_PERSONS)
        else:
            v = random.choice(regular)
            pers = _IMP_PERSONS[0] if v['group'] == 1 else random.choice(_IMP_PERSONS[1:])
    pers_key, p_idx, p_fr, p_en = pers
    obj = v.get('imp_object', v['object'])
    correct = v['imperatif'][pers_key]
    prompt = f'Conjugue le verbe **{v["infinitive"]}** à l’impératif présent, à la {p_fr} : « ___ {obj}! »'
    hint_fr, hint_en, rule_fr, rule_en = _imperatif_help(v, pers_key, p_idx, correct)
    sentence = f'{_cap(correct)} {obj}!'
    expl_fr = f'À l’impératif présent, à la {p_fr}, « {v["infinitive"]} » s’écrit **{correct}** : « {sentence} »{rule_fr}'
    expl_en = f'In the present imperative, {pers_key} form, "{v["infinitive"]}" is **{correct}**: "{sentence}"{rule_en}'
    if level == 'easy':
        distractors = []
        for k, val in v['imperatif'].items():
            if k != pers_key and val != correct:
                distractors.append((val, 'conj_person', f'« {val} » est la forme de la personne « {k} ».',
                                    f'"{val}" is the {k} form.'))
        ind = v['present'][p_idx]
        if ind != correct:
            distractors.append((ind, 'conj_tense', f'« {pers_key} {ind} » est au présent de l’indicatif, pas à l’impératif.',
                                f'"{pers_key} {ind}" is the present indicative, not the imperative.'))
        else:
            distractors.append((v['infinitive'], 'conj_tense', 'C’est l’infinitif : il faut conjuguer le verbe.',
                                'That is the infinitive: the verb must be conjugated.'))
        return fr_mc(prompt, correct, distractors, hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [correct], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


def fr_g6_conditionnel_gen(level='medium'):
    """FR-CONJ-018 — Conjuguer au conditionnel présent."""
    if level == 'easy':
        pool = _verbs(regular=True, max_grade=6)
    elif level == 'hard':
        pool = _verbs(regular=False, max_grade=6)
    else:
        pool = _verbs(max_grade=6)
    return _conjugate_exercise(random.choice(pool), 'conditionnel', level)


# (sentence with {} for the verb, infinitive of the -er verb, word that calls for an infinitive or None
#  when the auxiliary calls for a past participle, 'verbe' / 'prep' for that word)
_ER_E_CASES = [
    ('Léa aime {} au hockey l’hiver.', 'jouer', 'aime', 'verbe'),
    ('Les élèves ont {} un beau dessin.', 'terminer', None, None),
    ('Nous devons {} nos devoirs avant le souper.', 'terminer', 'devons', 'verbe'),
    ('Mon frère a {} sa tuque dans l’autobus.', 'oublier', None, None),
    ('Je vais {} mes amis au parc.', 'retrouver', 'vais', 'verbe'),
    ('Tu as {} une excellente chanson.', 'chanter', None, None),
    ('Pour {} la partie, il faut s’entraîner.', 'gagner', 'pour', 'prep'),
    ('Le vent a {} les feuilles d’érable.', 'emporter', None, None),
    ('Il veut {} une lettre à sa grand-mère.', 'envoyer', 'veut', 'verbe'),
    ('Nous avons {} des pommes au verger.', 'ramasser', None, None),
    ('Elle commence à {} la neige.', 'pelleter', 'à', 'prep'),
    ('Mes parents ont {} une cabane à sucre.', 'visiter', None, None),
    ('Il faut {} les plantes avant de partir.', 'arroser', 'faut', 'verbe'),
    ('J’ai {} mon vélo dans le garage.', 'ranger', None, None),
    ('Vous pouvez {} vos bottes ici.', 'laisser', 'pouvez', 'verbe'),
    ('Samir a {} la porte doucement.', 'fermer', None, None),
    ('Nous allons {} un bonhomme de neige.', 'fabriquer', 'allons', 'verbe'),
    ('Mon père a {} une soupe aux légumes.', 'préparer', None, None),
    ('Tu peux {} ton dessin au mur.', 'accrocher', 'peux', 'verbe'),
    ('Les enfants ont {} dans la piscine.', 'nager', None, None),
    ('Avant de {} dehors, mets ta tuque.', 'jouer', 'de', 'prep'),
    ('Grand-maman a {} des biscuits à l’érable.', 'cuisiner', None, None),
    ('Il est temps de {} la table.', 'débarrasser', 'de', 'prep'),
    ('Vous avez {} le match à la télévision.', 'regarder', None, None),
]


def fr_g6_infinitif_participe_gen(level='medium'):
    """FR-CONJ-019 — Distinguer l’infinitif (-er) et le participe passé (-é)."""
    tmpl, inf, trigger, trig_kind = random.choice(_ER_E_CASES)
    is_inf = trigger is not None
    radical = inf[:-2]
    pp = radical + 'é'
    ez = radical + 'ez'
    ans, wrong = (inf, pp) if is_inf else (pp, inf)
    sentence = tmpl.format(f'{radical}___')                 # no bold right next to the blank
    full = tmpl.format(ans)
    before = tmpl.split('{}')[0].split()
    aux_word = before[-1].split('’')[-1] if before else ''      # « J’ai » → « ai »
    if level == 'hard':
        prompt = f'Écris le verbe au complet avec la bonne terminaison (-er ou -é) : {sentence}'
    else:
        prompt = f'Choisis la bonne forme du verbe pour compléter la phrase : {sentence}'
    hint_fr = ('Remplace le verbe par « vendre » ou par « vendu » : si « vendre » va bien, c’est un infinitif (-er); '
               'si « vendu » va bien, c’est un participe passé (-é).')
    hint_en = 'Replace the verb with "vendre" or "vendu": if "vendre" fits, it is an infinitive (-er); if "vendu" fits, it is a past participle (-é).'
    if is_inf:
        if trig_kind == 'prep':
            why_fr = f'Après la préposition « {trigger} », le verbe se met à l’infinitif.'
            why_en = f'After the preposition "{trigger}", the verb is in the infinitive.'
        else:
            why_fr = f'Après le verbe conjugué « {trigger} », le deuxième verbe se met à l’infinitif.'
            why_en = f'After the conjugated verb "{trigger}", the second verb is in the infinitive.'
        expl_fr = (f'{why_fr} Vérification : on peut remplacer par « vendre » (et non « vendu ») '
                   f'→ **{inf}** (« {full.rstrip(".")} »).')
        expl_en = f'{why_en} Check: "vendre" fits (not "vendu") → **{inf}**.'
    else:
        expl_fr = (f'Après l’auxiliaire « {aux_word} » (passé composé), on emploie le participe passé. '
                   f'Vérification : on peut remplacer par « vendu » (et non « vendre ») → **{pp}** (« {full.rstrip(".")} »).')
        expl_en = (f'After the auxiliary "{aux_word}" (passé composé), use the past participle. '
                   f'Check: "vendu" fits (not "vendre") → **{pp}**.')
    if level == 'hard':
        return fr_typed(prompt, [ans], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')
    rep_bad = 'vendu' if is_inf else 'vendre'
    kind_bad_fr = 'un participe passé' if is_inf else 'un infinitif'
    distractors = [(wrong, 'conj_participle',
                    f'« {wrong} » est {kind_bad_fr}, mais on ne peut pas remplacer par « {rep_bad} » ici.',
                    f'"{rep_bad}" does not fit here.')]
    if level == 'medium':
        after = trigger if is_inf else aux_word
        distractors.append((ez, 'conj_person',
                            f'« {ez} » est le verbe conjugué au présent avec « vous » (vous {ez}). '
                            f'Ici, le verbe suit « {after} » : il ne se conjugue pas.',
                            f'"{ez}" is the present tense with "vous"; here the verb follows "{after}" and is not conjugated.'))
    return fr_mc(prompt, ans, distractors, hint_fr, hint_en, expl_fr, expl_en)
