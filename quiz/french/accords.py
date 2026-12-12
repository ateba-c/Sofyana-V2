"""
Deterministic French agreement (Accords) generators (Grades 3-6, PFEQ).

Uses curated noun & adjective tables from quiz/french/data/lexicon.json with
explicit gender/number features and donor/receiver explanations.
"""
import random

from .kit import fr_mc, fr_typed, pick_distinct
from .variant import filter_variant, load_data


def _lex():
    data = load_data('lexicon.json')
    return filter_variant(data['nouns']), filter_variant(data['adjectives'])


def _adj_form(adj, gender, number):
    key = ('m' if gender == 'm' else 'f') + ('s' if number == 'sg' else 'p')
    return adj[key]


def _gn_article(noun, number, definite=True):
    if number == 'pl':
        return 'les' if definite else 'des'
    return noun['det_sg'] if definite else noun['det_indef']


def _join_det(det, word):
    return f'{det}{word}' if det.endswith('’') else f'{det} {word}'


def fr_g3_genre_nombre_nom_gen(level='medium'):
    """FR-AGR-001/002 — Identifier le genre et le nombre du nom."""
    nouns, _ = _lex()
    n = random.choice(nouns)
    number = random.choice(['sg', 'pl'])
    word = n['sg'] if number == 'sg' else n['pl']
    det = _gn_article(n, number, definite=(number == 'pl' or n['det_sg'] != 'l’'))
    phrase = _join_det(det, word)
    if level == 'easy':
        ans = 'Masculin' if n['gender'] == 'm' else 'Féminin'
        wrong = 'Féminin' if n['gender'] == 'm' else 'Masculin'
        prompt = f'Quel est le **genre** du nom dans le groupe du nom : **{phrase}**?'
        hint_fr = f'Mets « un » ou « une » devant « {n["sg"]} » pour trouver son genre.'
        hint_en = f'Put "un" (masculine) or "une" (feminine) before "{n["sg"]}".'
        expl_fr = f'On dit « {n["det_indef"]} {n["sg"]} » : le nom est **{ans.lower()}**.'
        expl_en = f'We say "{n["det_indef"]} {n["sg"]}": the noun is **{ans.lower()}**.'
        return fr_mc(prompt, ans, [(wrong, 'agr_gender', f'On dit « {n["det_indef"]} {n["sg"]} ».', f'We say "{n["det_indef"]} {n["sg"]}".')],
                     hint_fr, hint_en, expl_fr, expl_en)
    g_label = 'masculin' if n['gender'] == 'm' else 'féminin'
    nb_label = 'singulier' if number == 'sg' else 'pluriel'
    ans = f'{g_label.capitalize()} {nb_label}'
    all_opts = ['Masculin singulier', 'Féminin singulier', 'Masculin pluriel', 'Féminin pluriel']
    prompt = f'Indique le **genre** et le **nombre** du nom dans : **{phrase}**.'
    hint_fr = 'Vérifie d’abord si on dit « un » ou « une », puis regarde s’il y en a un seul ou plusieurs.'
    hint_en = 'First check masculine (un) vs feminine (une), then singular vs plural.'
    expl_fr = f'« {phrase} » est **{ans.lower()}** (on dit « {n["det_indef"]} {n["sg"]} »).'
    expl_en = f'"{phrase}" is **{ans.lower()}**.'
    distractors = []
    for o in all_opts:
        if o != ans:
            err = 'agr_gender' if nb_label in o else 'agr_number'
            distractors.append((o, err, 'Vérifie à la fois le genre et le nombre.', 'Check both gender and number.'))
    return fr_mc(prompt, ans, distractors, hint_fr, hint_en, expl_fr, expl_en)


