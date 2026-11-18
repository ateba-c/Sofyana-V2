import random
from fractions import Fraction
from .base import _frac_str, _gcd, _shuffle_mc, _tagged_shuffle_mc

# ── level denominator pools ───────────────────────────────────────────────────

_EASY_DENS   = [2, 3, 4, 5, 6]
_MEDIUM_DENS = [2, 3, 4, 5, 6, 8, 10]
_HARD_DENS   = [3, 4, 5, 6, 7, 8, 9, 10, 12]

_DENS = {
    'easy':   _EASY_DENS,
    'medium': _MEDIUM_DENS,
    'hard':   _HARD_DENS,
}


def _rand_frac(dens, same_den=None, max_num=None):
    """Return (n, d) for a positive proper fraction."""
    d = same_den if same_den else random.choice(dens)
    max_n = max_num or (d - 1)
    n = random.randint(1, max(1, max_n))
    return n, d


def _frac_shape(n1, d1, op, n2, d2):
    return [{
        'type': 'fraction_expr',
        'op1': {'num': n1, 'den': d1},
        'operator': op,
        'op2': {'num': n2, 'den': d2},
        'result': {'num': '?', 'den': '?'},
        'format': 'operation',
    }]


def _build_two_fracs(level):
    """Return two Fraction objects (f1, f2) appropriate for the level."""
    dens = _DENS.get(level, _DENS['medium'])
    if level == 'easy':
        d = random.choice(dens)
        n1 = random.randint(1, d - 1)
        n2 = random.randint(1, d - 1)
        return Fraction(n1, d), Fraction(n2, d)
    else:
        d1 = random.choice(dens)
        d2 = random.choice(dens)
        n1 = random.randint(1, d1 - 1)
        n2 = random.randint(1, d2 - 1)
        return Fraction(n1, d1), Fraction(n2, d2)


def _fs(f):
    """Simplest form of a Fraction as a label: 3/4, 2, 5/4."""
    return _frac_str(f.numerator, f.denominator)


def _frac_cands(key, cands, n=4, den=None):
    """Fraction distractors with distinct positive values, never equal to the key; neighbours fill the gaps."""
    out, seen = [], {key}
    for c in cands:
        v = c[0]
        if v is None or v <= 0 or v in seen:
            continue
        seen.add(v)
        out.append((_fs(v),) + tuple(c[1:]))
        if len(out) == n:
            return out
    # last resort: neighbouring fractions on the answer's denominator (a counting slip, never "38")
    d = den or (key.denominator if key.denominator > 1 else 4)
    for dn in (1, -1, 2, -2, 3, 4):
        v = key + Fraction(dn, d)
        if v > 0 and v not in seen:
            seen.add(v)
            out.append((_fs(v), 'off_by_one', 'Very close: count the parts again.', 'Très proche : recompte les parts.'))
            if len(out) == n:
                break
    return out


# Denominators that are multiples of each other (primary: one denominator is a multiple of the other)
_RELATED = {
    'medium': [(2, 4), (2, 6), (2, 8), (3, 6), (4, 8), (5, 10), (2, 10), (3, 9)],
    'hard':   [(2, 4), (2, 8), (4, 8), (3, 6), (3, 9), (3, 12), (4, 12), (6, 12), (2, 12), (5, 10), (2, 10), (4, 16)],
}


def _addsub_fracs(level, subtract=False):
    """(n1, d1, n2, d2) as written (never auto-reduced); for subtraction n1/d1 > n2/d2."""
    while True:
        if level == 'easy':
            d1 = d2 = random.choice([3, 4, 5, 6, 8, 10])
            n1, n2 = random.randint(1, d1 - 1), random.randint(1, d1 - 1)
            if not subtract and n1 + n2 > d1:           # easy sums stay ≤ 1
                continue
        else:
            d1, d2 = random.choice(_RELATED.get(level, _RELATED['medium']))
            if random.random() < 0.5:
                d1, d2 = d2, d1
            n1 = random.choice([n for n in range(1, d1) if _gcd(n, d1) == 1])
            n2 = random.choice([n for n in range(1, d2) if _gcd(n, d2) == 1])
        if subtract:
            if Fraction(n1, d1) == Fraction(n2, d2):
                continue
            if Fraction(n1, d1) < Fraction(n2, d2):
                n1, d1, n2, d2 = n2, d2, n1, d1
        return n1, d1, n2, d2


