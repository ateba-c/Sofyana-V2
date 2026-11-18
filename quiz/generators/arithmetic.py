import random
from .base import _shuffle_mc, _tagged_shuffle_mc, _unique
from . import column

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


def multiply_gen(level='medium'):
    lo, hi = _INT_RANGES.get(level, _INT_RANGES['medium'])
    if level == 'easy':
        a = random.randint(1, 12)
        b = random.randint(1, 12)
    elif level == 'medium':
        a = random.randint(10, 99)
        b = random.randint(2, 20)
    else:
        a = random.randint(100, 999)
        b = random.randint(2, 99)
    result = a * b
    choices = _tagged_shuffle_mc(str(result), [
        (str(result + a), 'partial_product', f"You're one group of {b} off.", f'Tu as un groupe de {b} de trop ou de moins.'),
        (str(result - b), 'partial_product', f"You're one group of {b} off.", f'Tu as un groupe de {b} de trop ou de moins.'),
        (str(a + b), 'wrong_operation', 'You added instead of multiplying!', 'Tu as additionné au lieu de multiplier !'),
        (str(a * (b + 1)), 'factor_error', 'Check your factor — off by 1.', 'Vérifie ton facteur — décalé de 1.'),
        (str(a * (b - 1)), 'factor_error', 'Check your factor — off by 1.', 'Vérifie ton facteur — décalé de 1.'),
        (str(result + 10), 'off_by_ten', 'Watch out for place values in your partial products.', 'Attention aux valeurs de position dans tes produits partiels.'),
        (str(result - 10), 'off_by_ten', 'Watch out for place values in your partial products.', 'Attention aux valeurs de position dans tes produits partiels.'),
    ])
    return {
        'q_type':        'multiple_choice',
        'prompt_en':     f'What is {a} × {b}?',
        'prompt_fr':     f'Combien font {a} × {b} ?',
        'hint_en':       f'Multiply {a} by {b}.',
        'hint_fr':       f'Multiplie {a} par {b}.',
        'shape_data':    _expr_shape(a, b, '×', level),
        'choices':       choices,
        'correct_answers': [str(result)],
        'time_limit':    45,
        'points':        2,
        'explanation_en': (
            f'Step 1: Multiply {a} × {b}.\n'
            f'Step 2: Multiply the ones digit of {b} by {a}, then the tens digit, shifting left each time.\n'
            f'Step 3: Add the partial products.\n'
            f'Answer: {a} × {b} = {result}'
        ),
        'explanation_fr': (
            f'Étape 1 : Multiplie {a} × {b}.\n'
            f'Étape 2 : Multiplie le chiffre des unités de {b} par {a}, puis les dizaines, en décalant à gauche.\n'
            f'Étape 3 : Additionne les produits partiels.\n'
            f'Réponse : {a} × {b} = {result}'
        ),
    }


