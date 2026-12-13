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
    full = _subj_full(idx, pron, correct)
    note_fr, note_en = _spelling_note(v, correct)
    iss_fr, iss_en = _iss_note(v, tense, idx)
    expl_fr = (f'Avec « {p_low} » ({PERSONS[idx][1]}), le verbe « {v["infinitive"]} » {t_fr} s’écrit **{correct}** : '
               f'« {full} {obj}. »{note_fr}{iss_fr}')
    expl_en = f'With "{p_low}" ({PERSONS[idx][2]}), "{v["infinitive"]}" {t_en} is **{correct}**: "{full} {obj}."{note_en}{iss_en}'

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


def fr_g3_infinitif_gen(level='medium'):
    """FR-CONJ-001 — Identifier l’infinitif d’un verbe conjugué."""
    pool = _verbs(max_grade={'easy': 3, 'medium': 4}.get(level, 6))
    v = random.choice(pool)
    tense = 'present' if level == 'easy' else random.choice(['present', 'imparfait', 'futur'])
    idx = random.randrange(6)
    pron, _g = _pick_subject(idx)
    sentence, form = _sentence_with(v, tense, idx, pron)
    prompt = f'Lis la phrase : « {sentence} » Quel est l’infinitif du verbe conjugué?'
    hint_fr = 'Repère le verbe conjugué, puis essaie de dire « il faut… » suivi de ce verbe : on entend alors son infinitif.'
    hint_en = 'Find the conjugated verb, then try saying "il faut…" (one must…) with it: you will hear its infinitive.'
    expl_fr = f'Le verbe conjugué est « {form} ». Son infinitif est **{v["infinitive"]}** (on dit « il faut {v["infinitive"]} »).'
    expl_en = f'The conjugated verb is "{form}". Its infinitive is **{v["infinitive"]}**.'
    if v.get('obj_inf'):
        expl_fr += f' « {v["obj_inf"]} » est déjà à l’infinitif : ce n’est pas le verbe conjugué.'
        expl_en += f' "{v["obj_inf"]}" is already an infinitive: it is not the conjugated verb.'
    if level == 'hard':
        return fr_typed(prompt, [v['infinitive']], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')
    others = [o['infinitive'] for o in pick_distinct(
        [x for x in pool if x['infinitive'] not in (v['infinitive'], v.get('obj_inf'))], 3)]
    return fr_mc(prompt, v['infinitive'],
                 [(o, 'conj_radical', f'« {o} » n’est pas le verbe de cette phrase. Observe le radical de « {form} ».',
                   'Look at the stem of the conjugated verb.') for o in others],
                 hint_fr, hint_en, expl_fr, expl_en)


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
    return tokens, v.get('obj_inf')


def fr_g3_verbe_conjugue_gen(level='medium'):
    """FR-CONJ-002 — Repérer le verbe conjugué dans une phrase (select_tokens)."""
    sents = filter_variant(load_data('classes_sentences.json')['sentences'])
    single = [s for s in sents if sum(1 for t in s['tokens'] if t['cls'] == 'verbe') == 1]
    any_verb = [s for s in sents if any(t['cls'] == 'verbe' for t in s['tokens'])]
    inf_word = None
    roll = random.random()
    if level == 'easy':
        if roll < 0.6:
            raw_tokens, inf_word = _generated_verb_sentence('present', False)
        else:
            raw_tokens = random.choice(single)['tokens']
    elif level == 'medium':
        if roll < 0.4:
            raw_tokens, inf_word = _generated_verb_sentence(random.choice(['imparfait', 'futur']), False)
        else:
            raw_tokens = random.choice(single)['tokens']
    else:
        if roll < 0.4:
            raw_tokens, inf_word = _generated_verb_sentence(random.choice(['present', 'imparfait', 'futur']), True)
        else:
            raw_tokens = random.choice(any_verb)['tokens']
    tokens = [{'id': f't{i}', 'text': t['text']} for i, t in enumerate(raw_tokens)]
    v_ids = [f't{i}' for i, t in enumerate(raw_tokens) if t['cls'] == 'verbe']
    v_words = [t['text'].rstrip('.,?!') for t in raw_tokens if t['cls'] == 'verbe']
    multi = len(v_ids) > 1
    prompt = 'Touche tous les verbes conjugués dans cette phrase.' if multi else 'Touche le verbe conjugué dans cette phrase.'
    hint_fr = 'Encadre le mot avec « ne … pas » ou change le temps de la phrase (hier, demain) : le mot qui change est le verbe conjugué.'
    hint_en = 'Wrap the word with "ne … pas" or change the time of the sentence (yesterday, tomorrow): the word that changes is the conjugated verb.'
    if multi:
        listed = ', '.join(f'« {w} »' for w in v_words[:-1]) + f' et « {v_words[-1]} »'
        expl_fr = f'Cette phrase contient {len(v_words)} verbes conjugués : **{listed}**.'
        expl_en = 'Conjugated verbs: **' + ', '.join(v_words) + '**.'
    else:
        expl_fr = f'Le verbe conjugué est **{v_words[0]}**.'
        expl_en = f'The conjugated verb is **{v_words[0]}**.'
    if inf_word:
        expl_fr += f' « {inf_word} » est un verbe à l’infinitif : il n’est pas conjugué.'
        expl_en += f' "{inf_word}" is an infinitive, so it is not conjugated.'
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


# (sentence, answer, why fr, why en, level) — level 1: a time word helps; level 2: only the verb tells.
_TIME_ITEMS = [
    ('Hier, nous avons patiné sur le lac.', 'Passé', '« Hier » et « avons patiné » (passé composé) situent l’action dans le passé.', '"Hier" (yesterday) and the passé composé place the action in the past.', 1),
    ('Autrefois, mon grand-père marchait jusqu’à l’école.', 'Passé', '« Autrefois » et « marchait » (imparfait) indiquent le passé.', '"Autrefois" (long ago) and the imperfect indicate the past.', 1),
    ('L’été dernier, nous sommes allés au camp de jour.', 'Passé', '« L’été dernier » et « sommes allés » indiquent le passé.', '"L’été dernier" (last summer) indicates the past.', 1),
    ('En ce moment, Léa lit un roman captivant.', 'Présent', '« En ce moment » et « lit » (présent) indiquent le présent.', '"En ce moment" (right now) indicates the present.', 1),
    ('Aujourd’hui, les élèves chantent dans le gymnase.', 'Présent', '« Aujourd’hui » et « chantent » indiquent le présent.', '"Aujourd’hui" (today) indicates the present.', 1),
    ('Maintenant, je range ma chambre.', 'Présent', '« Maintenant » et « range » indiquent le présent.', '"Maintenant" (now) indicates the present.', 1),
    ('Demain, nous irons à la cabane à sucre.', 'Futur', '« Demain » et « irons » (futur simple) situent l’action dans le futur.', '"Demain" (tomorrow) places the action in the future.', 1),
    ('La semaine prochaine, tu finiras ton projet.', 'Futur', '« La semaine prochaine » et « finiras » indiquent le futur.', '"La semaine prochaine" (next week) indicates the future.', 1),
    ('Ce soir, mon père préparera une soupe.', 'Futur', '« Ce soir » et « préparera » (futur simple) indiquent le futur.', '"Ce soir" (tonight) and the simple future indicate the future.', 1),
    ('Le chat dormait tranquillement sur le tapis.', 'Passé', '« dormait » est à l’imparfait, un temps du passé.', '"dormait" is in the imperfect, a past tense.', 2),
    ('Mon oncle a pêché une grosse truite.', 'Passé', '« a pêché » est au passé composé, un temps du passé.', '"a pêché" is in the passé composé, a past tense.', 2),
    ('Les enfants glissaient sur la butte.', 'Passé', '« glissaient » est à l’imparfait, un temps du passé.', '"glissaient" is in the imperfect, a past tense.', 2),
    ('Les oiseaux reviendront au printemps.', 'Futur', '« reviendront » est au futur simple.', '"reviendront" is in the simple future.', 2),
    ('Nous construirons un fort de neige.', 'Futur', '« construirons » est au futur simple.', '"construirons" is in the simple future.', 2),
    ('Vous choisissez un livre à la bibliothèque.', 'Présent', '« choisissez » est au présent de l’indicatif.', '"choisissez" is in the present tense.', 2),
    ('Ma sœur prépare des crêpes pour le déjeuner.', 'Présent', '« prépare » est au présent de l’indicatif.', '"prépare" is in the present tense.', 2),
]


def fr_g3_temps_ppf_gen(level='medium'):
    """FR-CONJ-007 — Distinguer passé, présent et futur en contexte."""
    if level == 'easy':
        pool = [i for i in _TIME_ITEMS if i[4] == 1]
    elif level == 'hard':
        pool = [i for i in _TIME_ITEMS if i[4] == 2]
    else:
        pool = _TIME_ITEMS
    sent, ans, expl_fr, expl_en, _lvl = random.choice(pool)
    prompt = f'Lis la phrase : « {sent} » À quel moment se passe l’action?'
    hint_fr = 'Cherche un mot qui indique le moment (hier, maintenant, demain…) et observe la terminaison du verbe.'
    hint_en = 'Look for a time word (yesterday, now, tomorrow…) and check the verb ending.'
    distractors = [(t, 'conj_tense', 'Observe bien le temps du verbe et les mots qui indiquent le moment.', 'Check the verb tense and any time clue.')
                   for t in ('Passé', 'Présent', 'Futur') if t != ans]
    return fr_mc(prompt, ans, distractors, hint_fr, hint_en, f'{expl_fr} Réponse : **{ans}**.', f'{expl_en} Answer: **{ans}**.')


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


def fr_g5_imperatif_gen(level='medium'):
    """FR-CONJ-017 — Conjuguer à l’impératif présent."""
    pool = [v for v in _verbs(max_grade=5 if level != 'hard' else 6, with_imperatif=True) if not v.get('no_imp')]
    if level == 'easy':
        pool = [v for v in pool if v['regular']] or pool
    v = random.choice(pool)
    pers_key, p_idx, p_fr, p_en = random.choice(_IMP_PERSONS)
    obj = v.get('imp_object', v['object'])
    correct = v['imperatif'][pers_key]
    prompt = f'Conjugue le verbe **{v["infinitive"]}** à l’impératif présent, à la {p_fr} : « ___ {obj}! »'
    example = next(e for e in ('chante', 'marche', 'regarde') if e != correct)
    hint_fr = ('À l’impératif, il n’y a pas de pronom sujet : c’est la terminaison qui indique la personne. '
               f'Attention : à la 2e personne du singulier, les verbes en -er ne prennent pas de -s (« {_cap(example)}! »).')
    hint_en = ('The imperative has no subject pronoun: the ending shows the person. '
               f'Careful: in the tu form, -er verbs take no -s ("{_cap(example)}!").')
    sentence = f'{_cap(correct)} {obj}!'
    expl_fr = f'À l’impératif présent, à la {p_fr}, « {v["infinitive"]} » s’écrit **{correct}** : « {sentence} »'
    expl_en = f'In the present imperative, {pers_key} form, "{v["infinitive"]}" is **{correct}**: "{sentence}"'
    if pers_key == 'tu' and (v['group'] == 1 or v['infinitive'] == 'aller'):
        expl_fr += ' Pas de -s à la 2e personne du singulier pour un verbe en -er ni pour « aller ».'
        expl_en += ' No -s in the tu form for -er verbs or "aller".'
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


# (sentence with {} for the verb, infinitive of the -er verb, True if the infinitive is expected)
_ER_E_CASES = [
    ('Léa aime {} au hockey l’hiver.', 'jouer', True),
    ('Les élèves ont {} un beau dessin.', 'terminer', False),
    ('Nous devons {} nos devoirs avant le souper.', 'terminer', True),
    ('Mon frère a {} sa tuque dans l’autobus.', 'oublier', False),
    ('Je vais {} mes amis au parc.', 'retrouver', True),
    ('Tu as {} une excellente chanson.', 'chanter', False),
    ('Pour {} la partie, il faut s’entraîner.', 'gagner', True),
    ('Le vent a {} les feuilles d’érable.', 'emporter', False),
    ('Il veut {} une lettre à sa grand-mère.', 'envoyer', True),
    ('Nous avons {} des pommes au verger.', 'ramasser', False),
    ('Elle commence à {} la neige.', 'pelleter', True),
    ('Mes parents ont {} une cabane à sucre.', 'visiter', False),
    ('Il faut {} les plantes avant de partir.', 'arroser', True),
    ('J’ai {} mon vélo dans le garage.', 'ranger', False),
    ('Vous pouvez {} vos bottes ici.', 'laisser', True),
    ('Samir a {} la porte doucement.', 'fermer', False),
]


def fr_g6_infinitif_participe_gen(level='medium'):
    """FR-CONJ-019 — Distinguer l’infinitif (-er) et le participe passé (-é)."""
    tmpl, inf, is_inf = random.choice(_ER_E_CASES)
    radical = inf[:-2]
    pp = radical + 'é'
    ez = radical + 'ez'
    ans, wrong = (inf, pp) if is_inf else (pp, inf)
    sentence = tmpl.format(f'**{radical}___**')
    full = tmpl.format(ans)
    before = tmpl.split('{}')[0].split()
    aux_word = before[-1].split('’')[-1] if before else ''      # « J’ai » → « ai »
    prompt = f'Complète le verbe avec la bonne terminaison (-er ou -é) : {sentence}'
    if level == 'hard':
        prompt = f'Écris le verbe au complet avec la bonne terminaison (-er ou -é) : {sentence}'
    hint_fr = ('Remplace le verbe par « vendre » ou par « vendu » : si « vendre » va bien, c’est un infinitif (-er); '
               'si « vendu » va bien, c’est un participe passé (-é).')
    hint_en = 'Replace the verb with "vendre" or "vendu": if "vendre" fits, it is an infinitive (-er); if "vendu" fits, it is a past participle (-é).'
    if is_inf:
        expl_fr = f'On peut remplacer par « vendre » (et non « vendu ») : c’est un verbe à l’infinitif → **{inf}** (« {full.rstrip(".")} »).'
        expl_en = f'"vendre" fits (not "vendu"): it is an infinitive → **{inf}**.'
    else:
        expl_fr = (f'Après l’auxiliaire « {aux_word} », on peut remplacer par « vendu » (et non « vendre ») : '
                   f'c’est un participe passé → **{pp}** (« {full.rstrip(".")} »).')
        expl_en = f'After the auxiliary "{aux_word}", "vendu" fits (not "vendre"): it is a past participle → **{pp}**.'
    if level == 'hard':
        ending = 'er' if is_inf else 'é'
        return fr_typed(prompt, [ans, ending, f'-{ending}'], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')
    rep_bad = 'vendu' if is_inf else 'vendre'
    distractors = [(wrong, 'conj_participle', f'On ne peut pas remplacer par « {rep_bad} » ici.', f'"{rep_bad}" does not fit here.')]
    if level == 'medium':
        distractors.append((ez, 'conj_person', f'La terminaison -ez va avec « vous » (vous {ez}) : ce n’est pas le cas ici.',
                            'The -ez ending goes with "vous": not the case here.'))
    return fr_mc(prompt, ans, distractors, hint_fr, hint_en, expl_fr, expl_en)