def _common_den_steps(n1, d1, n2, d2, sign):
    """(fr, en, N1, N2, L): convert both fractions to the larger denominator, with the factor."""
    L = max(d1, d2)
    if d1 == d2:
        return ([f'Les deux fractions ont déjà le même dénominateur ({d1}).'],
                [f'Both fractions already have the same denominator ({d1}).'], n1, n2, L)
    small = min(d1, d2)
    k = L // small
    fr = [f'{L} est un multiple de {small} ({small} × {k} = {L}) : le dénominateur commun est {L}.']
    en = [f'{L} is a multiple of {small} ({small} × {k} = {L}): the common denominator is {L}.']
    N1, N2 = n1 * L // d1, n2 * L // d2
    for n, d, N in ((n1, d1, N1), (n2, d2, N2)):
        if d != L:
            fr.append(f'Multiplie le numérateur et le dénominateur de {n}/{d} par {k} : {n}/{d} = ({n} × {k})/({d} × {k}) = {N}/{L}.')
            en.append(f'Multiply the numerator and the denominator of {n}/{d} by {k}: {n}/{d} = ({n} × {k})/({d} × {k}) = {N}/{L}.')
    return fr, en, N1, N2, L


def _simplify_steps(num, den):
    f = Fraction(num, den)
    fr, en = [], []
    if f.denominator != den:
        g = den // f.denominator
        if f.denominator == 1:
            fr.append(f'Simplifie : {num}/{den} = {f.numerator}.')
            en.append(f'Simplify: {num}/{den} = {f.numerator}.')
        else:
            fr.append(f'Simplifie en divisant par {g} : {num}/{den} = {_fs(f)}.')
            en.append(f'Simplify by dividing by {g}: {num}/{den} = {_fs(f)}.')
    if f.denominator > 1 and f > 1:
        w = f.numerator // f.denominator
        rest = Fraction(f.numerator - w * f.denominator, f.denominator)
        fr.append(f'{_fs(f)} = {w} et {_fs(rest)} (c’est plus qu’un entier).')
        en.append(f'{_fs(f)} = {w} and {_fs(rest)} (more than one whole).')
    return fr, en