def divide_gen(level='medium'):
    if level == 'easy':
        b = random.randint(1, 12)
        q = random.randint(1, 12)
    elif level == 'medium':
        b = random.randint(2, 25)
        q = random.randint(2, 50)
    else:
        b = random.randint(2, 99)
        q = random.randint(2, 200)
    a = q * b
    result = q
    choices = _tagged_shuffle_mc(str(result), [
        (str(q + 1), 'quotient_error', f'Very close! Check how many times {b} fits into {a}.', f'Très proche ! Vérifie combien de fois {b} entre dans {a}.'),
        (str(q - 1), 'quotient_error', f'Very close! Check how many times {b} fits into {a}.', f'Très proche ! Vérifie combien de fois {b} entre dans {a}.'),
        (str(b), 'wrong_operation', 'You returned the divisor instead of the quotient!', 'Tu as retourné le diviseur au lieu du quotient !'),
        (str(a - q), 'wrong_operation', 'You subtracted instead of dividing!', 'Tu as soustrait au lieu de diviser !'),
        (str(a // (b + 1)), 'quotient_error', f'Very close! Check how many times {b} fits into {a}.', f'Très proche ! Vérifie combien de fois {b} entre dans {a}.'),
        (str(q + 10), 'off_by_ten', 'Check your long division — you may have a place value error.', 'Vérifie ta division — tu as peut-être une erreur de valeur de position.'),
        (str(q - 10), 'off_by_ten', 'Check your long division — you may have a place value error.', 'Vérifie ta division — tu as peut-être une erreur de valeur de position.'),
    ])
    return {
        'q_type':        'multiple_choice',
        'prompt_en':     f'What is {a} ÷ {b}?',
        'prompt_fr':     f'Combien font {a} ÷ {b} ?',
        'hint_en':       f'How many times does {b} go into {a}?',
        'hint_fr':       f'Combien de fois {b} entre dans {a} ?',
        'shape_data':    _expr_shape(a, b, '÷', level),
        'choices':       choices,
        'correct_answers': [str(result)],
        'time_limit':    45,
        'points':        2,
        'explanation_en': (
            f'Step 1: Ask — how many times does {b} fit into {a}?\n'
            f'Step 2: Check: {b} × {result} = {a} ✓\n'
            f'Answer: {a} ÷ {b} = {result}'
        ),
        'explanation_fr': (
            f'Étape 1 : Combien de fois {b} entre dans {a} ?\n'
            f'Étape 2 : Vérification : {b} × {result} = {a} ✓\n'
            f'Réponse : {a} ÷ {b} = {result}'
        ),
    }


# ── decimal helpers ───────────────────────────────────────────────────────────

def _dec_rand(lo, hi, places):
    factor = 10 ** places
    return random.randint(int(lo * factor), int(hi * factor)) / factor


def _dec_fmt(val, places):
    return f'{val:.{places}f}'


def decimal_add_gen(level='medium'):
    places = _DEC_PLACES.get(level, 1)
    lo, hi = (0.1, 9.9) if level == 'easy' else (0.1, 99.9)
    a = _dec_rand(lo, hi, places)
    b = _dec_rand(lo, hi, places)
    result = round(a + b, places)
    a_s, b_s, r_s = _dec_fmt(a, places), _dec_fmt(b, places), _dec_fmt(result, places)
    r = result
    choices = _tagged_shuffle_mc(r_s, [
        (_dec_fmt(r * 10, places), 'decimal_shift', 'Moved the decimal point the wrong way.', 'Tu as déplacé la virgule dans le mauvais sens.'),
        (_dec_fmt(r / 10, places + 1), 'decimal_shift', 'Moved the decimal point the wrong way.', 'Tu as déplacé la virgule dans le mauvais sens.'),
        (_dec_fmt(round(r + 1, places), places), 'off_by_one', 'Very close! Check your carrying with decimals.', 'Très proche ! Vérifie ta retenue avec les décimales.'),
        (_dec_fmt(round(r - 1, places), places), 'off_by_one', 'Very close! Check your carrying with decimals.', 'Très proche ! Vérifie ta retenue avec les décimales.'),
        (_dec_fmt(round(r + 0.1, places), places), 'digit_error', 'Check the tenths column — you may be off by one tenth.', 'Vérifie la colonne des dixièmes — tu t\'es peut-être trompé(e) d\'un dixième.'),
        (_dec_fmt(round(r - 0.1, places), places), 'digit_error', 'Check the tenths column — you may be off by one tenth.', 'Vérifie la colonne des dixièmes — tu t\'es peut-être trompé(e) d\'un dixième.'),
    ])
    return {
        'q_type':        'multiple_choice',
        'prompt_en':     f'What is {a_s} + {b_s}?',
        'prompt_fr':     f'Combien font {a_s} + {b_s} ?',
        'hint_en':       'Line up the decimal points when adding.',
        'hint_fr':       "Aligne les virgules d\u00e9cimales lors de l\u2019addition.",
        'shape_data':    [{'type': 'expression', 'op1': a_s, 'operator': '+',
                           'op2': b_s, 'result': '?', 'format': 'horizontal'}],
        'choices':       choices,
        'correct_answers': [r_s],
        'time_limit':    30,
        'points':        1,
        'explanation_en': (
            f'Step 1: Line up the decimal points: {a_s} and {b_s}.\n'
            f'Step 2: Add each column from right to left.\n'
            f'Answer: {a_s} + {b_s} = {r_s}'
        ),
        'explanation_fr': (
            f'Étape 1 : Aligne les virgules : {a_s} et {b_s}.\n'
            f'Étape 2 : Additionne chaque colonne de droite à gauche.\n'
            f'Réponse : {a_s} + {b_s} = {r_s}'
        ),
    }


def decimal_subtract_gen(level='medium'):
    places = _DEC_PLACES.get(level, 1)
    lo, hi = (0.1, 9.9) if level == 'easy' else (0.1, 99.9)
    # Build result > 0 directly, then derive a and b
    result = _dec_rand(lo, hi * 0.4, places)
    b      = _dec_rand(lo, hi * 0.5, places)
    a      = round(result + b, places)
    r_s = _dec_fmt(result, places)
    a_s, b_s = _dec_fmt(a, places), _dec_fmt(b, places)
    r = result
    choices = _tagged_shuffle_mc(r_s, [
        (_dec_fmt(r * 10, places), 'decimal_shift', 'Moved the decimal point the wrong way.', 'Tu as déplacé la virgule dans le mauvais sens.'),
        (_dec_fmt(r / 10, places + 1), 'decimal_shift', 'Moved the decimal point the wrong way.', 'Tu as déplacé la virgule dans le mauvais sens.'),
        (_dec_fmt(round(r + 1, places), places), 'off_by_one', 'Very close! Check your borrowing with decimals.', 'Très proche ! Vérifie ton emprunt avec les décimales.'),
        (_dec_fmt(round(r - 1, places), places), 'off_by_one', 'Very close! Check your borrowing with decimals.', 'Très proche ! Vérifie ton emprunt avec les décimales.'),
        (_dec_fmt(round(r + 0.1, places), places), 'digit_error', 'Check the tenths column — you may be off by one tenth.', 'Vérifie la colonne des dixièmes — tu t\'es peut-être trompé(e) d\'un dixième.'),
        (_dec_fmt(round(r - 0.1, places), places), 'digit_error', 'Check the tenths column — you may be off by one tenth.', 'Vérifie la colonne des dixièmes — tu t\'es peut-être trompé(e) d\'un dixième.'),
    ])
    return {
        'q_type':        'multiple_choice',
        'prompt_en':     f'What is {a_s} − {b_s}?',
        'prompt_fr':     f'Combien font {a_s} − {b_s} ?',
        'hint_en':       'Line up the decimal points when subtracting.',
        'hint_fr':       'Aligne les virgules décimales lors de la soustraction.',
        'shape_data':    [{'type': 'expression', 'op1': a_s, 'operator': '−',
                           'op2': b_s, 'result': '?', 'format': 'horizontal'}],
        'choices':       choices,
        'correct_answers': [r_s],
        'time_limit':    30,
        'points':        1,
        'explanation_en': (
            f'Step 1: Line up the decimal points: {a_s} − {b_s}.\n'
            f'Step 2: Subtract each column from right to left, borrowing when needed.\n'
            f'Answer: {a_s} − {b_s} = {r_s}'
        ),
        'explanation_fr': (
            f'Étape 1 : Aligne les virgules : {a_s} − {b_s}.\n'
            f'Étape 2 : Soustrais de droite à gauche, en empruntant si nécessaire.\n'
            f'Réponse : {a_s} − {b_s} = {r_s}'
        ),
    }


def decimal_multiply_gen(level='medium'):
    places = _DEC_PLACES.get(level, 1)
    if level == 'easy':
        a = _dec_rand(1.0, 9.9, 1)
        b = random.randint(2, 9)
    elif level == 'medium':
        a = _dec_rand(1.0, 99.9, 1)
        b = random.randint(2, 20)
    else:
        # tenths × tenths: the product never goes past the hundredths (primary limit)
        a = _dec_rand(1.0, 99.9, 1)
        b = _dec_rand(1.0, 9.9, 1)
    result = round(a * b, places + 1)
    a_s = _dec_fmt(a, 1 if level == 'hard' else places)
    b_s = str(b) if isinstance(b, int) else _dec_fmt(b, 1)
    r_s = f'{result:g}'
    r = result
    choices = _tagged_shuffle_mc(r_s, [
        (_dec_fmt(r * 10, places), 'decimal_shift', 'Moved the decimal point the wrong way.', 'Tu as déplacé la virgule dans le mauvais sens.'),
        (_dec_fmt(r / 10, places + 1), 'decimal_shift', 'Moved the decimal point the wrong way.', 'Tu as déplacé la virgule dans le mauvais sens.'),
        (_dec_fmt(round(r + 1, places), places), 'off_by_one', 'Very close! Check your decimal placement.', 'Très proche ! Vérifie le placement de ta virgule.'),
        (_dec_fmt(round(r - 1, places), places), 'off_by_one', 'Very close! Check your decimal placement.', 'Très proche ! Vérifie le placement de ta virgule.'),
        (_dec_fmt(round(r + 0.1, places), places), 'digit_error', 'Check the tenths column — you may be off by one tenth.', 'Vérifie la colonne des dixièmes — tu t\'es peut-être trompé(e) d\'un dixième.'),
        (_dec_fmt(round(r - 0.1, places), places), 'digit_error', 'Check the tenths column — you may be off by one tenth.', 'Vérifie la colonne des dixièmes — tu t\'es peut-être trompé(e) d\'un dixième.'),
    ])
    return {
        'q_type':        'multiple_choice',
        'prompt_en':     f'What is {a_s} × {b_s}?',
        'prompt_fr':     f'Combien font {a_s} × {b_s} ?',
        'hint_en':       'Multiply as integers, then count total decimal places.',
        'hint_fr':       'Multiplie comme des entiers, puis compte les décimales.',
        'shape_data':    [{'type': 'expression', 'op1': a_s, 'operator': '×',
                           'op2': b_s, 'result': '?', 'format': 'horizontal'}],
        'choices':       choices,
        'correct_answers': [r_s],
        'time_limit':    45,
        'points':        2,
        'explanation_en': (
            f'Step 1: Multiply as if whole numbers: ignore the decimal point first.\n'
            f'Step 2: Count total decimal places in {a_s} and {b_s}, then place the decimal in the result.\n'
            f'Answer: {a_s} × {b_s} = {r_s}'
        ),
        'explanation_fr': (
            f'Étape 1 : Multiplie comme des entiers — ignore la virgule d\'abord.\n'
            f'Étape 2 : Compte le total des décimales dans {a_s} et {b_s}, puis place la virgule dans le résultat.\n'
            f'Réponse : {a_s} × {b_s} = {r_s}'
        ),
    }


def decimal_divide_gen(level='medium'):
    places = _DEC_PLACES.get(level, 1)
    if level == 'easy':
        b = random.choice([2, 4, 5, 10])
        q = _dec_rand(1.0, 9.9, 1)
    elif level == 'medium':
        b = random.choice([2, 4, 5, 10, 20, 25])
        q = _dec_rand(1.0, 99.9, 1)
    else:
        b = random.choice([2, 4, 5, 8, 10, 25, 50])
        q = _dec_rand(1.0, 99.9, 2)
    a = round(q * b, places)
    result = q
    a_s = _dec_fmt(a, places)
    b_s = str(b)
    r_s = f'{result:g}'
    r = result
    choices = _tagged_shuffle_mc(r_s, [
        (_dec_fmt(r * 10, places), 'decimal_shift', 'Moved the decimal point the wrong way.', 'Tu as déplacé la virgule dans le mauvais sens.'),
        (_dec_fmt(r / 10, places + 1), 'decimal_shift', 'Moved the decimal point the wrong way.', 'Tu as déplacé la virgule dans le mauvais sens.'),
        (_dec_fmt(round(r + 1, places), places), 'off_by_one', 'Very close! Check your decimal placement.', 'Très proche ! Vérifie le placement de ta virgule.'),
        (_dec_fmt(round(r - 1, places), places), 'off_by_one', 'Very close! Check your decimal placement.', 'Très proche ! Vérifie le placement de ta virgule.'),
        (_dec_fmt(round(r + 0.1, places), places), 'digit_error', 'Check the tenths column — you may be off by one tenth.', 'Vérifie la colonne des dixièmes — tu t\'es peut-être trompé(e) d\'un dixième.'),
        (_dec_fmt(round(r - 0.1, places), places), 'digit_error', 'Check the tenths column — you may be off by one tenth.', 'Vérifie la colonne des dixièmes — tu t\'es peut-être trompé(e) d\'un dixième.'),
    ])
    return {
        'q_type':        'multiple_choice',
        'prompt_en':     f'What is {a_s} ÷ {b_s}?',
        'prompt_fr':     f'Combien font {a_s} ÷ {b_s} ?',
        'hint_en':       'Divide as integers, then adjust the decimal point.',
        'hint_fr':       'Divise comme des entiers, puis ajuste la virgule décimale.',
        'shape_data':    [{'type': 'expression', 'op1': a_s, 'operator': '÷',
                           'op2': b_s, 'result': '?', 'format': 'horizontal'}],
        'choices':       choices,
        'correct_answers': [r_s],
        'time_limit':    45,
        'points':        2,
        'explanation_en': (
            f'Step 1: Divide as if whole numbers: {a_s} ÷ {b_s}.\n'
            f'Step 2: Adjust the decimal point — count the decimal places and shift accordingly.\n'
            f'Answer: {a_s} ÷ {b_s} = {r_s}'
        ),
        'explanation_fr': (
            f'Étape 1 : Divise comme des entiers : {a_s} ÷ {b_s}.\n'
            f'Étape 2 : Ajuste la virgule — compte les décimales et décale en conséquence.\n'
            f'Réponse : {a_s} ÷ {b_s} = {r_s}'
        ),
    }
