"""
g6_strategies.py — Grade-6 word-problem reading strategies (content_g6.md §7).

Topics:
  g6_relevant_info_gen        QCM             – which piece of information is useless for the question?
  g6_comparative_phrase_gen   typed (integer) – "X welcomed 7 000 more visitors than Y" → Y + 7 000 (hard adds an unneeded fact)
"""
import random
from .base import _tagged_shuffle_mc
from . import scenarios as sc

_UNIT_EN = {'habitants': 'inhabitants', 'visiteurs': 'visitors'}
_ATTR_ART_FR = {'prix': 'le prix', 'nombre de visiteurs': 'le nombre de visiteurs'}


def _cap(t):
    return t[0].upper() + t[1:]


def _de_fr(s):
    """« de » + a subject, with the contractions: du bateau, des…, de la roulotte, de l’exposition, de Saint-Marc."""
    if s.startswith('le '):
        return 'du ' + s[3:]
    if s.startswith('les '):
        return 'des ' + s[4:]
    if s.startswith(('la ', "l'", 'l’')):
        return 'de ' + s
    return sc.de(s)


def _qty(n, unit, lang):
    """52 647 $ (fr) / $52 647 (en) / 900 kg / 5 000 visitors."""
    if unit == '$':
        return f'{sc.fmt_n(n)} $' if lang == 'fr' else f'${sc.fmt_n(n)}'
    return f'{sc.fmt_n(n)} {unit if lang == "fr" else _UNIT_EN.get(unit, unit)}'


def _phrase_en(n, unit, way, other):
    """'5 000 more inhabitants than X' / '$800 less than X' / '900 kg more than X'."""
    if unit in _UNIT_EN:
        return f'{sc.fmt_n(n)} {way if way == "more" else "fewer"} {_UNIT_EN[unit]} than {other}'
    return f'{_qty(n, unit, "en")} {way} than {other}'