def fraction_add_gen(level='medium'):
    n1, d1, n2, d2 = _addsub_fracs(level)
    f1, f2 = Fraction(n1, d1), Fraction(n2, d2)
    result = f1 + f2
    rs = _fs(result)
    a_s, b_s = f'{n1}/{d1}', f'{n2}/{d2}'
    cv_fr, cv_en, N1, N2, L = _common_den_steps(n1, d1, n2, d2, '+')
    cands = [
        (Fraction(n1 + n2, d1 + d2), 'add_across', "Don't add the denominators! The parts keep their size: add only the numerators.",
         "N'additionne pas les dénominateurs ! La taille des parts ne change pas : additionne seulement les numérateurs."),
    ]
    if d1 != d2:
        cands += [
            (Fraction(n1 + n2, L), 'forgot_convert',
             f'You kept the denominator {L} but did not change the numerator of the other fraction.',
             f'Tu as gardé le dénominateur {L}, mais tu n’as pas changé le numérateur de l’autre fraction.'),
            (Fraction(N1 + N2, min(d1, d2)), 'denominator_confusion',
             f'You rewrote the fractions over {L}, then wrote the denominator {min(d1, d2)}.',
             f'Tu as écrit les fractions sur {L}, puis tu as mis le dénominateur {min(d1, d2)}.'),
            (Fraction(n1 + n2, d1 * d2), 'denominator_confusion',
             'You multiplied the denominators but did not convert the numerators.',
             'Tu as multiplié les dénominateurs sans transformer les numérateurs.'),
        ]
    else:
        cands += [
            (Fraction(n1 + n2, d1 * d1), 'denominator_confusion',
             'You multiplied the denominators: the parts keep their size, keep the denominator.',
             'Tu as multiplié les dénominateurs : la taille des parts ne change pas, garde le dénominateur.'),
            (Fraction(abs(n1 - n2), d1) if n1 != n2 else None, 'wrong_operation',
             'You subtracted instead of adding!', 'Tu as soustrait au lieu d’additionner !'),
        ]
    cands.append((abs(f1 - f2) if f1 != f2 else None, 'wrong_operation', 'You subtracted instead of adding!',
                  'Tu as soustrait au lieu d’additionner !'))
    S = N1 + N2
    add_fr = f'Additionne les numérateurs et garde le dénominateur : {N1}/{L} + {N2}/{L} = {S}/{L}.'
    add_en = f'Add the numerators and keep the denominator: {N1}/{L} + {N2}/{L} = {S}/{L}.'
    answers = [rs]
    last_fr = f'Réponse : {a_s} + {b_s} = {rs}'
    last_en = f'Answer: {a_s} + {b_s} = {rs}'
    if level == 'easy':
        # Same denominator: the hint leads to S/L (6/8), so that is the key; the
        # simplified form is accepted too.  Distractors are written the way the
        # mistake is made (4/8 + 2/8 → 6/16), never auto-reduced.
        key = f'{S}/{L}'
        raw = [(f'{n1 + n2}/{d1 + d2}', 'add_across',
                "Don't add the denominators! The parts keep their size: add only the numerators.",
                "N'additionne pas les dénominateurs ! La taille des parts ne change pas : additionne seulement les numérateurs."),
               (f'{n1 + n2}/{d1 * d1}', 'denominator_confusion',
                'You multiplied the denominators: the parts keep their size, keep the denominator.',
                'Tu as multiplié les dénominateurs : la taille des parts ne change pas, garde le dénominateur.'),
               (f'{abs(n1 - n2)}/{d1}' if n1 != n2 else None, 'wrong_operation',
                'You subtracted instead of adding!', 'Tu as soustrait au lieu d’additionner !'),
               (f'{n1 * n2}/{d1}', 'wrong_operation', 'You multiplied the numerators instead of adding them.',
                'Tu as multiplié les numérateurs au lieu de les additionner.')]
        for dn in (1, -1, 2):
            if S + dn > 0:
                raw.append((f'{S + dn}/{L}', 'off_by_one', 'Very close: count the parts again.',
                            'Très proche : recompte les parts.'))
        seen, picked = {result}, []
        for c in raw:
            if c[0] is None:
                continue
            v = Fraction(c[0])
            if v > 0 and v not in seen:
                seen.add(v)
                picked.append(c)
            if len(picked) == 4:
                break
        choices = _tagged_shuffle_mc(key, picked)
        simp_fr, simp_en = [], []
        if key != rs:
            answers = [key, rs]
            if result.denominator == 1:
                simp_fr = [f'{S}/{L}, c’est {L} parts sur {L} : un entier, donc {S}/{L} = {rs}.']
                simp_en = [f'{S}/{L} is {L} parts out of {L}: one whole, so {S}/{L} = {rs}.']
            else:
                g = L // result.denominator
                simp_fr = [f'On peut simplifier : {S} et {L} se divisent par {g}, donc {S}/{L} = {rs}.']
                simp_en = [f'You can simplify: {S} and {L} are both divisible by {g}, so {S}/{L} = {rs}.']
            last_fr = f'Réponse : {a_s} + {b_s} = {key} = {rs}'
            last_en = f'Answer: {a_s} + {b_s} = {key} = {rs}'
    else:
        choices = _tagged_shuffle_mc(rs, _frac_cands(result, cands, den=L))
        simp_fr, simp_en = _simplify_steps(S, L)
    return {
        'q_type':         'multiple_choice',
        'prompt_en':      f'Calculate: {a_s} + {b_s}',
        'prompt_fr':      f'Calcule : {a_s} + {b_s}',
        'hint_en':        ('The parts are the same size: add the numerators.' if d1 == d2 else
                           'Is one denominator a multiple of the other? Rewrite the fractions with the same denominator first.'),
        'hint_fr':        ('Les parts ont la même taille : additionne les numérateurs.' if d1 == d2 else
                           'Un des dénominateurs est-il un multiple de l’autre ? Écris d’abord les fractions avec le même dénominateur.'),
        'shape_data':     _frac_shape(n1, d1, '+', n2, d2),
        'choices':        choices,
        'correct_answers': answers,
        'time_limit':     45,
        'points':         2,
        'explanation_en': '\n'.join(cv_en + [add_en] + simp_en + [last_en]),
        'explanation_fr': '\n'.join(cv_fr + [add_fr] + simp_fr + [last_fr]),
    }


