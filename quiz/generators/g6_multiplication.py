"""
g6_multiplication.py — Grade-6 column multiplication & estimation (content_g6.md §4–5).

Topics:
  g6_multiply_gen          typed (integer) – 826 × 74 (2×2 easy, 3×2 medium, 3×2 with zeros/nines hard)
  g6_partial_products_gen  typed (integer) – one step of the algorithm: 826 × 4, 826 × 70, or their sum
  g6_estimate_product_gen  QCM             – best estimate by rounding: 1 835 × 21 ≈ 2 000 × 20 = 40 000
  g6_rate_problem_gen      typed (integer) – "Une reine abeille pond 1 835 œufs par jour. En 3 semaines ?" (estimate or exact)
"""
import random
from .base import _tagged_shuffle_mc
from . import scenarios as sc


def _factors(level):
    if level == 'easy':
        return random.randint(12, 99), random.randint(12, 99)
    if level == 'medium':
        return random.randint(112, 989), random.randint(12, 99)
    a = random.choice([random.randint(100, 999), int(f'{random.randint(1, 9)}0{random.randint(1, 9)}'), random.randint(890, 999)])
    b = random.choice([random.randint(12, 99), random.randint(90, 99), int(f'{random.randint(1, 9)}0')])
    return a, b


def _steps(a, b):
    u, t = b % 10, b // 10
    return a * u, a * t * 10


def _expl(a, b, lang):
    """Column multiplication a × b (b < 100): the tens row is a × (tens digit), shifted one place."""
    pu, pt = _steps(a, b)
    u, t = b % 10, b // 10
    A, PU, PT, P, T = sc.fmt_n(a), sc.fmt_n(pu), sc.fmt_n(pt), sc.fmt_n(a * b), sc.fmt_n(a * t)
    if b < 10:
        return f'{A} × {b} = {P}'
    if u == 0:                                  # 20, 40, 90…: a single row, no "× 0" step
        if lang == 'fr':
            return f'{A} × {t} = {T}, puis on ajoute un 0 (× 10) : {A} × {b} = {P}'
        return f'{A} × {t} = {T}, then add a 0 (× 10): {A} × {b} = {P}'
    if lang == 'fr':
        return (f'Étape 1 : unités → {A} × {u} = {PU}\n'
                f'Étape 2 : dizaines → {A} × {t} = {T}, décalé d’un rang (un 0 à droite) → {PT}\n'
                f'Étape 3 : {PU} + {PT} = {P}')
    return (f'Step 1: ones → {A} × {u} = {PU}\n'
            f'Step 2: tens → {A} × {t} = {T}, shifted one place (a 0 on the right) → {PT}\n'
            f'Step 3: {PU} + {PT} = {P}')


def g6_multiply_gen(level='easy'):
    a, b = _factors(level)
    u, t = b % 10, b // 10
    if u == 0:
        hint_fr = f"Multiplie {sc.fmt_n(a)} par {t}, puis ajoute un 0 à droite (× 10)."
        hint_en = f"Multiply {sc.fmt_n(a)} by {t}, then add a 0 on the right (× 10)."
    else:
        hint_fr = (f"Multiplie par {u} (unités), puis par le chiffre des dizaines {t} en décalant d’un rang "
                   f"(un 0 à droite), et additionne les deux produits partiels.")
        hint_en = (f"Multiply by {u} (ones), then by the tens digit {t}, shifted one place "
                   f"(a 0 on the right), and add the two partial products.")
    return {
        'q_type': 'text_input', 'answer_type': 'integer',
        'prompt_fr': f"Calcule : **{sc.fmt_n(a)} × {b}**",
        'prompt_en': f"Calculate: **{sc.fmt_n(a)} × {b}**",
        'hint_fr': hint_fr,
        'hint_en': hint_en,
        'show_illustration': False, 'shape_data': [], 'choices': [], 'pairs': [],
        'explanation_en': _expl(a, b, 'en'), 'explanation_fr': _expl(a, b, 'fr'),
        'correct_answers': [str(a * b)],
    }


