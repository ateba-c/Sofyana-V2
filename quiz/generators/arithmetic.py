import random
from fractions import Fraction
from .base import _shuffle_mc, _tagged_shuffle_mc, _unique
from . import column
from .g5_arithmetic import _long_division

# ── level ranges ─────────────────────────────────────────────────────────────

_INT_RANGES = {
    'easy':   (1,   20),
    'medium': (10,  500),
    'hard':   (100, 4999),
}

_DEC_PLACES = {
    'easy':   1,
    'medium': 1,
    'hard':   2,
}


def _fmt(fmt, a, b, op, result='?'):
    return [{'type': 'expression', 'op1': str(a), 'operator': op,
             'op2': str(b), 'result': str(result), 'format': fmt}]


def _expr_shape(a, b, op, level):
    fmt = 'vertical' if level in ('medium', 'hard') else 'horizontal'
    return _fmt(fmt, a, b, op)


# ── integer generators ────────────────────────────────────────────────────────

def add_gen(level='medium'):
    lo, hi = _INT_RANGES.get(level, _INT_RANGES['medium'])
    a = random.randint(lo, hi)
    b = random.randint(lo, hi)
    result = a + b
    carry = column.has_carry(a, b)
    cands = []
    if carry:
        cands += [
            (str(column.add_no_carry(a, b)), 'forgot_carry',
             'You wrote every column but forgot to carry the 1 to the next column.',
             'Tu as écrit chaque colonne, mais tu as oublié de reporter la retenue dans la colonne suivante.'),
            (str(result + 10), 'extra_carry', 'You added a carry that was not there. Check each column again.',
             'Tu as ajouté une retenue en trop. Revérifie chaque colonne.'),
        ]
    cands += [
        (str(a - b if a >= b else b - a), 'wrong_operation', 'You subtracted instead of adding!', "Tu as soustrait au lieu d'additionner !"),
        (str(result - 1), 'off_by_one', 'Very close! You are 1 away. Add the ones column again.',
         'Très proche ! Tu es à 1 près. Refais la colonne des unités.'),
        (str(result + 1), 'off_by_one', 'Very close! You are 1 away. Add the ones column again.',
         'Très proche ! Tu es à 1 près. Refais la colonne des unités.'),
        (str(a % 10 + b % 10), 'digit_error', "You added just the ones digits — don't forget the other columns!",
         "Tu n'as additionné que les unités — n'oublie pas les autres colonnes !"),
        (str(result + 100), 'place_value', 'Check how you lined up the columns — you are off by 100.',
         'Vérifie l’alignement des colonnes — tu t’es trompé(e) de 100.'),
    ]
    choices = _tagged_shuffle_mc(str(result), cands)
    steps_fr, steps_en = column.add_steps(a, b)
    return {
        'q_type':        'multiple_choice',
        'prompt_en':     f'What is {a} + {b}?',
        'prompt_fr':     f'Combien font {a} + {b} ?',
        'hint_en':       'Line up the digits, then add column by column starting with the ones.',
        'hint_fr':       'Aligne les chiffres, puis additionne colonne par colonne en commençant par les unités.',
        'shape_data':    _expr_shape(a, b, '+', level),
        'choices':       choices,
        'correct_answers': [str(result)],
        'time_limit':    30,
        'points':        1,
        'explanation_en': '\n'.join(steps_en + [f'Answer: {a} + {b} = {result}']),
        'explanation_fr': '\n'.join(steps_fr + [f'Réponse : {a} + {b} = {result}']),
    }


def subtract_gen(level='medium'):
    lo, hi = _INT_RANGES.get(level, _INT_RANGES['medium'])
    # Build result > 0 directly, then derive a and b
    result = random.randint(1, hi - lo)
    b      = random.randint(lo, hi - result)
    a      = result + b
    borrow = column.has_borrow(a, b)
    cands = []
    if borrow:
        cands += [
            (str(column.sub_smaller_from_larger(a, b)), 'smaller_from_larger',
             'In a column you took the small digit from the big one, even when it was on top. '
             'When the top digit is smaller, exchange 1 from the next column first.',
             'Dans une colonne, tu as enlevé le petit chiffre du grand, même s’il était en haut. '
             'Quand le chiffre du haut est plus petit, échange d’abord 1 de la colonne suivante.'),
            (str(result + 10), 'forgot_borrow', 'You exchanged a ten but did not take it away from the tens column.',
             'Tu as échangé une dizaine, mais tu ne l’as pas enlevée de la colonne des dizaines.'),
        ]
    cands += [
        (str(a + b), 'wrong_operation', 'You added instead of subtracting!', 'Tu as additionné au lieu de soustraire !'),
        (str(result + 1), 'off_by_one', 'Very close! You are 1 away. Do the ones column again.',
         'Très proche ! Tu es à 1 près. Refais la colonne des unités.'),
        (str(b), 'wrong_operation', 'You used the subtracted number instead of the result!', 'Tu as utilisé le nombre soustrait au lieu du résultat !'),
        (str(a), 'wrong_operation', 'You used the starting number instead of computing the difference!', 'Tu as utilisé le nombre de départ au lieu de calculer la différence !'),
        (str(result + 100), 'place_value', 'Check how you lined up the columns — you are off by 100.',
         'Vérifie l’alignement des colonnes — tu t’es trompé(e) de 100.'),
    ]
    choices = _tagged_shuffle_mc(str(result), cands)
    steps_fr, steps_en = column.sub_steps(a, b)
    return {
        'q_type':        'multiple_choice',
        'prompt_en':     f'What is {a} − {b}?',
        'prompt_fr':     f'Combien font {a} − {b} ?',
        'hint_en':       'Line up the digits and start with the ones. If the top digit is smaller, exchange 1 from the next column.',
        'hint_fr':       'Aligne les chiffres et commence par les unités. Si le chiffre du haut est plus petit, échange 1 de la colonne suivante.',
        'shape_data':    _expr_shape(a, b, '−', level),
        'choices':       choices,
        'correct_answers': [str(result)],
        'time_limit':    30,
        'points':        1,
        'explanation_en': '\n'.join(steps_en + [f'Answer: {a} − {b} = {result}']),
        'explanation_fr': '\n'.join(steps_fr + [f'Réponse : {a} − {b} = {result}']),
    }