def fraction_subtract_gen(level='medium'):
    n1, d1, n2, d2 = _addsub_fracs(level, subtract=True)
    f1, f2 = Fraction(n1, d1), Fraction(n2, d2)
    result = f1 - f2
    rs = _fs(result)
    a_s, b_s = f'{n1}/{d1}', f'{n2}/{d2}'
    cv_fr, cv_en, N1, N2, L = _common_den_steps(n1, d1, n2, d2, '−')
    cands = []
    if d1 != d2:
        cands += [
            (Fraction(n1 - n2, L) if n1 > n2 else None, 'forgot_convert',
             f'You kept the denominator {L} but did not change the numerator of the other fraction.',
             f'Tu as gardé le dénominateur {L}, mais tu n’as pas changé le numérateur de l’autre fraction.'),
            (Fraction(n1 - n2, d1 - d2) if n1 > n2 and d1 > d2 else None, 'subtract_across',
             "Don't subtract the denominators! Rewrite both fractions with the same denominator first.",
             "Ne soustrais pas les dénominateurs ! Écris d'abord les deux fractions avec le même dénominateur."),
            (Fraction(N1 - N2, min(d1, d2)), 'denominator_confusion',
             f'You rewrote the fractions over {L}, then wrote the denominator {min(d1, d2)}.',
             f'Tu as écrit les fractions sur {L}, puis tu as mis le dénominateur {min(d1, d2)}.'),
        ]
    cands += [
        (Fraction(n1 - n2, d1 + d2) if n1 > n2 else None, 'add_across',
         "Don't add the denominators! The parts keep their size.",
         "N'additionne pas les dénominateurs ! La taille des parts ne change pas."),
        (f1 + f2, 'wrong_operation', 'You added instead of subtracting!', 'Tu as additionné au lieu de soustraire !'),
        (Fraction(result.denominator, result.numerator) if result.numerator > 1 else None, 'inverted',
         'You swapped the numerator and the denominator.', 'Tu as inversé le numérateur et le dénominateur.'),
    ]
    if d1 == d2:
        cands.insert(0, (Fraction(n1 - n2, 2 * d1) if n1 > n2 else None, 'add_across',
                         "Keep the denominator: the parts keep their size.",
                         'Garde le dénominateur : la taille des parts ne change pas.'))
    choices = _tagged_shuffle_mc(rs, _frac_cands(result, cands, den=L))
    D = N1 - N2
    sub_fr = f'Soustrais les numérateurs et garde le dénominateur : {N1}/{L} − {N2}/{L} = {D}/{L}.'
    sub_en = f'Subtract the numerators and keep the denominator: {N1}/{L} − {N2}/{L} = {D}/{L}.'
    simp_fr, simp_en = _simplify_steps(D, L)
    return {
        'q_type':         'multiple_choice',
        'prompt_en':      f'Calculate: {a_s} − {b_s}',
        'prompt_fr':      f'Calcule : {a_s} − {b_s}',
        'hint_en':        ('The parts are the same size: subtract the numerators.' if d1 == d2 else
                           'Is one denominator a multiple of the other? Rewrite the fractions with the same denominator first.'),
        'hint_fr':        ('Les parts ont la même taille : soustrais les numérateurs.' if d1 == d2 else
                           'Un des dénominateurs est-il un multiple de l’autre ? Écris d’abord les fractions avec le même dénominateur.'),
        'shape_data':     _frac_shape(n1, d1, '−', n2, d2),
        'choices':        choices,
        'correct_answers': [rs],
        'time_limit':     45,
        'points':         2,
        'explanation_en': '\n'.join(cv_en + [sub_en] + simp_en + [f'Answer: {a_s} − {b_s} = {rs}']),
        'explanation_fr': '\n'.join(cv_fr + [sub_fr] + simp_fr + [f'Réponse : {a_s} − {b_s} = {rs}']),
    }