def fr_g3_feminin_regulier_gen(level='medium'):
    """FR-AGR-003 — Former le féminin régulier (+e)."""
    _, adjs = _lex()
    adj = random.choice([a for a in adjs if a['regular']])
    prompt = f'Écris l’adjectif **{adj["ms"]}** au féminin singulier : une fleur ___.'
    hint_fr = 'Pour former le féminin régulier d’un adjectif, on ajoute un -e à la fin.'
    hint_en = 'To form the regular feminine of an adjective, add -e at the end.'
    expl_fr = f'Au féminin singulier, « {adj["ms"]} » prend un -e : **{adj["fs"]}**.'
    expl_en = f'Feminine singular of "{adj["ms"]}" adds -e: **{adj["fs"]}**.'
    if level == 'easy':
        return fr_mc(prompt, adj['fs'], [
            (adj['ms'], 'agr_gender', 'N’oublie pas la marque du féminin (-e).', 'Remember the feminine -e.'),
            (adj['fp'], 'agr_number', '« une fleur » est au singulier, pas au pluriel.', '"une fleur" is singular, not plural.'),
            (adj['mp'], 'agr_gender', 'C’est le masculin pluriel.', 'That is masculine plural.'),
        ], hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [adj['fs']], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


def fr_g3_pluriel_regulier_gen(level='medium'):
    """FR-AGR-005 — Former le pluriel régulier (+s)."""
    nouns, _ = _lex()
    n = random.choice([x for x in nouns if x['pl_rule'] == 's'])
    prompt = f'Écris le nom **{n["sg"]}** au pluriel : des ___.'
    hint_fr = 'La règle générale du pluriel en français consiste à ajouter un -s.'
    hint_en = 'The regular plural rule in French adds -s to the noun.'
    expl_fr = f'Au pluriel régulier : des **{n["pl"]}**.'
    expl_en = f'Regular plural: des **{n["pl"]}**.'
    if level == 'easy':
        return fr_mc(prompt, n['pl'], [
            (n['sg'], 'agr_number', 'N’oublie pas le -s du pluriel.', 'Remember the plural -s.'),
            (n['sg'] + 'x', 'agr_number', 'Ce nom prend un -s au pluriel, pas un -x.', 'This noun takes -s, not -x.'),
            (n['sg'] + 'es', 'agr_number', 'Il suffit d’ajouter -s.', 'Simply add -s.'),
        ], hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [n['pl']], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


def fr_g3_accord_determinant_gen(level='medium'):
    """FR-AGR-007 — Accorder le déterminant avec le nom."""
    nouns, _ = _lex()
    n = random.choice([x for x in nouns if x['det_sg'] != 'l’'])
    number = random.choice(['sg', 'pl'])
    word = n['sg'] if number == 'sg' else n['pl']
    det_sets = [
        ('mon', 'ma', 'mes'),
        ('ton', 'ta', 'tes'),
        ('ce', 'cette', 'ces'),
        ('le', 'la', 'les'),
        ('un', 'une', 'des'),
    ]
    m_d, f_d, pl_d = random.choice(det_sets)
    ans = pl_d if number == 'pl' else (m_d if n['gender'] == 'm' else f_d)
    prompt = f'Choisis le bon déterminant pour accorder le groupe du nom : **___ {word}**.'
    hint_fr = 'Repère le genre (masculin/féminin) et le nombre (singulier/pluriel) du nom donneur.'
    hint_en = 'Check the gender (masculine/feminine) and number (singular/plural) of the noun.'
    g_txt = 'masculin' if n['gender'] == 'm' else 'féminin'
    nb_txt = 'singulier' if number == 'sg' else 'pluriel'
    expl_fr = f'Le nom « {word} » est {g_txt} {nb_txt} : on choisit **{ans} {word}**.'
    expl_en = f'"{word}" is {g_txt} {nb_txt}: choose **{ans} {word}**.'
    distractors = [(d, 'agr_gender' if d in (m_d, f_d) and number == 'sg' else 'agr_number',
                    'Le déterminant reçoit le genre et le nombre du nom.', 'The determiner agrees with the noun.')
                   for d in (m_d, f_d, pl_d) if d != ans]
    return fr_mc(prompt, ans, distractors, hint_fr, hint_en, expl_fr, expl_en)


def fr_g4_feminin_particulier_gen(level='medium'):
    """FR-AGR-004 — Former le féminin particulier (-eux/-euse, -if/-ive, -er/-ère, double consonne)."""
    _, adjs = _lex()
    adj = random.choice([a for a in adjs if not a['regular']])
    rules_fr = {
        'eux_euse': 'Les adjectifs en -eux forment leur féminin en -euse.',
        'if_ive': 'Les adjectifs en -if forment leur féminin en -ive.',
        'double': 'Cet adjectif double sa consonne finale avant le -e.',
        'er_ere': 'Les adjectifs en -er prennent un accent grave au féminin : -ère.',
        'irreg': f'Le féminin particulier de « {adj["ms"]} » est « {adj["fs"]} ».',
    }
    prompt = f'Écris l’adjectif **{adj["ms"]}** au féminin singulier : une histoire ___.'
    hint_fr = rules_fr[adj['fem_rule']]
    hint_en = f'Irregular feminine pattern for "{adj["ms"]}".'
    expl_fr = f'{rules_fr[adj["fem_rule"]]} Réponse : **{adj["fs"]}**.'
    expl_en = f'Feminine singular of "{adj["ms"]}" is **{adj["fs"]}**.'
    if level == 'easy':
        naive = adj['ms'] + 'e'
        cands = [naive, adj['ms'], adj['fp']]
        distractors = [(c, 'agr_gender', rules_fr[adj['fem_rule']], 'Check the irregular feminine ending.')
                       for c in cands if c != adj['fs']]
        return fr_mc(prompt, adj['fs'], distractors, hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [adj['fs']], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


def fr_g4_pluriel_particulier_gen(level='medium'):
    """FR-AGR-006 — Former le pluriel particulier (-eau→-eaux, -al→-aux, -ou→-oux, invariables)."""
    nouns, _ = _lex()
    n = random.choice([x for x in nouns if x['pl_rule'] != 's'])
    rules = {
        'eau_x': ('Les noms en -eau prennent un -x au pluriel.', 'Nouns ending in -eau take -x in the plural.'),
        'al_aux': ('Ces noms en -al forment leur pluriel en -aux.', 'These -al nouns change to -aux in the plural.'),
        'ou_x': ('Ce nom fait partie des 7 noms en -ou qui prennent un -x (bijou, caillou, chou, genou, hibou, joujou, pou).',
                 'This noun is one of the 7 -ou nouns that take -x.'),
        'inv': ('Les noms déjà terminés par -s, -x ou -z au singulier ne changent pas au pluriel.',
                'Nouns already ending in -s, -x or -z stay unchanged in the plural.'),
    }
    r_fr, r_en = rules[n['pl_rule']]
    prompt = f'Écris le nom **{n["sg"]}** au pluriel : des ___.'
    expl_fr = f'{r_fr} Réponse : des **{n["pl"]}**.'
    expl_en = f'{r_en} Answer: des **{n["pl"]}**.'
    if level == 'easy':
        wrong = [n['sg'] + 's', n['sg'] + 'x', n['sg'] + 'es']
        distractors = [(w, 'agr_number', r_fr, r_en) for w in wrong if w != n['pl']]
        return fr_mc(prompt, n['pl'], distractors, r_fr, r_en, expl_fr, expl_en)
    return fr_typed(prompt, [n['pl']], r_fr, r_en, expl_fr, expl_en, answer_type='french_word')


def fr_g4_accord_adjectif_gen(level='medium'):
    """FR-AGR-008/009 — Accorder l’adjectif en genre et en nombre."""
    nouns, adjs = _lex()
    n = random.choice(nouns)
    adj_pool = [a for a in adjs if a['regular']] if level == 'easy' else adjs
    adj = random.choice(adj_pool)
    number = random.choice(['sg', 'pl'])
    ans = _adj_form(adj, n['gender'], number)
    noun_w = n['sg'] if number == 'sg' else n['pl']
    det = _gn_article(n, number, definite=True).capitalize()
    verb = 'est' if number == 'sg' else 'sont'
    subj = _join_det(det, noun_w)
    prompt = f'Accorde l’adjectif entre parenthèses : {subj} {verb} **___** ({adj["ms"]}).'
    g_fr = 'masculin' if n['gender'] == 'm' else 'féminin'
    nb_fr = 'singulier' if number == 'sg' else 'pluriel'
    hint_fr = f'Le nom donneur « {noun_w} » est {g_fr} {nb_fr}. Accorde l’adjectif avec lui.'
    hint_en = f'The noun "{noun_w}" is {g_fr} {nb_fr}. Agree the adjective in gender and number.'
    expl_fr = f'« {subj} » est {g_fr} {nb_fr} → **{ans}**.'
    expl_en = f'"{subj}" is {g_fr} {nb_fr} → **{ans}**.'
    if level == 'easy':
        forms = [adj['ms'], adj['fs'], adj['mp'], adj['fp']]
        distractors = []
        for f in forms:
            if f != ans:
                err = 'agr_gender' if f in (adj['ms'], adj['fs']) and number == 'sg' else 'agr_number'
                distractors.append((f, err, f'Vérifie le genre ({g_fr}) et le nombre ({nb_fr}).', 'Check both gender and number.'))
        return fr_mc(prompt, ans, distractors, hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [ans], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


def fr_g4_accord_gn_gen(level='medium'):
    """FR-AGR-010/011/012 — Accorder le groupe du nom (donneur et receveurs)."""
    nouns, adjs = _lex()
    n = random.choice(nouns)
    adj = random.choice(adjs if level != 'easy' else [a for a in adjs if a['regular']])
    number = random.choice(['sg', 'pl'])
    noun_w = n['sg'] if number == 'sg' else n['pl']
    det = _gn_article(n, number, definite=False)
    ans = _adj_form(adj, n['gender'], number)
    prompt = f'Dans le groupe du nom « {det} {noun_w} **___** ({adj["ms"]}) », écris l’adjectif accordé avec le nom donneur.'
    g_fr = 'masculin' if n['gender'] == 'm' else 'féminin'
    nb_fr = 'singulier' if number == 'sg' else 'pluriel'
    hint_fr = f'Dans un groupe du nom, le nom (« {noun_w} ») est le donneur d’accord : il donne son genre et son nombre.'
    hint_en = f'The head noun "{noun_w}" gives its gender and number to the determiner and adjective.'
    expl_fr = f'Le nom donneur « {noun_w} » ({g_fr} {nb_fr}) donne son accord au receveur : **{det} {noun_w} {ans}**.'
    expl_en = f'Head noun "{noun_w}" ({g_fr} {nb_fr}) → **{det} {noun_w} {ans}**.'
    if level == 'easy':
        distractors = [(f, 'agr_gender' if f == _adj_form(adj, 'f' if n['gender'] == 'm' else 'm', number) else 'agr_number',
                        'Accorde l’adjectif avec le nom donneur.', 'Agree the adjective with the head noun.')
                       for f in (adj['ms'], adj['fs'], adj['mp'], adj['fp']) if f != ans]
        return fr_mc(prompt, ans, distractors, hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [ans], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


def fr_g5_accord_sujet_verbe_gen(level='medium'):
    """FR-AGR-013/014/015 — Accorder le verbe avec un sujet simple, développé ou coordonné."""
    cases = [
        # (level_min, sentence_template, inf, correct, distractors, subj_label, pron)
        (1, 'Les enfants ___ (jouer, présent) dans la cour.', 'jouer', 'jouent', ['joue', 'joues', 'jouons'], 'Les enfants', 'ils'),
        (1, 'La petite fille ___ (chanter, présent) une chanson.', 'chanter', 'chante', ['chantent', 'chantes', 'chantons'], 'La petite fille', 'elle'),
        (1, 'Les oiseaux bleus ___ (voler, présent) au-dessus du lac.', 'voler', 'volent', ['vole', 'voles', 'volons'], 'Les oiseaux bleus', 'ils'),
        (2, 'Les amis de mon frère ___ (arriver, présent) à l’heure.', 'arriver', 'arrivent', ['arrive', 'arrives', 'arrivons'], 'Les amis de mon frère', 'ils'),
        (2, 'La couverture des livres ___ (être, présent) colorée.', 'être', 'est', ['sont', 'es', 'êtes'], 'La couverture des livres', 'elle'),
        (2, 'Le chef des pompiers ___ (parler, présent) aux élèves.', 'parler', 'parle', ['parlent', 'parles', 'parlons'], 'Le chef des pompiers', 'il'),
        (3, 'Léa et Samir ___ (préparer, présent) une affiche.', 'préparer', 'préparent', ['prépare', 'prépares', 'préparons'], 'Léa et Samir', 'ils'),
        (3, 'Toi et ton cousin ___ (finir, présent) le casse-tête.', 'finir', 'finissez', ['finissent', 'finis', 'finit'], 'Toi et ton cousin', 'vous'),
        (3, 'Mon ami et moi ___ (choisir, présent) un roman québécois.', 'choisir', 'choisissons', ['choisissent', 'choisis', 'choisit'], 'Mon ami et moi', 'nous'),
    ]
    max_lv = 1 if level == 'easy' else (2 if level == 'medium' else 3)
    pool = [c for c in cases if c[0] <= max_lv]
    _, sent, inf, ans, wrongs, subj, pron = random.choice(pool)
    prompt = f'Accorde le verbe avec son sujet : {sent}'
    hint_fr = f'Pose la question « Qui est-ce qui…? » pour trouver le noyau du sujet (« {subj} » → {pron}).'
    hint_en = f'Find the true subject ("{subj}" → {pron}) and agree the verb with it.'
    expl_fr = f'Le sujet « {subj} » peut être remplacé par « {pron} » → **{ans}**.'
    expl_en = f'The subject "{subj}" corresponds to "{pron}" → **{ans}**.'
    if level == 'easy':
        return fr_mc(prompt, ans,
                     [(w, 'agr_subject_verb', f'Remplace « {subj} » par « {pron} ».', f'Replace "{subj}" with "{pron}".') for w in wrongs],
                     hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [ans], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')


def fr_g6_accord_attribut_pp_gen(level='medium'):
    """FR-AGR-016/017 — Accorder l’attribut du sujet et le participe passé employé avec être."""
    cases = [
        ('Les élèves sont ___ (partir) en sortie scolaire.', 'partis', ['parti', 'partie', 'partit'], 'Les élèves (masculin pluriel)', 'participe passé avec être'),
        ('Maya est ___ (arriver) la première à la patinoire.', 'arrivée', ['arrivé', 'arrivés', 'arriver'], 'Maya (féminin singulier)', 'participe passé avec être'),
        ('Les joueuses sont ___ (devenir) très rapides.', 'devenues', ['devenu', 'devenue', 'devenus'], 'Les joueuses (féminin pluriel)', 'participe passé avec être'),
        ('Mes soeurs sont ___ (aller) à la bibliothèque.', 'allées', ['allé', 'allée', 'allés'], 'Mes soeurs (féminin pluriel)', 'participe passé avec être'),
        ('Les pommes du verger semblent ___ (mûr).', 'mûres', ['mûr', 'mûre', 'mûrs'], 'Les pommes (féminin pluriel)', 'attribut du sujet'),
        ('Cette rivière paraît ___ (calme) ce matin.', 'calme', ['calmes', 'calmé', 'calmée'], 'Cette rivière (féminin singulier)', 'attribut du sujet'),
        ('Les chemins forestiers restent ___ (glissant) en hiver.', 'glissants', ['glissant', 'glissante', 'glissantes'], 'Les chemins (masculin pluriel)', 'attribut du sujet'),
        ('La neige est ___ (tomber) toute la nuit.', 'tombée', ['tombé', 'tombés', 'tomber'], 'La neige (féminin singulier)', 'participe passé avec être'),
    ]
    sent, ans, wrongs, subj_info, rule_kind = random.choice(cases)
    prompt = f'Accorde le mot entre parenthèses : {sent}'
    hint_fr = f'Avec le verbe attributif ou l’auxiliaire « être », l’accord se fait avec le sujet ({subj_info}).'
    hint_en = f'With linking verbs or auxiliary "être", agree with the subject ({subj_info}).'
    expl_fr = f'Sujet : {subj_info} ({rule_kind}) → **{ans}**.'
    expl_en = f'Subject: {subj_info} ({rule_kind}) → **{ans}**.'
    if level == 'easy':
        return fr_mc(prompt, ans,
                     [(w, 'agr_gender' if w.endswith('é') or w.endswith('u') else 'agr_number',
                       'Accorde avec le sujet en genre et en nombre.', 'Agree in gender and number with the subject.') for w in wrongs],
                     hint_fr, hint_en, expl_fr, expl_en)
    return fr_typed(prompt, [ans], hint_fr, hint_en, expl_fr, expl_en, answer_type='french_word')