def _fact_steps(a, b):
    """(fr, en) explanation lines for a times-table fact a × b (both ≤ 12)."""
    small, big = min(a, b), max(a, b)
    r = a * b
    groups_fr = f'{a} × {b}, c’est {small} groupe{"s" if small > 1 else ""} de {big}.'
    groups_en = f'{a} × {b} means {small} group{"s" if small > 1 else ""} of {big}.'
    if small == 1:
        return ([groups_fr, f'Un seul groupe de {big}, c’est {big}.'],
                [groups_en, f'One group of {big} is {big}.'])
    if small <= 5:
        s = ' + '.join([str(big)] * small)
        return [groups_fr, f'{s} = {r}.'], [groups_en, f'{s} = {r}.']
    if small == 10:
        return ([groups_fr, f'10 groupes de {big}, c’est {big} dizaines : {r}.'],
                [groups_en, f'10 groups of {big} is {big} tens: {r}.'])
    base = 10 if small > 10 else 5
    rest = small - base
    return ([groups_fr,
             f'Décompose {small} en {base} + {rest} : {base} × {big} = {base * big} et {rest} × {big} = {rest * big}.',
             f'{base * big} + {rest * big} = {r}.'],
            [groups_en,
             f'Split {small} into {base} + {rest}: {base} × {big} = {base * big} and {rest} × {big} = {rest * big}.',
             f'{base * big} + {rest * big} = {r}.'])