def g6_partial_products_gen(level='easy'):
    a, b = _factors('medium' if level == 'easy' else level)
    if b % 10 in (0, 1):                   # two partial products; × 1 would just copy the number
        b = b - b % 10 + random.randint(2, 9)
    pu, pt = _steps(a, b)
    which = random.choice(['units', 'tens', 'sum']) if level != 'easy' else random.choice(['units', 'tens'])
    if level == 'hard' and which != 'tens':
        # Hard: no "add these two given numbers" item; the child finds and fixes a wrong
        # partial product (tens row not shifted, or shifted twice) and gives the true product.
        which = 'error'
    if which == 'error':
        A, u, t = sc.fmt_n(a), b % 10, b // 10
        bad = a * t if random.random() < 0.6 else pt * 10
        name = random.choice(['Léa', 'Noah', 'Maya', 'Félix', 'Rosalie', 'Samuel'])
        q_fr = (f"{name} calcule **{A} × {b}**. Ses produits partiels sont {sc.fmt_n(pu)} et {sc.fmt_n(bad)}, "
                f"et elle trouve {sc.fmt_n(pu + bad)}. Un des produits partiels est faux. Quel est le bon produit final ?")
        if name in ('Noah', 'Félix', 'Samuel'):
            q_fr = q_fr.replace('et elle trouve', 'et il trouve')
        q_en = (f"{name} calculates **{A} × {b}**. The partial products are {sc.fmt_n(pu)} and {sc.fmt_n(bad)}, "
                f"and the result is {sc.fmt_n(pu + bad)}. One partial product is wrong. What is the correct final product?")
        why_fr = ("il manque le 0 du décalage" if bad == a * t else "il y a un 0 de trop")
        why_en = ("the 0 for the shift is missing" if bad == a * t else "there is one 0 too many")
        expl_fr = [f'{b} = {t * 10} + {u}.',
                   f'Unités : {A} × {u} = {sc.fmt_n(pu)} (juste).',
                   f'Dizaines : {A} × {t * 10} = {sc.fmt_n(pt)}, pas {sc.fmt_n(bad)} : {why_fr}.',
                   f'{sc.fmt_n(pu)} + {sc.fmt_n(pt)} = {sc.fmt_n(a * b)}']
        expl_en = [f'{b} = {t * 10} + {u}.',
                   f'Ones: {A} × {u} = {sc.fmt_n(pu)} (correct).',
                   f'Tens: {A} × {t * 10} = {sc.fmt_n(pt)}, not {sc.fmt_n(bad)}: {why_en}.',
                   f'{sc.fmt_n(pu)} + {sc.fmt_n(pt)} = {sc.fmt_n(a * b)}']
        return {
            'q_type': 'text_input', 'answer_type': 'integer',
            'prompt_fr': q_fr, 'prompt_en': q_en,
            'hint_fr': f"Que représente chaque produit partiel dans {A} × {b} ? Par quel nombre multiplie-t-on vraiment {A} dans chaque ligne ?",
            'hint_en': f"What does each partial product stand for in {A} × {b}? By what number is {A} really multiplied on each line?",
            'show_illustration': False, 'shape_data': [], 'choices': [], 'pairs': [],
            'explanation_en': '\n'.join(expl_en), 'explanation_fr': '\n'.join(expl_fr),
            'correct_answers': [str(a * b)],
        }
    if which == 'units':
        q_fr = f"Dans la multiplication **{sc.fmt_n(a)} × {b}**, quel est le produit partiel des **unités** ({sc.fmt_n(a)} × {b % 10}) ?"
        q_en = f"In the multiplication **{sc.fmt_n(a)} × {b}**, what is the **ones** partial product ({sc.fmt_n(a)} × {b % 10})?"
        ans = pu
    elif which == 'tens':
        q_fr = f"Dans la multiplication **{sc.fmt_n(a)} × {b}**, quel est le produit partiel des **dizaines** ({sc.fmt_n(a)} × {b // 10 * 10}) ?"
        q_en = f"In the multiplication **{sc.fmt_n(a)} × {b}**, what is the **tens** partial product ({sc.fmt_n(a)} × {b // 10 * 10})?"
        ans = pt
    else:
        q_fr = f"Les produits partiels de **{sc.fmt_n(a)} × {b}** sont {sc.fmt_n(pu)} et {sc.fmt_n(pt)}. Quel est le produit final ?"
        q_en = f"The partial products of **{sc.fmt_n(a)} × {b}** are {sc.fmt_n(pu)} and {sc.fmt_n(pt)}. What is the final product?"
        ans = a * b
    hint = {
        'units': (f"Multiplie {sc.fmt_n(a)} par le chiffre des unités, {b % 10}.",
                  f"Multiply {sc.fmt_n(a)} by the ones digit, {b % 10}."),
        'tens': (f"Multiplie {sc.fmt_n(a)} par le chiffre des dizaines, {b // 10}, puis place un 0 à droite : le produit des dizaines se termine toujours par 0.",
                 f"Multiply {sc.fmt_n(a)} by the tens digit, {b // 10}, then put a 0 on the right: the tens product always ends in 0."),
        'sum': (f"Le premier produit partiel compte {sc.fmt_n(a)} fois {b % 10}, le second {sc.fmt_n(a)} fois {b // 10 * 10}. "
                f"Comment obtenir {sc.fmt_n(a)} fois {b} ?",
                f"The first partial product counts {sc.fmt_n(a)} {b % 10} times, the second {sc.fmt_n(a)} {b // 10 * 10} times. "
                f"How do you get {sc.fmt_n(a)} {b} times?"),
    }[which]
    A, u, t = sc.fmt_n(a), b % 10, b // 10
    if which == 'units':
        expl_fr = [f'Le chiffre des unités de {b} est {u}.', f'Produit partiel des unités : {A} × {u} = {sc.fmt_n(pu)}']
        expl_en = [f'The ones digit of {b} is {u}.', f'Ones partial product: {A} × {u} = {sc.fmt_n(pu)}']
    elif which == 'tens':
        expl_fr = [f'Le chiffre des dizaines de {b} est {t} : il vaut {t * 10}.', f'{A} × {t} = {sc.fmt_n(a * t)}, décalé d’un rang (un 0 à droite).',
                   f'Produit partiel des dizaines : {A} × {t * 10} = {sc.fmt_n(pt)}']
        expl_en = [f'The tens digit of {b} is {t}: it is worth {t * 10}.', f'{A} × {t} = {sc.fmt_n(a * t)}, shifted one place (a 0 on the right).',
                   f'Tens partial product: {A} × {t * 10} = {sc.fmt_n(pt)}']
    else:
        expl_fr, expl_en = _expl(a, b, 'fr').split('\n'), _expl(a, b, 'en').split('\n')
    return {
        'q_type': 'text_input', 'answer_type': 'integer',
        'prompt_fr': q_fr, 'prompt_en': q_en,
        'hint_fr': hint[0],
        'hint_en': hint[1],
        'show_illustration': False, 'shape_data': [], 'choices': [], 'pairs': [],
        'explanation_en': '\n'.join(expl_en), 'explanation_fr': '\n'.join(expl_fr),
        'correct_answers': [str(ans)],
    }