def fraction_multiply_gen(level='medium'):
    f1, f2 = _build_two_fracs(level)
    result = f1 * f2
    rs = _fs(result)
    n1, d1 = f1.numerator, f1.denominator
    n2, d2 = f2.numerator, f2.denominator
    cands = [
        (Fraction(n1 + n2, d1 + d2), 'add_across',
         "For multiplication, multiply tops and bottoms — don't add!",
         "Pour la multiplication, multiplie numérateur et dénominateur — ne les additionne pas !"),
        (Fraction(n1 + n2, d1 * d2), 'numerator_confusion',
         "You added the numerators but should have multiplied them.",
         "Tu as additionné les numérateurs, mais tu aurais dû les multiplier."),
        (Fraction(n1 * n2, d1 + d2), 'denominator_confusion',
         "You added the denominators — multiply them instead!",
         "Tu as additionné les dénominateurs — multiplie-les !"),
        (Fraction(n1 * d2, d1 * n2), 'forgot_flip',
         "That's the division result — don't flip for multiplication!",
         "C'est le résultat de la division — ne retourne pas pour la multiplication !"),
        (Fraction(n1 * n2, max(d1, d2)), 'denominator_confusion',
         'You multiplied the numerators but kept only one denominator: multiply the denominators too.',
         'Tu as multiplié les numérateurs, mais tu as gardé un seul dénominateur : multiplie aussi les dénominateurs.'),
        (f1 + f2, 'wrong_operation', 'You added the fractions instead of multiplying them.',
         'Tu as additionné les fractions au lieu de les multiplier.'),
    ]
    choices = _tagged_shuffle_mc(rs, _frac_cands(result, cands))
    a_s = _frac_str(n1, d1)
    b_s = _frac_str(n2, d2)
    P, Q = n1 * n2, d1 * d2
    g = _gcd(P, Q)
    if g > 1:
        simp_fr = f'Étape 3 : {P} et {Q} se divisent tous les deux par {g} : {P}/{Q} = ({P} ÷ {g})/({Q} ÷ {g}) = {rs}.'
        simp_en = f'Step 3: {P} and {Q} are both divisible by {g}: {P}/{Q} = ({P} ÷ {g})/({Q} ÷ {g}) = {rs}.'
    else:
        simp_fr = f'Étape 3 : {P} et {Q} n’ont pas de diviseur commun autre que 1 : {P}/{Q} est déjà simplifiée.'
        simp_en = f'Step 3: {P} and {Q} have no common factor other than 1: {P}/{Q} is already in simplest form.'
    # The choices show the product in simplest form only (5/9, never 10/18): when the product
    # reduces, the prompt and the hint say so. Typed levels accept any equivalent fraction.
    if g > 1:
        ask_en, ask_fr = 'Calculate and simplify', 'Calcule et simplifie'
        hint_en = 'Multiply numerators together and denominators together, then simplify the fraction.'
        hint_fr = 'Multiplie les numérateurs entre eux et les dénominateurs entre eux, puis simplifie la fraction.'
    else:
        ask_en, ask_fr = 'Calculate', 'Calcule'
        hint_en = 'Multiply numerators together and denominators together.'
        hint_fr = 'Multiplie les numérateurs entre eux et les dénominateurs entre eux.'
    return {
        'q_type':         'multiple_choice',
        'prompt_en':      f'{ask_en}: {a_s} × {b_s}',
        'prompt_fr':      f'{ask_fr} : {a_s} × {b_s}',
        'hint_en':        hint_en,
        'hint_fr':        hint_fr,
        'shape_data':     _frac_shape(n1, d1, '×', n2, d2),
        'choices':        choices,
        'correct_answers': [rs],
        'time_limit':     45,
        'points':         2,
        'explanation_en': (
            f'Step 1: Multiply the numerators: {n1} × {n2} = {n1 * n2}.\n'
            f'Step 2: Multiply the denominators: {d1} × {d2} = {d1 * d2}.\n'
            f'{simp_en}\n'
            f'Answer: {a_s} × {b_s} = {rs}'
        ),
        'explanation_fr': (
            f'Étape 1 : Multiplie les numérateurs : {n1} × {n2} = {n1 * n2}.\n'
            f'Étape 2 : Multiplie les dénominateurs : {d1} × {d2} = {d1 * d2}.\n'
            f'{simp_fr}\n'
            f'Réponse : {a_s} × {b_s} = {rs}'
        ),
    }