def multiply_gen(level='medium'):
    if level == 'easy':
        a = random.randint(2, 12)
        b = random.randint(2, 12)
    elif level == 'medium':
        a = random.randint(10, 99)
        b = random.randint(2, 20)
    else:
        a = random.randint(100, 999)
        b = random.randint(2, 99)
    result = a * b
    G = column.grp
    cands = []
    if level == 'easy':
        small, big = min(a, b), max(a, b)
        cands += [
            (str((small + 1) * big), 'factor_error', f'You counted one group of {big} too many.',
             f'Tu as compté un groupe de {big} de trop.'),
            (str((small - 1) * big), 'factor_error', f'You counted one group of {big} too few.',
             f'Tu as compté un groupe de {big} de moins.'),
            (str(a + b), 'wrong_operation', 'You added instead of multiplying!', 'Tu as additionné au lieu de multiplier !'),
            (str(small * (big + 1)), 'factor_error', f'You worked out {small} × {big + 1} instead of {small} × {big}.',
             f'Tu as calculé {small} × {big + 1} au lieu de {small} × {big}.'),
            (str(small * (big - 1)), 'factor_error', f'You worked out {small} × {big - 1} instead of {small} × {big}.',
             f'Tu as calculé {small} × {big - 1} au lieu de {small} × {big}.'),
            (str(result + 1), 'calculation', 'You are 1 away: count your groups again.',
             'Tu es à 1 près : recompte tes groupes.'),
            (str(result - 1), 'calculation', 'You are 1 away: count your groups again.',
             'Tu es à 1 près : recompte tes groupes.'),
        ]
        steps_fr, steps_en = _fact_steps(a, b)
        hint_fr = f'Pense à {small} groupe{"s" if small > 1 else ""} de {big}.'
        hint_en = f'Think of {small} group{"s" if small > 1 else ""} of {big}.'
    else:
        if b >= 10 and b % 10:
            cands.append((G(column.mul_no_shift(a, b)), 'place_value',
                          f'For the tens digit of {b} you multiplied by {b // 10} instead of {b // 10 * 10}: '
                          f'that partial product must be shifted one place to the left.',
                          f'Pour le chiffre des dizaines de {b}, tu as multiplié par {b // 10} au lieu de {b // 10 * 10} : '
                          f'ce produit partiel doit être décalé d’un rang vers la gauche.'))
        if column.mul_has_carry(a, b):
            cands.append((G(column.mul_no_carry(a, b)), 'forgot_carry',
                          'You wrote each digit product but forgot to add the carries.',
                          'Tu as écrit chaque produit de chiffres, mais tu as oublié d’ajouter les retenues.'))
        cands += [
            (G(a * (b - 1)), 'factor_error', f'That is {a} × {b - 1}: one group of {a} is missing.',
             f'C’est {a} × {b - 1} : il manque un groupe de {a}.'),
            (G(a * (b + 1)), 'factor_error', f'That is {a} × {b + 1}: one group of {a} too many.',
             f'C’est {a} × {b + 1} : il y a un groupe de {a} de trop.'),
            (G(a + b), 'wrong_operation', 'You added instead of multiplying!', 'Tu as additionné au lieu de multiplier !'),
            (G(result + 10), 'forgot_carry', 'Check the carries in your partial products.',
             'Vérifie les retenues dans tes produits partiels.'),
        ]
        steps_fr, steps_en = column.mul_steps(a, b)
        if b < 10:
            parts = ' + '.join(G(int(d) * 10 ** (len(str(a)) - 1 - k)) for k, d in enumerate(str(a)) if d != '0')
            hint_fr = f'Décompose {G(a)} en {parts}, puis multiplie chaque partie par {b}.'
            hint_en = f'Split {G(a)} into {parts}, then multiply each part by {b}.'
        elif b % 10 == 0:
            hint_fr = f'Multiplie {G(a)} par {b // 10}, puis par 10.'
            hint_en = f'Multiply {G(a)} by {b // 10}, then by 10.'
        else:
            hint_fr = f'Décompose {b} en {b // 10 * 10} + {b % 10} et multiplie {G(a)} par chaque partie.'
            hint_en = f'Split {b} into {b // 10 * 10} + {b % 10} and multiply {G(a)} by each part.'
    choices = _tagged_shuffle_mc(G(result), column.distinct_choices(result, cands))
    return {
        'q_type':        'multiple_choice',
        'prompt_en':     f'What is {a} × {b}?',
        'prompt_fr':     f'Combien font {a} × {b} ?',
        'hint_en':       hint_en,
        'hint_fr':       hint_fr,
        'shape_data':    _expr_shape(a, b, '×', level),
        'choices':       choices,
        'correct_answers': [G(result), str(result)] if result >= 1000 else [str(result)],
        'time_limit':    45,
        'points':        2,
        'explanation_en': '\n'.join(steps_en + [f'Answer: {a} × {b} = {G(result)}']),
        'explanation_fr': '\n'.join(steps_fr + [f'Réponse : {a} × {b} = {G(result)}']),
    }


def _int_long_division(a, b):
    """
    Written long division a ÷ b (exact) for THESE numbers: start with the first
    part of a that holds b, then bring down one digit at a time.
    Returns (steps_fr, steps_en, first_part, quotient_digits).
    """
    G = column.grp
    s = str(a)
    k = 1
    while k < len(s) and int(s[:k]) < b:
        k += 1
    cur = int(s[:k])
    fr, en, qd = [], [], []
    qd_ = cur // b
    rem = cur - qd_ * b
    fr.append(f'On commence par {G(cur)} : {G(cur)} ÷ {b} = {qd_}, car {b} × {qd_} = {G(b * qd_)} ; reste {rem}.')
    en.append(f'Start with {G(cur)}: {G(cur)} ÷ {b} = {qd_}, because {b} × {qd_} = {G(b * qd_)}; remainder {rem}.')
    qd.append(qd_)
    first = cur
    for d in s[k:]:
        cur = rem * 10 + int(d)
        qd_ = cur // b
        rem = cur - qd_ * b
        if qd_ == 0:
            fr.append(f'On abaisse le {d} : {G(cur)} est plus petit que {b}, on écrit 0 au quotient ; reste {G(cur)}.')
            en.append(f'Bring down the {d}: {G(cur)} is less than {b}, write 0 in the quotient; remainder {G(cur)}.')
        else:
            fr.append(f'On abaisse le {d} : {G(cur)} ÷ {b} = {qd_}, car {b} × {qd_} = {G(b * qd_)} ; reste {rem}.')
            en.append(f'Bring down the {d}: {G(cur)} ÷ {b} = {qd_}, because {b} × {qd_} = {G(b * qd_)}; remainder {rem}.')
        qd.append(qd_)
    return fr, en, first, qd