def _build(level):
    """A comparative story: two facts + one question, and one unneeded fact.

    The unneeded fact is off-topic at easy/medium; at hard it is about a THIRD subject
    of the same kind (the population of another town…), so the child must check what
    the question asks instead of spotting the odd one out."""
    c = random.choice(sc.COMPARATIVES)
    (a_fr, a_en), (b_fr, b_en), (x_fr, x_en) = random.sample(c['subjects'], 3)
    base = random.randint(c['lo'], c['hi'])
    mode = random.choice(['more', 'less'] if level != 'hard' else ['more', 'less', 'times'])
    unit = c['unit']
    if mode == 'times':
        diff = random.randint(2, 4)
        base = random.randint(c['lo'], max(c['lo'], c['hi'] // diff))     # the product stays realistic
        answer = base * diff
        calc = f'{sc.fmt_n(base)} × {diff} = {sc.fmt_n(answer)}'
        phrase = (f'{diff} fois plus … que', f'{diff} times as … as'), ('on multiplie', 'multiply')
    else:
        if level == 'easy':
            diff = random.randint(1, 9) * 10 ** (len(str(base)) - 2)
        else:
            diff = random.randint(1, 99) * 10 ** max(0, len(str(base)) - 3)
        if mode == 'more':
            answer = base + diff
            calc = f'{sc.fmt_n(base)} + {sc.fmt_n(diff)} = {sc.fmt_n(answer)}'
            phrase = (f'{_qty(diff, unit, "fr")} de plus que {a_fr}', _phrase_en(diff, unit, 'more', a_en)), ('on additionne', 'add')
        else:
            diff = min(diff, base - 1)
            answer = base - diff
            calc = f'{sc.fmt_n(base)} − {sc.fmt_n(diff)} = {sc.fmt_n(answer)}'
            phrase = (f'{_qty(diff, unit, "fr")} de moins que {a_fr}', _phrase_en(diff, unit, 'less', a_en)), ('on soustrait', 'subtract')
    fact1_fr = c['fact_fr'].format(S=_cap(a_fr), n=sc.fmt_n(base))
    fact1_en = c['fact_en'].format(S=_cap(a_en), n=sc.fmt_n(base))
    fact2_fr = c[mode + '_fr'].format(S=_cap(b_fr), T=a_fr, n=sc.fmt_n(diff))
    fact2_en = c[mode + '_en'].format(S=_cap(b_en), T=a_en, n=sc.fmt_n(diff))
    q_fr = c['q_fr'].format(S=b_fr)
    q_en = c['q_en'].format(S=b_en)
    if level == 'hard':
        xn = sc.fmt_n(random.randint(c['lo'], c['hi']))
        dist_fr, dist_en = c['fact_fr'].format(S=_cap(x_fr), n=xn), c['fact_en'].format(S=_cap(x_en), n=xn)
    else:
        # The off-topic fact must not talk about one of the two subjects nor about the
        # same quantity (a second value for the same subject would contradict the story).
        names = {w.lower() for s in (a_fr, b_fr) for w in s.replace("'", ' ').split()} - {'le', 'la', 'l', 'de', 'des', 'les', 'du'}
        safe = [f for f in sc.DISTRACTOR_FACTS
                if not ({w.lower().strip('.') for w in f[0].replace("'", ' ').split()} & names)
                and unit not in f[0]]
        d_fr, d_en, dlo, dhi = random.choice(safe or sc.DISTRACTOR_FACTS)
        dn = sc.fmt_n(random.randint(dlo, dhi))
        dist_fr, dist_en = d_fr.format(n=dn), d_en.format(n=dn)
    art = _ATTR_ART_FR.get(c['attr_fr'], f"la {c['attr_fr']}")
    return dict(fact1_fr=fact1_fr, fact1_en=fact1_en, fact2_fr=fact2_fr, fact2_en=fact2_en,
                q_fr=q_fr, q_en=q_en, dist_fr=dist_fr, dist_en=dist_en, answer=answer, calc=calc,
                unit=unit, attr_fr=c['attr_fr'], attr_en=c['attr_en'], attr_art_fr=art,
                subj_fr=b_fr, subj_en=b_en, phrase=phrase,
                res_fr=_qty(answer, unit, 'fr'), res_en=_qty(answer, unit, 'en'),
                # raw story parts (used by g6_comparative_phrase_gen to invert the question)
                c=c, a_fr=a_fr, a_en=a_en, b_fr=b_fr, b_en=b_en, base=base, diff=diff, mode=mode)


def g6_relevant_info_gen(level='easy'):
    s = _build(level)
    facts_fr = [s['fact1_fr'], s['fact2_fr'], s['dist_fr']]
    facts_en = [s['fact1_en'], s['fact2_en'], s['dist_en']]
    order = list(range(3))
    random.shuffle(order)
    story_fr = ' '.join(facts_fr[i] for i in order)
    story_en = ' '.join(facts_en[i] for i in order)
    correct = (s['dist_fr'], s['dist_en'])
    tagged = [
        ((s['fact1_fr'], s['fact1_en']), 'needed_fact', 'This gives the starting value you need.', 'Cette donnée donne la valeur de départ nécessaire.'),
        ((s['fact2_fr'], s['fact2_en']), 'needed_fact', 'This gives the comparison you need.', 'Cette donnée donne la comparaison nécessaire.'),
        (('Toutes les informations sont utiles.', 'All the information is useful.'), 'all_useful', 'One fact is not used in the calculation.', 'Une des données ne sert pas au calcul.'),
        (("Aucune information n'est utile.", 'No information is useful.'), 'none_useful', 'Two facts are needed to answer.', 'Deux données sont nécessaires pour répondre.'),
    ]
    return {
        'q_type': 'multiple_choice',
        'prompt_fr': f"{story_fr} **{s['q_fr']}**\n\nQuelle information est **inutile** pour répondre à la question ?",
        'prompt_en': f"{story_en} **{s['q_en']}**\n\nWhich piece of information is **not needed** to answer the question?",
        'hint_fr': "Relis la question : de quoi et de qui parle-t-elle ? Une donnée qui ne sert pas au calcul est inutile.",
        'hint_en': 'Reread the question: what and whom is it about? A fact that is not used in the calculation is not needed.',
        'show_illustration': False, 'shape_data': [],
        'choices': _tagged_shuffle_mc(correct, tagged), 'pairs': [],
        'explanation_en': '\n'.join([f"The question is about the {s['attr_en']} of {s['subj_en']}.",
                                     f"Needed: “{s['fact1_en']}” and “{s['fact2_en']}” → {s['calc']}.",
                                     f"Not needed: “{s['dist_en']}”"]),
        'explanation_fr': '\n'.join([f"La question porte sur {s['attr_art_fr']} : « {s['q_fr']} »",
                                     f"Nécessaire : « {s['fact1_fr']} » et « {s['fact2_fr']} » → {s['calc']}.",
                                     f"Inutile : « {s['dist_fr']} »"]),
        'correct_answers': [s['dist_fr'], s['dist_en']],
    }


def g6_comparative_phrase_gen(level='easy'):
    s = _build(level)
    c, mode, base, diff = s['c'], s['mode'], s['base'], s['diff']
    a_fr, a_en, b_fr, b_en = s['a_fr'], s['a_en'], s['b_fr'], s['b_en']
    big = base * diff if mode == 'times' else (base + diff if mode == 'more' else base - diff)   # value of B
    # Medium/hard: sometimes the value of the COMPARED subject (B) is given and the question
    # asks for the reference (A): "B has 5 000 more than A; B has 20 000" → subtraction.
    # A keyword rule ("plus que" → add) fails here, so the child must picture who has more.
    inverted = level != 'easy' and random.random() < 0.4
    fact2 = (s['fact2_fr'], s['fact2_en'])
    if inverted:
        fact1 = (c['fact_fr'].format(S=_cap(b_fr), n=sc.fmt_n(big)), c['fact_en'].format(S=_cap(b_en), n=sc.fmt_n(big)))
        q_fr, q_en = c['q_fr'].format(S=a_fr), c['q_en'].format(S=a_en)
        answer = base
        if mode == 'more':
            calc = f'{sc.fmt_n(big)} − {sc.fmt_n(diff)} = {sc.fmt_n(base)}'
        elif mode == 'less':
            calc = f'{sc.fmt_n(big)} + {sc.fmt_n(diff)} = {sc.fmt_n(base)}'
        else:
            calc = f'{sc.fmt_n(big)} ÷ {diff} = {sc.fmt_n(base)}'
        known_fr, known_en, ask_fr, ask_en = b_fr, b_en, a_fr, a_en
    else:
        fact1 = (s['fact1_fr'], s['fact1_en'])
        q_fr, q_en, answer, calc = s['q_fr'], s['q_en'], s['answer'], s['calc']
        known_fr, known_en, ask_fr, ask_en = a_fr, a_en, b_fr, b_en
    facts = [fact1, fact2]
    if level == 'hard':
        facts.append((s['dist_fr'], s['dist_en']))
        random.shuffle(facts)
    # "Who has more?" reasoning, in words that fit every attribute (prix, masse, population…).
    art_fr = s['attr_art_fr']
    fem = art_fr.startswith('la ')
    grand, petit = ('grande', 'petite') if fem else ('grand', 'petit')
    Art_fr = _cap(art_fr)
    D_fr, D_en = _qty(diff, s['unit'], 'fr'), _qty(diff, s['unit'], 'en')
    if mode == 'times':
        who_fr = f"{Art_fr} est {diff} fois plus {grand} pour {b_fr} que pour {a_fr}."
        who_en = f"The {s['attr_en']} is {diff} times as large for {b_en} as for {a_en}."
    else:
        adj_fr, adj_en = (grand, 'greater') if mode == 'more' else (petit, 'smaller')
        who_fr = f"{Art_fr} est plus {adj_fr} pour {b_fr} que pour {a_fr} : l'écart est de {D_fr}."
        who_en = f"The {s['attr_en']} is {adj_en} for {b_en} than for {a_en}: the difference is {D_en}."
    if mode == 'times':
        step_fr = (f"On connaît la valeur {_de_fr(a_fr)} : on multiplie par {diff} pour trouver celle {_de_fr(b_fr)}."
                   if not inverted else
                   f"On connaît la valeur {_de_fr(b_fr)}, la plus grande : on divise par {diff} pour trouver celle {_de_fr(a_fr)}.")
        step_en = (f"We know {a_en}: multiply by {diff} to find {b_en}." if not inverted else
                   f"We know {b_en}, the larger one: divide by {diff} to find {a_en}.")
    else:
        ask_bigger = (mode == 'more') != inverted          # is the unknown the larger value?
        if ask_bigger:
            step_fr = f"{_cap(ask_fr)} a la plus grande valeur : on part de la valeur {_de_fr(known_fr)} et on ajoute l'écart."
            step_en = f"{_cap(ask_en)} has the larger value: start from {known_en} and add the difference."
        else:
            step_fr = f"{_cap(ask_fr)} a la plus petite valeur : on part de la valeur {_de_fr(known_fr)} et on enlève l'écart."
            step_en = f"{_cap(ask_en)} has the smaller value: start from {known_en} and take away the difference."
    expl_fr, expl_en = [who_fr, step_fr], [who_en, step_en]
    if level == 'hard':
        expl_fr.append(f"« {s['dist_fr']} » ne sert pas.")
        expl_en.append(f"“{s['dist_en']}” is not needed.")
    expl_fr += [calc, f"Réponse : {_qty(answer, s['unit'], 'fr')}"]
    expl_en += [calc, f"Answer: {_qty(answer, s['unit'], 'en')}"]
    extra_fr = ' Une des données ne sert pas.' if level == 'hard' else ''
    extra_en = ' One of the facts is not needed.' if level == 'hard' else ''
    return {
        'q_type': 'text_input', 'answer_type': 'integer',
        'prompt_fr': f"{' '.join(f[0] for f in facts)} **{q_fr}**",
        'prompt_en': f"{' '.join(f[1] for f in facts)} **{q_en}**",
        'hint_fr': ("Qui est comparé à qui ? Pour celui que tu cherches, la valeur est-elle plus grande ou plus petite "
                    "que pour l'autre ? Dessine deux barres, une pour chacun, avant de calculer." + extra_fr),
        'hint_en': ("Who is compared with whom? For the one you are looking for, is the value larger or smaller "
                    "than for the other? Draw two bars, one for each, before you calculate." + extra_en),
        'show_illustration': False, 'shape_data': [], 'choices': [], 'pairs': [],
        'explanation_en': '\n'.join(expl_en),
        'explanation_fr': '\n'.join(expl_fr),
        'correct_answers': [str(answer)],
    }