def fraction_divide_gen(level='medium'):
    """
    Division with fractions, limited to what the Québec primary program covers:
      · a whole number ÷ a unit fraction  (3 ÷ 1/4: how many quarters in 3 wholes?)
      · a fraction ÷ a whole number       (2/3 ÷ 4: share 2/3 into 4 equal parts)
    Fraction ÷ fraction (« multiply by the reciprocal ») is secondary-school work and is not asked.
    """
    if level == 'easy':
        kind = 'whole_by_unit'
        w, d = random.randint(2, 5), random.randint(2, 5)
    elif level == 'medium':
        kind = random.choice(['whole_by_unit', 'unit_by_whole'])
        w, d = random.randint(2, 6), random.randint(2, 8)
    else:
        kind = random.choice(['whole_by_unit', 'frac_by_whole', 'frac_by_whole'])
        w, d = random.randint(3, 9), random.choice([3, 4, 5, 6, 8, 10])

    if kind == 'whole_by_unit':
        result = Fraction(w * d)
        a_s, b_s = str(w), f'1/{d}'
        shape = [{'type': 'fraction_expr', 'op1': str(w), 'operator': '÷', 'op2': {'num': 1, 'den': d},
                  'result': '?', 'format': 'operation'}]
        cands = [
            (Fraction(w, d), 'wrong_operation', f'You multiplied {w} by 1/{d}: dividing by 1/{d} asks how many 1/{d} fit in {w}.',
             f'Tu as multiplié {w} par 1/{d} : diviser par 1/{d}, c’est chercher combien de 1/{d} il y a dans {w}.'),
            (Fraction(d), 'one_whole_only', f'{d} is the number of 1/{d} in ONE whole; there are {w} wholes.',
             f'{d}, c’est le nombre de 1/{d} dans UN entier ; il y a {w} entiers.'),
            (Fraction(w + d), 'wrong_operation', 'You added the numbers instead of counting the parts.',
             'Tu as additionné les nombres au lieu de compter les parts.'),
            (Fraction(1, w * d), 'inverted', 'You inverted the answer: the result is a number of parts.',
             'Tu as inversé la réponse : le résultat est un nombre de parts.'),
            (Fraction(w * d + d), 'count_error', 'You counted one whole too many.', 'Tu as compté un entier de trop.'),
        ]
        hint_fr = f'Combien de fois 1/{d} entre-t-il dans 1 entier ? Et dans {w} entiers ?'
        hint_en = f'How many times does 1/{d} fit into 1 whole? And into {w} wholes?'
        steps_fr = [f'Diviser {w} par 1/{d}, c’est chercher combien de 1/{d} il y a dans {w}.',
                    f'Dans 1 entier, il y a {d} fois 1/{d}.',
                    f'Dans {w} entiers, il y en a {w} × {d} = {w * d}.']
        steps_en = [f'Dividing {w} by 1/{d} asks how many 1/{d} there are in {w}.',
                    f'There are {d} of 1/{d} in 1 whole.',
                    f'In {w} wholes there are {w} × {d} = {w * d}.']
    else:
        if kind == 'unit_by_whole':
            n = 1
        else:
            n = random.choice([k for k in range(2, d) if _gcd(k, d) == 1] or [1])
            w = random.randint(2, 5)
        f = Fraction(n, d)
        result = f / w
        a_s, b_s = f'{n}/{d}', str(w)
        shape = [{'type': 'fraction_expr', 'op1': {'num': n, 'den': d}, 'operator': '÷', 'op2': str(w),
                  'result': {'num': '?', 'den': '?'}, 'format': 'operation'}]
        cands = [
            (f * w, 'wrong_operation', f'You multiplied by {w} instead of dividing: sharing makes each part smaller.',
             f'Tu as multiplié par {w} au lieu de diviser : partager donne des parts plus petites.'),
            (Fraction(d * w, n), 'inverted', 'You inverted the answer.', 'Tu as inversé la réponse.'),
            (Fraction(n, d + w), 'denominator_confusion', f'You added {w} to the denominator; to share in {w}, multiply it by {w}.',
             f'Tu as ajouté {w} au dénominateur ; pour partager en {w}, multiplie-le par {w}.'),
            (f, 'forgot_divide', 'You did not share the fraction.', 'Tu n’as pas partagé la fraction.'),
            (Fraction(n * w, d * w + 1), 'calculation', 'Check the denominator again.', 'Revérifie le dénominateur.'),
        ]
        hint_fr = f'Partage {a_s} en {w} parts égales : chaque part est-elle plus grande ou plus petite que {a_s} ?'
        hint_en = f'Share {a_s} into {w} equal parts: is each part bigger or smaller than {a_s}?'
        steps_fr = [f'Diviser {a_s} par {w}, c’est partager {a_s} en {w} parts égales.',
                    f'Chaque 1/{d} est coupé en {w} parts égales : l’entier est maintenant coupé en '
                    f'{d} × {w} = {d * w} parts égales, donc 1/{d} ÷ {w} = 1/{d * w}.',
                    f'{a_s}, c’est {n} fois 1/{d}, donc {n} fois 1/{d * w} : {a_s} ÷ {w} = {n}/{d * w}.']
        steps_en = [f'Dividing {a_s} by {w} means sharing {a_s} into {w} equal parts.',
                    f'Each 1/{d} is cut into {w} equal parts: the whole is now cut into '
                    f'{d} × {w} = {d * w} equal parts, so 1/{d} ÷ {w} = 1/{d * w}.',
                    f'{a_s} is {n} times 1/{d}, so {n} times 1/{d * w}: {a_s} ÷ {w} = {n}/{d * w}.']
        if n == 1:
            steps_fr = steps_fr[:2]
            steps_en = steps_en[:2]
        simp_fr, simp_en = _simplify_steps(n, d * w)
        steps_fr += simp_fr
        steps_en += simp_en

    rs = _fs(result)
    choices = _tagged_shuffle_mc(rs, _frac_cands(result, cands))
    extra = {}
    if level != 'easy' and result.denominator == 1:
        # Typed levels: the answer is a whole number, so the field must ask for one
        # (typed_above_easy would otherwise show « Écris la fraction avec / »).
        extra = {'q_type': 'text_input', 'answer_type': 'integer', 'choices': []}
    return {
        'q_type':         'multiple_choice',
        'prompt_en':      f'Calculate: {a_s} ÷ {b_s}',
        'prompt_fr':      f'Calcule : {a_s} ÷ {b_s}',
        'hint_en':        hint_en,
        'hint_fr':        hint_fr,
        'shape_data':     shape,
        'choices':        choices,
        'correct_answers': [rs],
        'time_limit':     60,
        'points':         3,
        'explanation_en': '\n'.join(steps_en + [f'Answer: {a_s} ÷ {b_s} = {rs}']),
        'explanation_fr': '\n'.join(steps_fr + [f'Réponse : {a_s} ÷ {b_s} = {rs}']),
        **extra,
    }