def divide_gen(level='medium'):
    G = column.grp
    if level == 'easy':
        b = random.randint(2, 10)
        q = random.randint(2, 10)
    elif level == 'medium':
        b = random.randint(2, 25)
        q = random.randint(2, 50)
    else:
        b = random.randint(2, 99)
        q = random.randint(12, 200)
    if level != 'easy' and q == b:      # the hint names the divisor: it must not also be the answer
        q += 1
    a = q * b
    result = q
    if level == 'easy':
        cands = [
            (str(q + 1), 'quotient_error', f'{b} × {q + 1} = {b * (q + 1)}, not {a}.', f'{b} × {q + 1} = {b * (q + 1)}, pas {a}.'),
            (str(q - 1), 'quotient_error', f'{b} × {q - 1} = {b * (q - 1)}, not {a}.', f'{b} × {q - 1} = {b * (q - 1)}, pas {a}.'),
            (str(a - b), 'wrong_operation', 'You subtracted instead of dividing!', 'Tu as soustrait au lieu de diviser !'),
            (str(a + b), 'wrong_operation', 'You added instead of dividing!', 'Tu as additionné au lieu de diviser !'),
            (str(q + 2), 'quotient_error', f'{b} × {q + 2} = {b * (q + 2)}, not {a}.', f'{b} × {q + 2} = {b * (q + 2)}, pas {a}.'),
        ]
        if b == q:
            hint_fr = f'Quel nombre, multiplié par lui-même, donne {a} ?'
            hint_en = f'Which number times itself gives {a}?'
        else:
            hint_fr = f'Quel nombre multiplié par {b} donne {a} ? Pense à la table de {b}.'
            hint_en = f'Which number times {b} gives {a}? Think of the {b} times table.'
        steps_fr = [f'Diviser {a} par {b}, c’est chercher le nombre qui, multiplié par {b}, donne {a}.',
                    f'Dans la table de {b} : {b} × {q} = {a}.']
        steps_en = [f'Dividing {a} by {b} means finding the number that, times {b}, gives {a}.',
                    f'In the {b} times table: {b} × {q} = {a}.']
    else:
        steps_fr, steps_en, first, qd = _int_long_division(a, b)
        cands = [
            (G(q + 1), 'quotient_error', f'Check: {b} × {q + 1} = {G(b * (q + 1))}, not {G(a)}.',
             f'Vérifie : {b} × {q + 1} = {G(b * (q + 1))}, pas {G(a)}.'),
            (G(q - 1), 'quotient_error', f'Check: {b} × {q - 1} = {G(b * (q - 1))}, not {G(a)}.',
             f'Vérifie : {b} × {q - 1} = {G(b * (q - 1))}, pas {G(a)}.'),
        ]
        if 0 in qd[1:]:
            no_zero = int(''.join(str(x) for x in qd if x) or 0)
            cands.insert(0, (G(no_zero), 'forgot_zero',
                             'When a part is smaller than the divisor, write 0 in the quotient before bringing down the next digit.',
                             'Quand une partie est plus petite que le diviseur, écris 0 au quotient avant d’abaisser le chiffre suivant.'))
        cands += [(G(q * 10), 'place_value', 'Your quotient has one digit too many: check the place of each digit.',
                   'Ton quotient a un chiffre de trop : vérifie le rang de chaque chiffre.'),
                  (G(q + 10), 'calculation', 'Check the tens digit of your quotient.', 'Vérifie le chiffre des dizaines de ton quotient.')]
        if len(qd) == 1:
            t = 5 if q != 5 else 3          # a first try that is not already the answer
            hint_fr = f'Combien de fois {b} entre dans {G(a)} ? Essaie {b} × {t} = {G(b * t)}, puis ajuste.'
            hint_en = f'How many times does {b} go into {G(a)}? Try {b} × {t} = {G(b * t)}, then adjust.'
        else:
            hint_fr = f'Pose la division. Commence par {G(first)} : combien de fois {b} entre dans {G(first)} ?'
            hint_en = f'Set up the long division. Start with {G(first)}: how many times does {b} go into {G(first)}?'
        if len(qd) == 1:            # one-digit quotient: try the multiples of b
            steps_fr = [f'Cherche combien de fois {b} entre dans {G(a)} : essaie les multiples de {b}.',
                        f'{b} × {q - 1} = {G(b * (q - 1))} : c’est moins que {G(a)}.',
                        f'{b} × {q} = {G(a)} : c’est exactement {G(a)}.']
            steps_en = [f'Find how many times {b} goes into {G(a)}: try the multiples of {b}.',
                        f'{b} × {q - 1} = {G(b * (q - 1))}: that is less than {G(a)}.',
                        f'{b} × {q} = {G(a)}: that is exactly {G(a)}.']
        else:
            steps_fr.append(f'Vérification : {b} × {G(q)} = {G(a)} ✓')
            steps_en.append(f'Check: {b} × {G(q)} = {G(a)} ✓')
    choices = _tagged_shuffle_mc(G(result), column.distinct_choices(result, cands))
    return {
        'q_type':        'multiple_choice',
        'prompt_en':     f'What is {G(a)} ÷ {b}?',
        'prompt_fr':     f'Combien font {G(a)} ÷ {b} ?',
        'hint_en':       hint_en,
        'hint_fr':       hint_fr,
        'shape_data':    _expr_shape(G(a), b, '÷', level),   # « 6 370 » as in the prompt
        'choices':       choices,
        'correct_answers': [str(result)],
        'time_limit':    45 if level == 'easy' else 90,
        'points':        2,
        'explanation_en': '\n'.join(steps_en + [f'Answer: {G(a)} ÷ {b} = {G(result)}']),
        'explanation_fr': '\n'.join(steps_fr + [f'Réponse : {G(a)} ÷ {b} = {G(result)}']),
    }


