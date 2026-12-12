"""
Deterministic French conjugation generators (Grades 3-6, PFEQ).

All inflected forms come from the curated verb table in quiz/french/data/verbs.json
(never naive suffix guessing for irregular verbs).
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


def _subj_display(idx, form):
    if idx == 0:
        return elide_je(form).capitalize()
    pron = 'Elle' if (idx == 2 and random.random() < 0.5) else ('Elles' if (idx == 5 and random.random() < 0.5) else PERSONS[idx][0])
    return f'{pron} {form}'


def _subj_blank(idx, verb_form):
    if idx == 0:
        return "J’___" if verb_form[0].lower() in 'aeiouéèêàâîôûh' else 'Je ___'
    return f'{PERSONS[idx][0]} ___'


def _conjugate_exercise(v, tense, level):
    idx = random.randrange(6)
    correct = v[tense][idx]
    t_fr, t_en = _TENSE_LABELS[tense]
    blank = _subj_blank(idx, correct)
    prompt = f'Conjugue le verbe **{v["infinitive"]}** {t_fr} : {blank} {v["object"]}.'
    hint_fr = f'Sujet : {PERSONS[idx][0]} ({PERSONS[idx][1]}). Vérifie la terminaison {t_fr}.'
    hint_en = f'Subject: {PERSONS[idx][0]} ({PERSONS[idx][2]}). Check the ending {t_en}.'
    full_form = _subj_display(idx, correct)
    expl_fr = f'Avec « {PERSONS[idx][0]} », le verbe « {v["infinitive"]} » {t_fr} s’écrit : **{full_form}**.'
    expl_en = f'With "{PERSONS[idx][0]}", "{v["infinitive"]}" {t_en} is **{full_form}**.'

    if level == 'easy':
        other_persons = [v[tense][i] for i in range(6) if i != idx and v[tense][i] != correct]
        other_tenses = [v[t][idx] for t in ('present', 'imparfait', 'futur') if t != tense and v[t][idx] != correct]
        distractors = []
        for d in pick_distinct(other_persons, 2):
            distractors.append((d, 'conj_person', 'Cette terminaison correspond à une autre personne.', 'This ending belongs to another person.'))
        for d in pick_distinct(other_tenses, 2):
            distractors.append((d, 'conj_tense', 'Cette forme correspond à un autre temps de verbe.', 'This form belongs to another tense.'))
        return fr_mc(prompt, correct, distractors, hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [correct], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


def fr_g3_infinitif_gen(level='medium'):
    """FR-CONJ-001 — Identifier l’infinitif d’un verbe conjugué."""
    pool = _verbs(max_grade=4 if level != 'hard' else 6)
    v = random.choice(pool)
    tense = 'present' if level == 'easy' else random.choice(['present', 'imparfait', 'futur'])
    idx = random.randrange(6)
    form = v[tense][idx]
    shown = _subj_display(idx, form)
    prompt = f'Quel est l’infinitif du verbe conjugué dans : « {shown} {v["object"]}. »?'
    hint_fr = 'Essaie de placer « il faut… » devant le verbe pour trouver son infinitif.'
    hint_en = 'Try putting "il faut…" (one must…) before the verb to find its infinitive.'
    expl_fr = f'Dans « {shown} », le verbe conjugué « {form} » vient de l’infinitif **{v["infinitive"]}**.'
    expl_en = f'In "{shown}", the conjugated verb "{form}" comes from the infinitive **{v["infinitive"]}**.'
    if level == 'hard':
        return fr_typed(prompt, [v['infinitive']], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')
    others = [o['infinitive'] for o in pick_distinct([x for x in pool if x['infinitive'] != v['infinitive']], 3)]
    return fr_mc(prompt, v['infinitive'],
                 [(o, 'conj_radical', 'Vérifie le sens et le radical du verbe.', 'Check the meaning and stem of the verb.') for o in others],
                 hint_fr, hint_en, expl_fr, expl_en)


def fr_g3_verbe_conjugue_gen(level='medium'):
    """FR-CONJ-002 — Repérer le verbe conjugué dans une phrase (select_tokens)."""
    sents = filter_variant(load_data('classes_sentences.json')['sentences'])
    eligible = [s for s in sents if sum(1 for t in s['tokens'] if t['cls'] == 'verbe') == 1]
    if level == 'hard':
        eligible = [s for s in sents if any(t['cls'] == 'verbe' for t in s['tokens'])]
    s = random.choice(eligible)
    tokens = [{'id': f't{i}', 'text': t['text']} for i, t in enumerate(s['tokens'])]
    v_ids = [f't{i}' for i, t in enumerate(s['tokens']) if t['cls'] == 'verbe']
    v_words = [t['text'].rstrip('.,?!') for t in s['tokens'] if t['cls'] == 'verbe']
    prompt = ('Touche le verbe conjugué dans cette phrase.' if len(v_ids) == 1
              else 'Touche tous les verbes conjugués dans cette phrase.')
    hint_fr = 'Encadre le mot avec « ne … pas » ou change le temps de la phrase pour repérer le verbe.'
    hint_en = 'Wrap the word with "ne … pas" or change the tense to spot the conjugated verb.'
    expl_fr = f'Le verbe conjugué est : **{", ".join(v_words)}**.'
    expl_en = f'The conjugated verb(s): **{", ".join(v_words)}**.'
    return fr_tokens(prompt, tokens, v_ids, hint_fr, hint_en, expl_fr, expl_en,
                     multi=len(v_ids) > 1, error_type='class_confusion')


def fr_g3_personne_pronom_gen(level='medium'):
    """FR-CONJ-003/004 — Associer un sujet au bon pronom de conjugaison."""
    cases = [
        ('Léa', 'elle', 'nom féminin singulier', 'feminine singular noun'),
        ('Samir', 'il', 'nom masculin singulier', 'masculine singular noun'),
        ('Le petit chien', 'il', 'groupe du nom masculin singulier', 'masculine singular noun phrase'),
        ('La grande forêt', 'elle', 'groupe du nom féminin singulier', 'feminine singular noun phrase'),
        ('Les élèves', 'ils', 'groupe du nom masculin pluriel', 'masculine plural noun phrase'),
        ('Les fleurs jaunes', 'elles', 'groupe du nom féminin pluriel', 'feminine plural noun phrase'),
        ('Maya et moi', 'nous', 'un nom + moi = 1re personne du pluriel', 'someone + moi = nous'),
        ('Toi et ton frère', 'vous', 'toi + une autre personne = 2e personne du pluriel', 'toi + someone else = vous'),
        ('Léa et Maya', 'elles', 'deux sujets féminins = 3e personne du pluriel', 'two feminine subjects = elles'),
        ('Samir et Léa', 'ils', 'un sujet masculin + un sujet féminin = ils', 'mixed masculine + feminine subjects = ils'),
    ]
    pool = cases[:6] if level == 'easy' else cases
    subj, pron, why_fr, why_en = random.choice(pool)
    prompt = f'Par quel pronom peut-on remplacer le sujet **{subj}**?'
    hint_fr = 'Demande-toi si le sujet est masculin ou féminin, singulier ou pluriel.'
    hint_en = 'Check if the subject is masculine/feminine and singular/plural (with "moi" → nous, with "toi" → vous).'
    expl_fr = f'On remplace « {subj} » par **{pron}** ({why_fr}).'
    expl_en = f'Replace "{subj}" with **{pron}** ({why_en}).'
    all_prons = ['je', 'tu', 'il', 'elle', 'nous', 'vous', 'ils', 'elles']
    distractors = [(p, 'conj_person', 'Vérifie le genre, le nombre et la personne du sujet.', 'Check the subject’s gender, number and person.')
                   for p in pick_distinct([x for x in all_prons if x != pron], 3)]
    return fr_mc(prompt, pron, distractors, hint_fr, hint_en, expl_fr, expl_en)


def fr_g3_temps_ppf_gen(level='medium'):
    """FR-CONJ-007 — Distinguer passé, présent et futur en contexte."""
    items = [
        ('Hier, nous avons patiné sur le lac.', 'Passé', '« Hier » et « avons patiné » situent l’action dans le passé.', '"Hier" (yesterday) places the action in the past.'),
        ('Autrefois, mon grand-père marchait jusqu’à l’école.', 'Passé', '« Autrefois » et « marchait » indiquent le passé.', '"Autrefois" and the imperfect indicate the past.'),
        ('En ce moment, Léa lit un roman captivant.', 'Présent', '« En ce moment » et « lit » indiquent le présent.', '"En ce moment" (right now) indicates the present.'),
        ('Aujourd’hui, les élèves chantent dans le gymnase.', 'Présent', '« Aujourd’hui » et « chantent » indiquent le présent.', '"Aujourd’hui" (today) indicates the present.'),
        ('Demain, nous irons à la cabane à sucre.', 'Futur', '« Demain » et « irons » situent l’action dans le futur.', '"Demain" (tomorrow) places the action in the future.'),
        ('La semaine prochaine, tu finiras ton projet.', 'Futur', '« La semaine prochaine » et « finiras » indiquent le futur.', '"La semaine prochaine" (next week) indicates the future.'),
        ('Le chat dormait tranquillement sur le tapis.', 'Passé', '« dormait » est à l’imparfait (un temps du passé).', '"dormait" is in the imperfect (a past tense).'),
        ('Les oiseaux reviendront au printemps.', 'Futur', '« reviendront » est au futur simple.', '"reviendront" is in the simple future tense.'),
        ('Vous choisissez un livre à la bibliothèque.', 'Présent', '« choisissez » est au présent de l’indicatif.', '"choisissez" is in the present tense.'),
    ]
    pool = items[:6] if level == 'easy' else items
    sent, ans, expl_fr, expl_en = random.choice(pool)
    prompt = f'À quel moment se déroule cette phrase : « {sent} »?'
    hint_fr = 'Observe les mots de temps (hier, aujourd’hui, demain) et la terminaison du verbe.'
    hint_en = 'Look at time clues (yesterday, today, tomorrow) and the verb ending.'
    distractors = [(t, 'conj_tense', 'Observe bien le temps du verbe et l’indice de temps.', 'Check the verb tense and time clue.')
                   for t in ('Passé', 'Présent', 'Futur') if t != ans]
    return fr_mc(prompt, ans, distractors, hint_fr, hint_en, expl_fr, expl_en)


def fr_g3_etre_avoir_present_gen(level='medium'):
    """FR-CONJ-008/009 — Conjuguer être et avoir au présent."""
    v = random.choice([x for x in _verbs(max_grade=3) if x['infinitive'] in ('être', 'avoir')])
    return _conjugate_exercise(v, 'present', level)


def fr_g3_present_reguliers_gen(level='medium'):
    """FR-CONJ-010 — Conjuguer les verbes réguliers (-er, -ir) au présent."""
    pool = _verbs(regular=True, max_grade=3 if level == 'easy' else 4)
    return _conjugate_exercise(random.choice(pool), 'present', level)


def fr_g4_present_irreguliers_gen(level='medium'):
    """FR-CONJ-011 — Conjuguer les verbes fréquents irréguliers au présent."""
    pool = _verbs(regular=False, max_grade=4 if level != 'hard' else 6)
    return _conjugate_exercise(random.choice(pool), 'present', level)


def fr_g4_imparfait_gen(level='medium'):
    """FR-CONJ-012 — Conjuguer à l’imparfait."""
    pool = _verbs(regular=True, max_grade=4) if level == 'easy' else _verbs(max_grade=5)
    return _conjugate_exercise(random.choice(pool), 'imparfait', level)


def fr_g4_futur_simple_gen(level='medium'):
    """FR-CONJ-013 — Conjuguer au futur simple."""
    pool = _verbs(regular=True, max_grade=4) if level == 'easy' else _verbs(max_grade=5)
    return _conjugate_exercise(random.choice(pool), 'futur', level)


def fr_g5_passe_compose_gen(level='medium'):
    """FR-CONJ-014/015/016 — Conjuguer au passé composé (auxiliaire + participe passé)."""
    pool = _verbs(max_grade=5)
    # Keep masculine subjects for être verbs here so agreement is unambiguous (être agreement tested in G6 Accords)
    v = random.choice(pool)
    idx = random.randrange(6)
    aux_form = _AUX_PRES[v['aux']][idx]
    pp = v['pp']
    if v['aux'] == 'être' and idx in (3, 4, 5):
        pp = pp + 's'
    correct = f'{aux_form} {pp}'
    blank = _subj_blank(idx, aux_form)
    prompt = f'Conjugue **{v["infinitive"]}** au passé composé : {blank} {v["object"]}.'
    hint_fr = f'Le passé composé se forme avec l’auxiliaire « {v["aux"]} » au présent + le participe passé.'
    hint_en = f'Passé composé uses auxiliary "{v["aux"]}" in the present + past participle.'
    full = _subj_display(idx, correct)
    expl_fr = f'Au passé composé : **{full}** (auxiliaire « {v["aux"]} » + participe passé « {pp} »).'
    expl_en = f'In passé composé: **{full}** (auxiliary "{v["aux"]}" + past participle "{pp}").'
    if level == 'easy':
        wrong_aux = 'être' if v['aux'] == 'avoir' else 'avoir'
        d1 = f'{_AUX_PRES[wrong_aux][idx]} {pp}'
        d2 = f'{_AUX_PRES[v["aux"]][(idx + 1) % 6]} {pp}'
        d3 = f'{aux_form} {v["infinitive"]}'
        distractors = [
            (d1, 'conj_tense', f'Ce verbe se conjugue avec l’auxiliaire « {v["aux"]} ».', f'This verb takes auxiliary "{v["aux"]}".'),
            (d2, 'conj_person', 'L’auxiliaire doit s’accorder avec le sujet.', 'The auxiliary must agree with the subject.'),
            (d3, 'conj_participle', 'Utilise le participe passé, pas l’infinitif.', 'Use the past participle, not the infinitive.'),
        ]
        return fr_mc(prompt, correct, distractors, hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [correct], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


def fr_g5_imperatif_gen(level='medium'):
    """FR-CONJ-017 — Conjuguer à l’impératif présent."""
    pool = _verbs(max_grade=5, with_imperatif=True)
    v = random.choice(pool)
    pers_key, p_fr, p_en = random.choice([
        ('tu', '2e personne du singulier (tu)', '2nd person singular (tu)'),
        ('nous', '1re personne du pluriel (nous)', '1st person plural (nous)'),
        ('vous', '2e personne du pluriel (vous)', '2nd person plural (vous)'),
    ])
    correct = v['imperatif'][pers_key]
    prompt = f'Conjugue le verbe **{v["infinitive"]}** à l’impératif présent, à la {p_fr} : ___ {v["object"]}!'
    hint_fr = 'À l’impératif, il n’y a pas de pronom sujet. Attention : les verbes en -er ne prennent pas de -s avec « tu ».'
    hint_en = 'The imperative omits the subject pronoun. Regular -er verbs drop the -s in the tu form.'
    expl_fr = f'À l’impératif présent ({p_fr}), « {v["infinitive"]} » s’écrit : **{correct}**.'
    expl_en = f'In the present imperative ({p_en}), "{v["infinitive"]}" is **{correct}**.'
    if level == 'easy':
        other_imp = [val for k, val in v['imperatif'].items() if k != pers_key]
        extra_wrong = [correct + 's'] if (pers_key == 'tu' and v['group'] == 1) else [v['infinitive']]
        distractors = [(d, 'conj_person', 'Vérifie la personne demandée à l’impératif.', 'Check the requested person in the imperative.')
                       for d in other_imp + extra_wrong if d != correct]
        return fr_mc(prompt, correct, distractors, hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [correct], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


def fr_g6_conditionnel_gen(level='medium'):
    """FR-CONJ-018 — Conjuguer au conditionnel présent."""
    pool = _verbs(regular=True, max_grade=6) if level == 'easy' else _verbs(max_grade=6)
    return _conjugate_exercise(random.choice(pool), 'conditionnel', level)


def fr_g6_infinitif_participe_gen(level='medium'):
    """FR-CONJ-019 — Distinguer l’infinitif (-er) et le participe passé (-é)."""
    cases = [
        ('Léa aime ___ au hockey l’hiver.', 'jouer', 'joué', 'mordre', 'mordu', True),
        ('Les élèves ont ___ un beau dessin.', 'terminé', 'terminer', 'vendu', 'vendre', False),
        ('Nous devons ___ nos devoirs avant le souper.', 'terminer', 'terminé', 'vendre', 'vendu', True),
        ('Mon frère a ___ sa tuque dans l’autobus.', 'oublié', 'oublier', 'vendu', 'vendre', False),
        ('Je vais ___ mes amis au parc.', 'retrouver', 'retrouvé', 'vendre', 'vendu', True),
        ('Tu as ___ une excellente chanson.', 'chanté', 'chanter', 'vendu', 'vendre', False),
        ('Pour ___ le défi, il faut bien lire.', 'gagner', 'gagné', 'vendre', 'vendu', True),
        ('Le vent a ___ les feuilles d’érable.', 'emporté', 'emporter', 'vendu', 'vendre', False),
        ('Il veut ___ une lettre à sa grand-mère.', 'envoyer', 'envoyé', 'vendre', 'vendu', True),
        ('Nous avons ___ des pommes au verger.', 'ramassé', 'ramasser', 'vendu', 'vendre', False),
    ]
    sent, ans, wrong, rep_ok, rep_bad, is_inf = random.choice(cases)
    prompt = f'Complète avec la bonne terminaison (-er ou -é) : {sent}'
    hint_fr = f'Remplace le verbe par « {rep_ok} » ou « {rep_bad} » pour entendre si c’est l’infinitif ou le participe passé.'
    hint_en = 'Replace the verb with "vendre" (infinitive → -er) or "vendu" (past participle → -é).'
    expl_fr = (f'On peut remplacer par « {rep_ok} » (infinitif) → **{ans}**.' if is_inf
               else f'On peut remplacer par « {rep_ok} » (participe passé après l’auxiliaire) → **{ans}**.')
    expl_en = (f'Replacing with infinitive "{rep_ok}" works → **{ans}**.' if is_inf
               else f'Replacing with past participle "{rep_ok}" works → **{ans}**.')
    if level == 'hard':
        return fr_typed(prompt, [ans], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')
    return fr_mc(prompt, ans,
                 [(wrong, 'conj_participle', f'On ne peut pas remplacer par « {rep_bad} ».', f'"{rep_bad}" does not fit here.')],
                 hint_fr, hint_en, expl_fr, expl_en)