# ── fraction_shape_gen ────────────────────────────────────────────────────────

def fraction_shape_gen(level='medium'):
    """
    QCM + SVG -- given a fraction bar or circle with some parts coloured,
    identify the fraction shown.

    Difficulty controls denominator range and distractor closeness:
      easy   -> denominator 2-4, clear shape
      medium -> denominator 3-6
      hard   -> denominator 4-8
    """
    import random
    from quiz.generators.base import _tagged_shuffle_mc, _frac_str

    if level == 'easy':
        denominator = random.randint(2, 4)
    elif level == 'medium':
        denominator = random.randint(3, 6)
    else:
        denominator = random.randint(4, 8)

    numerator = random.randint(1, denominator)
    shape_kind = random.choice(['fraction_bar', 'fraction_circle'])
    correct = _frac_str(numerator, denominator)

    # Distractors
    def _d(n, d):
        if d < 1 or n < 0 or n > d:
            return None
        return _frac_str(n, d)

    candidates = []
    # Invert numerator/denominator
    inv = _d(denominator, numerator) if numerator != denominator else None
    if inv and inv != correct:
        candidates.append((inv, 'num_den_swap',
                           'The denominator = total parts; numerator = coloured parts.',
                           'Le denominateur = total de parts; numerateur = parts coloriees.'))
    # Off by one numerator
    for delta in [1, -1]:
        v = _d(numerator + delta, denominator)
        if v and v != correct:
            candidates.append((v, 'off_by_one',
                                'Count the coloured parts again.',
                                'Recompte les parts coloriees.'))
    # Different denominator (same numerator)
    v = _d(numerator, denominator + 1) if denominator < 8 else _d(numerator, denominator - 1)
    if v and v != correct:
        candidates.append((v, 'wrong_denominator',
                           'Count all parts (coloured + uncoloured).',
                           'Compte toutes les parts (coloriees + non coloriees).'))
    # Complement
    comp = _d(denominator - numerator, denominator)
    if comp and comp != correct:
        candidates.append((comp, 'complement_error',
                           'You counted the uncoloured parts instead.',
                           'Tu as compte les parts non coloriees.'))

    choices = _tagged_shuffle_mc(correct, candidates)

    return {
        'q_type': 'multiple_choice',
        'prompt_fr': 'Quelle fraction de la figure est coloriee ?',
        'prompt_en': 'What fraction of the figure is coloured?',
        'hint_fr': 'Numerateur = parts coloriees. Denominateur = nombre total de parts.',
        'hint_en': 'Numerator = coloured parts. Denominator = total number of parts.',
        'shape_data': [{'type': shape_kind,
                        'numerator': numerator,
                        'denominator': denominator}],
        'show_illustration': True,
        'choices': choices,
        'correct_answers': [correct],
        'time_limit': 25, 'points': 1,
        'explanation_fr': (
            f'{numerator} part(s) coloriee(s) sur {denominator} en tout '
            f'-> fraction = {correct}'
        ),
        'explanation_en': (
            f'{numerator} coloured part(s) out of {denominator} total '
            f'-> fraction = {correct}'
        ),
    }