# ── decimal helpers ───────────────────────────────────────────────────────────
# Decimals are handled as integers scaled by 10**places (3102, 2 = 31,02): no
# float rounding, and every label is built twice — comma for French, point for
# English — by column.dec_str.

_PLACE_WORD = {1: ('dixième', 'dixièmes', 'tenth', 'tenths'), 2: ('centième', 'centièmes', 'hundredth', 'hundredths'),
               3: ('millième', 'millièmes', 'thousandth', 'thousandths')}


def _draw(lo, hi):
    """A scaled decimal in [lo, hi] whose last decimal digit is not 0 (no « 7,0 »)."""
    while True:
        v = random.randint(lo, hi)
        if v % 10:
            return v


def _D(scaled, places, keep=False):
    return column.dec_str(scaled, places, keep)


def _val(scaled, places):
    return Fraction(scaled, 10 ** places)


def _n_dec(n):
    return (f'{n} décimale' + ('s' if n > 1 else ''), f'{n} decimal place' + ('s' if n > 1 else ''))


def _align_lines(nums, P, sign):
    """Lines that pad the numbers to P decimals and line up the commas."""
    fr, en = [], []
    for scaled, p in nums:
        if p < P:
            short, padded = _D(scaled, p), _D(scaled * 10 ** (P - p), P, keep=True)
            fr.append(f'Écris {short[0]} sous la forme {padded[0]} : les deux nombres ont alors {_n_dec(P)[0]}.')
            en.append(f'Write {short[1]} as {padded[1]}: both numbers now have {_n_dec(P)[1]}.')
    padded = [_D(s * 10 ** (P - p), P, keep=True) for s, p in nums]
    fr.append(f'Aligne les virgules : {padded[0][0]} {sign} {padded[1][0]}, puis calcule colonne par colonne.')
    en.append(f'Line up the decimal points: {padded[0][1]} {sign} {padded[1][1]}, then work column by column.')
    return fr, en


def _decimal_pair(level, subtract=False):
    """(a, pa, b, pb): two scaled decimals for + / −, a > b for subtraction."""
    while True:
        if level == 'easy':
            pa = pb = 1
            a, b = _draw(1, 99), _draw(1, 99)
        elif level == 'medium':
            pa = pb = 1
            a, b = _draw(11, 999), _draw(11, 999)
        else:
            # hundredths; one number sometimes has only tenths (31,2 + 23,08: align the commas)
            pa, pb = 2, random.choice([1, 2, 2])
            a, b = _draw(101, 9999), _draw(11 if pb == 1 else 101, 999 if pb == 1 else 9999)
            if random.random() < 0.5:
                a, pa, b, pb = b, pb, a, pa
        P = max(pa, pb)
        A, B = a * 10 ** (P - pa), b * 10 ** (P - pb)
        if subtract and A <= B:
            a, pa, b, pb = b, pb, a, pa
            A, B = B, A
        R = A - B if subtract else A + B
        if R > 0 and R % 10:                       # no « 6,0 » results
            return a, pa, b, pb