def _round_lead(n):
    """Round to the leading digit: 1 835 → 2 000, 74 → 70, 826 → 800."""
    p = 10 ** (len(str(n)) - 1)
    return (n + p // 2) // p * p          # a half rounds up (250 → 300); round() would give 200


def _closest_only(key, exact, tagged):
    """Drop distractors at least as close to the exact product as the keyed estimate,
    so "the best estimate" has exactly one defensible answer."""
    gap = abs(key - exact)
    return [t for t in tagged if abs(int(t[0].replace(' ', '').replace(' ', '')) - exact) > gap]


def g6_estimate_product_gen(level='easy'):
    if level == 'easy':
        a, b = random.randint(112, 989), random.randint(12, 99)
    elif level == 'medium':
        a, b = random.randint(1_100, 9_899), random.randint(12, 99)
    else:
        a, b = random.randint(1_100, 9_899), random.randint(112, 989)
    ra, rb = _round_lead(a), _round_lead(b)
    est = ra * rb
    correct = sc.fmt_n(est)
    pa, pb = 10 ** (len(str(a)) - 1), 10 ** (len(str(b)) - 1)
    ta, tb = a // pa * pa, b // pb * pb            # truncated instead of rounded
    tagged = [
        (sc.fmt_n(est * 10), 'magnitude_x10', 'Count the zeros again.', 'Recompte les zéros.'),
        (sc.fmt_n(max(1, est // 10)), 'magnitude_div10', 'Count the zeros again.', 'Recompte les zéros.'),
        (sc.fmt_n(ra + rb), 'added_instead', 'This is an estimate of a sum, not a product.', "C'est une estimation d'une somme, pas d'un produit."),
        (sc.fmt_n(ta * rb), 'truncated', f'{sc.fmt_n(a)} rounds to {sc.fmt_n(ra)}: look at the second digit.', f'{sc.fmt_n(a)} s’arrondit à {sc.fmt_n(ra)} : regarde le deuxième chiffre.'),
        (sc.fmt_n(ra * tb), 'truncated', f'{sc.fmt_n(b)} rounds to {sc.fmt_n(rb)}: look at the second digit.', f'{sc.fmt_n(b)} s’arrondit à {sc.fmt_n(rb)} : regarde le deuxième chiffre.'),
        (sc.fmt_n(est * 100), 'magnitude_x100', 'Count the zeros again.', 'Recompte les zéros.'),
        (sc.fmt_n(ra * rb * 2), 'doubled', 'Multiply the rounded numbers only once.', 'Multiplie les nombres arrondis une seule fois.'),
    ]
    tagged = _closest_only(est, a * b, [t for t in tagged if t[0] != correct])
    return {
        'q_type': 'multiple_choice',
        'prompt_fr': f"Sans calculer exactement, quelle est la meilleure **estimation** de **{sc.fmt_n(a)} × {sc.fmt_n(b)}** ? (arrondis chaque nombre au rang de son premier chiffre)",
        'prompt_en': f"Without calculating exactly, what is the best **estimate** of **{sc.fmt_n(a)} × {sc.fmt_n(b)}**? (round each number to the place value of its leading digit)",
        'hint_fr': f"{sc.fmt_n(a)} ≈ {sc.fmt_n(ra)} et {sc.fmt_n(b)} ≈ {sc.fmt_n(rb)}. Multiplie les chiffres de tête, puis ajoute tous les zéros.",
        'hint_en': f"{sc.fmt_n(a)} ≈ {sc.fmt_n(ra)} and {sc.fmt_n(b)} ≈ {sc.fmt_n(rb)}. Multiply the leading digits, then add all the zeros.",
        'show_illustration': False, 'shape_data': [],
        'choices': _tagged_shuffle_mc(correct, tagged), 'pairs': [],
        'explanation_en': f'{sc.fmt_n(a)} ≈ {sc.fmt_n(ra)}, {sc.fmt_n(b)} ≈ {sc.fmt_n(rb)} → {sc.fmt_n(ra)} × {sc.fmt_n(rb)} = {correct} (exact: {sc.fmt_n(a * b)})',
        'explanation_fr': f'{sc.fmt_n(a)} ≈ {sc.fmt_n(ra)}, {sc.fmt_n(b)} ≈ {sc.fmt_n(rb)} → {sc.fmt_n(ra)} × {sc.fmt_n(rb)} = {correct} (exact : {sc.fmt_n(a * b)})',
        'correct_answers': [correct],
    }


def _compatible(n):
    """A friendly rounding for a mental estimate: 2 significant digits when the number
    starts with 1 or 2 (1 472 → 1 500, 238 → 240), else its leading digit (835 → 800)."""
    if n < 10:
        return n
    lead = int(str(n)[0])
    p = 10 ** (len(str(n)) - (2 if lead <= 2 else 1))
    return (n + p // 2) // p * p


def _compatible_count(c):
    """Counts of periods: small ones and 25 are kept (× 12, × 25 are easy), others go to the ten."""
    return c if c < 15 or c == 25 else (c + 5) // 10 * 10


# Same-story facts that are NOT needed (hard level): {n} is filled with a number.
_RATE_EXTRAS = {
    'A queen bee': [('La ruche abrite {n} abeilles.', 'The hive is home to {n} bees.', 20_000, 60_000)],
    'A factory': [("L'usine emploie {n} personnes.", 'The factory employs {n} people.', 40, 300)],
    'A bakery': [('La boulangerie a {n} employés.', 'The bakery has {n} employees.', 3, 12),
                 ('La boulangerie ouvre à {n} h.', 'The bakery opens at {n} a.m.', 5, 7)],
    'A human heart': [('Le cœur pèse environ {n} g.', 'The heart weighs about {n} g.', 250, 350)],
    'A hummingbird': [('Le colibri pèse environ {n} g.', 'The hummingbird weighs about {n} g.', 3, 6)],
    'A train': [('Le train a {n} wagons.', 'The train has {n} cars.', 6, 14)],
    'A print shop': [("L'imprimerie a {n} employés.", 'The print shop has {n} employees.', 5, 30)],
    'A farm': [('La ferme compte {n} pommiers.', 'The farm has {n} apple trees.', 300, 900)],
    'A cinema': [('Le cinéma a {n} salles.', 'The cinema has {n} screens.', 4, 12)],
    'A bee': [('La ruche est à {n} m des fleurs.', 'The hive is {n} m from the flowers.', 200, 900)],
}


def _by_place(a, c):
    """a × c (c < 10) split by place value: 1 291 × 7 = 7 000 + 1 400 + 630 + 7 = 9 037."""
    s, parts = str(a), []
    for k, ch in enumerate(s):
        if ch != '0':
            parts.append(int(ch) * 10 ** (len(s) - 1 - k))
    if len(parts) == 1:
        return f'{sc.fmt_n(a)} × {c} = {sc.fmt_n(a * c)}'
    return (f'{sc.fmt_n(a)} × {c} = ' + ' + '.join(f'{sc.fmt_n(p)} × {c}' for p in parts)
            + ' = ' + ' + '.join(sc.fmt_n(p * c) for p in parts) + f' = {sc.fmt_n(a * c)}')


def g6_rate_problem_gen(level='easy'):
    subj_fr, subj_en, v_fr, v_en, th_fr, th_en, pkey, lo, hi = random.choice(sc.RATES)
    rate = random.randint(lo, hi)
    n, per_fr, per_en, count = random.choice(sc.PERIODS[pkey])
    unit_fr = {'day': 'par jour', 'minute': 'par minute', 'second': 'par seconde', 'hour': "par heure", 'trip': 'par sortie'}[pkey]
    unit_en = {'day': 'per day', 'minute': 'per minute', 'second': 'per second', 'hour': 'per hour', 'trip': 'per trip'}[pkey]
    exact = rate * count
    story_fr = f"{subj_fr} {v_fr} **{sc.fmt_n(rate)} {th_fr}** {unit_fr}."
    story_en = f"{subj_en} {v_en} **{sc.fmt_n(rate)} {th_en}** {unit_en}."
    ask_estimate = level == 'easy' or (level == 'medium' and random.random() < 0.3)
    ra, rc = _compatible(rate), _compatible_count(count)
    # "combien de œufs" → "combien d'œufs"
    de_th = ("d’" if th_fr[:1].lower() in 'aeiouyhéèêàâîôûœ' else 'de ') + th_fr
    unit_pl_fr = {'day': 'jours', 'minute': 'minutes', 'second': 'secondes', 'hour': 'heures', 'trip': 'sorties'}[pkey]
    unit_pl_en = {'day': 'days', 'minute': 'minutes', 'second': 'seconds', 'hour': 'hours', 'trip': 'trips'}[pkey]
    nb_units_fr = ('d’' if unit_pl_fr[0] in 'aeiouyh' else 'de ') + unit_pl_fr      # « nombre d’heures »
    # A conversion is needed only when the duration is not already in the rate's unit
    # ("3 semaines" → 21 jours, but "30 jours" is already 30 days).
    converts = per_fr != f'{count} {unit_pl_fr}'
    conv_fr = f'{per_fr} = {count} {unit_pl_fr}' if converts else ''
    conv_en = f'{per_en} = {count} {unit_pl_en}' if converts else ''
    if ask_estimate:
        est = ra * rc
        # Choices at other orders of magnitude: any sensible rounding of the factors
        # lands on the key, never on a neighbouring choice.
        tagged = [(sc.fmt_n(est * 10), 'magnitude_x10', 'Count the zeros again.', 'Recompte les zéros.'),
                  (sc.fmt_n(max(1, est // 10)), 'magnitude_div10', 'Count the zeros again.', 'Recompte les zéros.'),
                  (sc.fmt_n(est * 100), 'magnitude_x100', 'Count the zeros again.', 'Recompte les zéros.'),
                  (sc.fmt_n(ra + rc), 'added_instead', 'It is a product, not a sum.', "C'est un produit, pas une somme."),
                  (sc.fmt_n(ra), 'forgot_duration', f'Multiply by the number of {unit_pl_en}.', f'Multiplie par le nombre {nb_units_fr}.'),
                  (sc.fmt_n(max(1, est // 100)), 'magnitude_div100', 'Count the zeros again.', 'Recompte les zéros.')]
        tagged = [t for t in tagged if not (est / 3 < int(''.join(ch for ch in t[0] if ch.isdigit())) < est * 3)]
        # The keyed estimate must be the closest choice to the exact answer.
        tagged = _closest_only(est, exact, [t for t in tagged if t[0] != sc.fmt_n(est)])
        lead_fr = f"{conv_fr}. " if converts else ''
        lead_en = f"{conv_en}. " if converts else ''
        return {
            'q_type': 'multiple_choice',
            'prompt_fr': f"{story_fr} Environ combien {de_th} en **{per_fr}** ? Choisis la meilleure estimation.",
            'prompt_en': f"{story_en} About how many {th_en} in **{per_en}**? Choose the best estimate.",
            'hint_fr': f"{lead_fr}Remplace {sc.fmt_n(rate)} par un nombre proche facile à multiplier, puis multiplie par le nombre {nb_units_fr}.",
            'hint_en': f"{lead_en}Replace {sc.fmt_n(rate)} by a nearby number that is easy to multiply, then multiply by the number of {unit_pl_en}.",
            'show_illustration': False, 'shape_data': [],
            'choices': _tagged_shuffle_mc(sc.fmt_n(est), tagged), 'pairs': [],
            'explanation_en': '\n'.join(([conv_en] if converts else []) + [
                f'{sc.fmt_n(rate)} ≈ {sc.fmt_n(ra)}' + (f' and {count} ≈ {rc}' if rc != count else ''),
                f'{sc.fmt_n(ra)} × {rc} = {sc.fmt_n(est)}',
                f'Check (exact: {sc.fmt_n(exact)}): the estimate is close.',
                f'The best estimate is {sc.fmt_n(est)}.']),
            'explanation_fr': '\n'.join(([conv_fr] if converts else []) + [
                f'{sc.fmt_n(rate)} ≈ {sc.fmt_n(ra)}' + (f' et {count} ≈ {rc}' if rc != count else ''),
                f'{sc.fmt_n(ra)} × {rc} = {sc.fmt_n(est)}',
                f'Vérification (exact : {sc.fmt_n(exact)}) : l’estimation est proche.',
                f'La meilleure estimation est {sc.fmt_n(est)}.']),
            'correct_answers': [sc.fmt_n(est)],
        }
    extra_fr = extra_en = ''
    if level == 'hard':
        # Deliberate unneeded fact: the hard level trains picking the useful data.
        d_fr, d_en, dlo, dhi = random.choice(_RATE_EXTRAS[subj_en])
        dn = random.randint(dlo, dhi)
        extra_fr = ' ' + d_fr.format(n=sc.fmt_n(dn))
        extra_en = ' ' + d_en.format(n=sc.fmt_n(dn))
    first_fr = f"Convertis d'abord la durée ({conv_fr}), puis estime" if converts else 'Estime'
    first_en = f"Convert the duration first ({conv_en}), then estimate" if converts else 'Estimate'
    head_fr = f'{conv_fr}. ' if converts else ''
    head_en = f'{conv_en}. ' if converts else ''
    # Always the estimate, then the steps of the exact product (by place value when × 1 digit).
    est_fr = f'Estimation : {sc.fmt_n(ra)} × {rc} = {sc.fmt_n(ra * rc)}.'
    est_en = f'Estimate: {sc.fmt_n(ra)} × {rc} = {sc.fmt_n(ra * rc)}.'
    if count >= 10:
        expl_fr = f'{head_fr}{est_fr}\n' + _expl(rate, count, 'fr')
        expl_en = f'{head_en}{est_en}\n' + _expl(rate, count, 'en')
    else:
        expl_fr = f'{head_fr}{est_fr}\n{_by_place(rate, count)}'
        expl_en = f'{head_en}{est_en}\n{_by_place(rate, count)}'
    if level == 'hard':
        expl_fr = f'« {extra_fr[1:]} » ne sert pas : on utilise {sc.fmt_n(rate)} {th_fr} {unit_fr} et la durée.\n' + expl_fr
        expl_en = f'“{extra_en[1:]}” is not needed: use {sc.fmt_n(rate)} {th_en} {unit_en} and the duration.\n' + expl_en
    expl_fr += f'\nRéponse : {sc.fmt_n(exact)} {th_fr}'
    expl_en += f'\nAnswer: {sc.fmt_n(exact)} {th_en}'
    if level == 'hard':
        # Open questions: the child picks the useful data and builds the calculation (no
        # conversion given, no « calcule a × n », no « one fact is not needed »).
        ask_conv_fr = f' Combien {nb_units_fr} y a-t-il dans {per_fr} ?' if converts else ''
        ask_conv_en = f' How many {unit_pl_en} are there in {per_en}?' if converts else ''
        hint_fr = (f'Quelle donnée dit combien {de_th} il y a {unit_fr} ?{ask_conv_fr} '
                   'Toutes les données sont-elles utiles ? Estime le résultat avant de calculer.')
        hint_en = (f'Which fact tells how many {th_en} there are {unit_en}?{ask_conv_en} '
                   'Are all the facts useful? Estimate the result before you calculate.')
    else:
        hint_fr = f"{first_fr} le résultat, puis calcule {sc.fmt_n(rate)} × {count}."
        hint_en = f"{first_en} the result, then compute {sc.fmt_n(rate)} × {count}."
    return {
        'q_type': 'text_input', 'answer_type': 'integer',
        'prompt_fr': f"{story_fr}{extra_fr} Combien {de_th} en **{per_fr}** exactement ?",
        'prompt_en': f"{story_en}{extra_en} Exactly how many {th_en} in **{per_en}**?",
        'hint_fr': hint_fr,
        'hint_en': hint_en,
        'show_illustration': False, 'shape_data': [], 'choices': [], 'pairs': [],
        'explanation_en': expl_en,
        'explanation_fr': expl_fr,
        'correct_answers': [str(exact)],
    }