def decimal_add_gen(level='medium'):
    a, pa, b, pb = _decimal_pair(level)
    P = max(pa, pb)
    A, B = a * 10 ** (P - pa), b * 10 ** (P - pb)
    R = A + B
    a_s, b_s, r_s = _D(a, pa), _D(b, pb), _D(R, P)
    width = max(len(str(A)), len(str(B)), P + 1)
    unit = 10 ** P
    small_fr, small_en = _PLACE_WORD[P][1], _PLACE_WORD[P][3]
    cands = []
    if column.has_carry_w(A, B, width):
        cands.append((_D(column.add_no_carry_w(A, B, width), P), 'forgot_carry',
                      'You added each column but forgot to carry the 1 to the next column.',
                      'Tu as additionné chaque colonne, mais tu as oublié de reporter la retenue dans la colonne suivante.'))
    da, db = A % unit, B % unit
    if da + db >= unit:
        whole = A // unit + B // unit
        lab = (f'{column.grp(whole)},{da + db}', f'{column.grp(whole)}.{da + db}')
        cands.append((lab, 'decimal_part_separate',
                      f'You added the whole parts and the decimal parts separately: {da + db} {small_en} '
                      f'must be exchanged (10 {small_en} make 1 of the next place).',
                      f'Tu as additionné les entiers d’un côté et les décimales de l’autre : {da + db} {small_fr}, '
                      f'il faut les échanger (10 {small_fr} font 1 du rang suivant).'))
    if pa != pb:
        cands.append((_D(a + b, P), 'misaligned',
                      'You lined up the last digits instead of the decimal points.',
                      'Tu as aligné les derniers chiffres au lieu d’aligner les virgules.'))
    cands += [
        (_D(abs(A - B), P), 'wrong_operation', 'You subtracted instead of adding!', 'Tu as soustrait au lieu d’additionner !'),
        (_D(R * 10, P), 'decimal_shift', 'The decimal point in your answer is not under the other decimal points.',
         'La virgule de ta réponse n’est pas placée sous les autres virgules.'),
        (_D(R + 10, P), 'extra_carry', 'You carried a 1 that was not there. Check each column again.',
         'Tu as ajouté une retenue qui n’existait pas. Revérifie chaque colonne.'),
        (_D(R, P + 1), 'decimal_shift', 'The decimal point in your answer is not under the other decimal points.',
         'La virgule de ta réponse n’est pas placée sous les autres virgules.'),
    ]
    choices = _tagged_shuffle_mc(r_s, column.distinct_choices(_val(R, P), cands))
    al_fr, al_en = _align_lines([(a, pa), (b, pb)], P, '+')
    st_fr, st_en = column.dec_add_steps(A, B, P)
    return {
        'q_type':        'multiple_choice',
        'prompt_en':     f'What is {a_s[1]} + {b_s[1]}?',
        'prompt_fr':     f'Combien font {a_s[0]} + {b_s[0]} ?',
        'hint_en':       'Line up the decimal points, then add column by column starting from the right.',
        'hint_fr':       'Aligne les virgules, puis additionne colonne par colonne en commençant par la droite.',
        'shape_data':    [],
        'choices':       choices,
        'correct_answers': list(dict.fromkeys(r_s)),
        'time_limit':    30,
        'points':        1,
        'explanation_en': '\n'.join(al_en + st_en + [f'Put the decimal point under the others: {r_s[1]}.',
                                                     f'Answer: {a_s[1]} + {b_s[1]} = {r_s[1]}']),
        'explanation_fr': '\n'.join(al_fr + st_fr + [f'Place la virgule sous les autres virgules : {r_s[0]}.',
                                                     f'Réponse : {a_s[0]} + {b_s[0]} = {r_s[0]}']),
    }


def decimal_subtract_gen(level='medium'):
    a, pa, b, pb = _decimal_pair(level, subtract=True)
    P = max(pa, pb)
    A, B = a * 10 ** (P - pa), b * 10 ** (P - pb)
    R = A - B
    a_s, b_s, r_s = _D(a, pa), _D(b, pb), _D(R, P)
    cands = []
    if column.has_borrow(A, B):
        cands += [
            (_D(column.sub_smaller_from_larger(A, B), P), 'smaller_from_larger',
             'In a column you took the small digit from the big one, even when it was on top. '
             'When the top digit is smaller, exchange 1 from the next column first.',
             'Dans une colonne, tu as enlevé le petit chiffre du grand, même s’il était en haut. '
             'Quand le chiffre du haut est plus petit, échange d’abord 1 de la colonne suivante.'),
            (_D(column.sub_forgot_decrement(A, B), P), 'forgot_borrow',
             'You exchanged 1 from the next column but did not take it away from that column.',
             'Tu as échangé 1 de la colonne suivante, mais tu ne l’as pas enlevé de cette colonne.'),
        ]
    if pa != pb and a > b:
        cands.append((_D(a - b, P), 'misaligned',
                      'You lined up the last digits instead of the decimal points.',
                      'Tu as aligné les derniers chiffres au lieu d’aligner les virgules.'))
    cands += [
        (_D(A + B, P), 'wrong_operation', 'You added instead of subtracting!', 'Tu as additionné au lieu de soustraire !'),
        (_D(R * 10, P), 'decimal_shift', 'The decimal point in your answer is not under the other decimal points.',
         'La virgule de ta réponse n’est pas placée sous les autres virgules.'),
        (_D(R + 10, P), 'forgot_borrow', 'Check the exchanges column by column.',
         'Revérifie les échanges colonne par colonne.'),
        (_D(R, P + 1), 'decimal_shift', 'The decimal point in your answer is not under the other decimal points.',
         'La virgule de ta réponse n’est pas placée sous les autres virgules.'),
    ]
    choices = _tagged_shuffle_mc(r_s, column.distinct_choices(_val(R, P), cands))
    al_fr, al_en = _align_lines([(a, pa), (b, pb)], P, '−')
    st_fr, st_en = column.dec_sub_steps(A, B, P)
    return {
        'q_type':        'multiple_choice',
        'prompt_en':     f'What is {a_s[1]} − {b_s[1]}?',
        'prompt_fr':     f'Combien font {a_s[0]} − {b_s[0]} ?',
        'hint_en':       'Line up the decimal points and start with the rightmost column. '
                         'If the top digit is smaller, exchange 1 from the next column.',
        'hint_fr':       'Aligne les virgules et commence par la colonne de droite. '
                         'Si le chiffre du haut est plus petit, échange 1 de la colonne suivante.',
        'shape_data':    [],
        'choices':       choices,
        'correct_answers': list(dict.fromkeys(r_s)),
        'time_limit':    30,
        'points':        1,
        'explanation_en': '\n'.join(al_en + st_en + [f'Put the decimal point under the others: {r_s[1]}.',
                                                     f'Answer: {a_s[1]} − {b_s[1]} = {r_s[1]}']),
        'explanation_fr': '\n'.join(al_fr + st_fr + [f'Place la virgule sous les autres virgules : {r_s[0]}.',
                                                     f'Réponse : {a_s[0]} − {b_s[0]} = {r_s[0]}']),
    }


def decimal_multiply_gen(level='medium'):
    if level == 'easy':
        a, pa = _draw(11, 99), 1
        b, pb = random.randint(2, 9), 0
    elif level == 'medium':
        a, pa = _draw(11, 999), 1
        b, pb = random.choice([n for n in range(2, 20) if n != 10]), 0
    else:
        # tenths × tenths: the product never goes past the hundredths (primary limit)
        a, pa = _draw(11, 999), 1
        b, pb = _draw(11, 99), 1
    P = pa + pb
    R = a * b                                        # scaled by 10**P
    a_s, b_s, r_s = _D(a, pa), _D(b, pb), _D(R, P)
    raw = _D(R, P, keep=True)
    G = column.grp
    cands = []
    if pb == 0:
        cands.append((G(R), 'forgot_decimal', 'You multiplied without the decimal point but forgot to put it back.',
                      'Tu as multiplié sans la virgule, mais tu as oublié de la remettre.'))
        whole, part = a // 10, a % 10
        if part * b >= 10 and whole:
            lab = (f'{G(whole * b)},{part * b}', f'{G(whole * b)}.{part * b}')
            cands.append((lab, 'decimal_part_separate',
                          f'You multiplied the whole part and the tenths separately: {part} tenths × {b} = '
                          f'{part * b} tenths, which must be exchanged ({part * b} tenths = {_D(part * b, 1)[1]}).',
                          f'Tu as multiplié la partie entière et les dixièmes séparément : {part} dixièmes × {b} = '
                          f'{part * b} dixièmes, qu’il faut échanger ({part * b} dixièmes = {_D(part * b, 1)[0]}).'))
        cands += [
            (_D(R - a, P), 'factor_error', f'That is {a_s[1]} × {b - 1}: one group of {a_s[1]} is missing.',
             f'C’est {a_s[0]} × {b - 1} : il manque un groupe de {a_s[0]}.'),
            (_D(a + b * 10, 1), 'wrong_operation', 'You added instead of multiplying!', 'Tu as additionné au lieu de multiplier !'),
            (_D(R, P + 1), 'decimal_shift', 'Only one decimal place: count the decimals in the factors again.',
             'Il n’y a qu’une décimale : recompte les décimales des facteurs.'),
        ]
    else:
        cands.append((_D(R, 1), 'decimal_count', 'Each factor has 1 decimal place, so the product has 1 + 1 = 2.',
                      'Chaque facteur a 1 décimale, donc le produit en a 1 + 1 = 2.'))
        wa, da, wb, db = a // 10, a % 10, b // 10, b % 10
        lab = (f'{G(wa * wb)},{da * db}', f'{G(wa * wb)}.{da * db}')
        cands += [
            (lab, 'decimal_part_separate', 'You multiplied the whole parts together and the tenths together; '
             'multiply the whole numbers without the decimal points instead.',
             'Tu as multiplié les entiers entre eux et les dixièmes entre eux ; '
             'multiplie plutôt les nombres sans la virgule.'),
            (G(R), 'forgot_decimal', 'You multiplied without the decimal points but forgot to put them back.',
             'Tu as multiplié sans les virgules, mais tu as oublié de remettre la virgule.'),
            (_D(R, P + 1), 'decimal_count', 'Each factor has 1 decimal place, so the product has 1 + 1 = 2.',
             'Chaque facteur a 1 décimale, donc le produit en a 1 + 1 = 2.'),
            (_D(a * 10 + b * 10, 2), 'wrong_operation', 'You added instead of multiplying!', 'Tu as additionné au lieu de multiplier !'),
        ]
    cands.append((_D(R + 10 ** P, P), 'calculation', 'Check the multiplication without the decimal point again.',
                  'Refais la multiplication sans la virgule.'))
    choices = _tagged_shuffle_mc(r_s, column.distinct_choices(_val(R, P), cands))
    mul_fr, mul_en = column.mul_steps(max(a, b), min(a, b)) if pb else column.mul_steps(a, b)
    if pb:
        count_fr = f'{a_s[0]} a 1 décimale et {b_s[0]} en a 1 : le produit a 1 + 1 = 2 décimales → {raw[0]}.'
        count_en = f'{a_s[1]} has 1 decimal place and {b_s[1]} has 1: the product has 1 + 1 = 2 → {raw[1]}.'
        intro_fr = f'Enlève les virgules et multiplie comme des entiers : {G(a)} × {G(b)}.'
        intro_en = f'Remove the decimal points and multiply as whole numbers: {G(a)} × {G(b)}.'
    else:
        count_fr = f'{a_s[0]} a 1 décimale et {b} n’en a pas : le produit a 1 décimale → {raw[0]}.'
        count_en = f'{a_s[1]} has 1 decimal place and {b} has none: the product has 1 decimal place → {raw[1]}.'
        intro_fr = f'Enlève la virgule et multiplie comme des entiers : {G(a)} × {b}.'
        intro_en = f'Remove the decimal point and multiply as whole numbers: {G(a)} × {b}.'
    same_fr = [f'{raw[0]} = {r_s[0]}.'] if raw[0] != r_s[0] else []
    same_en = [f'{raw[1]} = {r_s[1]}.'] if raw[1] != r_s[1] else []
    return {
        'q_type':        'multiple_choice',
        'prompt_en':     f'What is {a_s[1]} × {b_s[1]}?',
        'prompt_fr':     f'Combien font {a_s[0]} × {b_s[0]} ?',
        'hint_en':       'Multiply as if there were no decimal points, then count the decimal places in the factors.',
        'hint_fr':       'Multiplie comme s’il n’y avait pas de virgule, puis compte les décimales des facteurs.',
        'shape_data':    [],
        'choices':       choices,
        'correct_answers': list(dict.fromkeys(r_s + ((raw[0], raw[1]) if same_fr else ()))),
        'time_limit':    45,
        'points':        2,
        'explanation_en': '\n'.join([intro_en] + mul_en + [count_en] + same_en
                                    + [f'Answer: {a_s[1]} × {b_s[1]} = {r_s[1]}']),
        'explanation_fr': '\n'.join([intro_fr] + mul_fr + [count_fr] + same_fr
                                    + [f'Réponse : {a_s[0]} × {b_s[0]} = {r_s[0]}']),
    }


def decimal_divide_gen(level='medium'):
    if level == 'easy':
        divisors, lo, hi, qp = [2, 3, 4, 5], 11, 99, 1
    elif level == 'medium':
        divisors, lo, hi, qp = [2, 3, 4, 5, 6, 7, 8, 9], 11, 999, 1
    else:
        divisors, lo, hi, qp = [3, 4, 6, 7, 8, 9], 101, 9999, 2
    while True:
        b = random.choice(divisors)
        q = _draw(lo, hi)
        d = q * b                                    # dividend, scaled like q
        if d % 10 ** qp:                             # the dividend is a true decimal too
            break
    dp = column.places_of(d, qp)
    d //= 10 ** (qp - dp)
    d_s, q_s = _D(d, dp), _D(q, qp)
    unit = 10 ** dp
    whole, part = d // unit, d % unit
    steps_fr, steps_en, _, _ = _long_division(d, dp, b)
    G = column.grp
    cands = [
        (G(q), 'forgot_decimal', 'You forgot to write the decimal point in the quotient.',
         'Tu as oublié de placer la virgule dans le quotient.'),
    ]
    if whole % b and part // b:
        sep = (whole // b) * unit + part // b
        cands.append((_D(sep, dp), 'remainder_lost',
                      f'You divided the whole part and the decimal part separately and lost the remainder of {G(whole)} ÷ {b}.',
                      f'Tu as divisé la partie entière et la partie décimale séparément, et tu as perdu le reste de {G(whole)} ÷ {b}.'))
    if whole // b:
        cands.append((G(whole // b), 'stopped_early', 'You stopped at the whole part: keep dividing the tenths.',
                      'Tu t’es arrêté(e) à la partie entière : continue la division avec les dixièmes.'))
    cands += [
        (_D(q * 10, qp), 'decimal_shift', 'The decimal point is in the wrong place in the quotient.',
         'La virgule n’est pas au bon endroit dans le quotient.'),
        (_D(q + 10 ** qp, qp), 'quotient_error', f'Check the whole part: how many times does {b} go into {G(whole)}?',
         f'Vérifie la partie entière : combien de fois {b} entre-t-il dans {G(whole)} ?'),
        (_D(d * b, dp), 'wrong_operation', 'You multiplied instead of dividing!', 'Tu as multiplié au lieu de diviser !'),
    ]
    choices = _tagged_shuffle_mc(q_s, column.distinct_choices(_val(q, qp), cands))
    return {
        'q_type':        'multiple_choice',
        'prompt_en':     f'What is {d_s[1]} ÷ {b}?',
        'prompt_fr':     f'Combien font {d_s[0]} ÷ {b} ?',
        'hint_en':       'Divide the whole part first, write the decimal point in the quotient, then keep dividing the tenths.',
        'hint_fr':       'Divise d’abord la partie entière, place la virgule dans le quotient, puis continue avec les dixièmes.',
        'shape_data':    [],
        'choices':       choices,
        'correct_answers': list(dict.fromkeys(q_s)),
        'time_limit':    45,
        'points':        2,
        'explanation_en': '\n'.join(steps_en + [f'Answer: {d_s[1]} ÷ {b} = {q_s[1]}']),
        'explanation_fr': '\n'.join(steps_fr + [f'Réponse : {d_s[0]} ÷ {b} = {q_s[0]}']),
    }
