"""
Unit conversions (length, mass, capacity) for primary school.

Numbers are written with a decimal comma and « 1 000 » grouping in French and a
decimal point in English.  Going to a smaller unit multiplies, going to a larger
unit DIVIDES (the explanation says so and moves the comma), exactly like the hint.
Only the primary-school units are used: km, m, cm, mm / kg, g, mg / L, mL.
"""
import random
from fractions import Fraction
from . import column

_G = column.grp

# size of each unit in the smallest unit of its table
LENGTH = {'km': 1_000_000, 'm': 1000, 'cm': 10, 'mm': 1}
MASS = {'kg': 1_000_000, 'g': 1000, 'mg': 1}
VOLUME = {'L': 1000, 'mL': 1}

# (bigger unit, smaller unit) pairs a child converts between
_PAIRS = {
    'length': [('km', 'm'), ('m', 'cm'), ('cm', 'mm'), ('m', 'mm')],
    'mass':   [('kg', 'g'), ('g', 'mg')],
    'volume': [('L', 'mL')],
}
_TABLES = {'length': LENGTH, 'mass': MASS, 'volume': VOLUME}
_SHIFT = {10: 1, 100: 2, 1000: 3}


def _num(f):
    """Fraction → (fr, en) with as few decimals as needed (at most 3)."""
    for p in range(4):
        if (f * 10 ** p).denominator == 1:
            return column.dec_str(int(f * 10 ** p), p)
    raise ValueError(f)


def _draw_value(level, ratio, to_smaller):
    """(value, result) Fractions: easy → whole numbers, hard → decimals."""
    r = random.random()
    if to_smaller:
        if level == 'easy' or (level == 'medium' and r < 0.6):
            value = Fraction(random.randint(2, 20))
        elif level == 'medium':
            value = Fraction(random.randint(11, 99), 10)                   # 2,5 km
        else:
            places = random.choice([1, 2]) if ratio >= 100 else 1
            value = Fraction(random.choice([v for v in range(11, 10 ** places * 10) if v % 10]), 10 ** places)
        return value, value * ratio
    if level in ('easy', 'medium'):
        result = Fraction(random.randint(2, 20))                            # 18 000 m → 18 km
    else:
        places = _SHIFT[ratio] if ratio <= 1000 else 1
        places = min(places, 2)
        result = Fraction(random.choice([v for v in range(1, 10 ** places * 5) if v % 10]), 10 ** places)
    return result * ratio, result


def _steps(value, result, from_u, to_u, ratio, to_smaller):
    v, r, k = _num(value), _num(result), _G(ratio)
    big, small = (from_u, to_u) if to_smaller else (to_u, from_u)
    shift = _SHIFT.get(ratio)
    fr = [f'Rappelle-toi : 1 {big} = {k} {small}.']
    en = [f'Remember: 1 {big} = {k} {small}.']
    if to_smaller:
        fr.append(f'On passe à une unité plus petite : il en faut plus, donc multiplie par {k}.')
        en.append(f'You go to a smaller unit, so you need more of them: multiply by {k}.')
        calc_fr, calc_en = f'{v[0]} × {k} = {r[0]}', f'{v[1]} × {k} = {r[1]}'
        move_fr, move_en = 'vers la droite', 'to the right'
    else:
        fr.append(f'On passe à une unité plus grande : il en faut moins, donc divise par {k}.')
        en.append(f'You go to a bigger unit, so you need fewer of them: divide by {k}.')
        calc_fr, calc_en = f'{v[0]} ÷ {k} = {r[0]}', f'{v[1]} ÷ {k} = {r[1]}'
        move_fr, move_en = 'vers la gauche', 'to the left'
    if shift and (value.denominator > 1 or result.denominator > 1):
        s = 's' if shift > 1 else ''
        calc_fr += f' (la virgule se déplace de {shift} rang{s} {move_fr})'
        calc_en += f' (the decimal point moves {shift} place{s} {move_en})'
    fr.append(calc_fr + '.')
    en.append(calc_en + '.')
    return fr, en


def _build_conversion(kind, level):
    table = _TABLES[kind]
    big, small = random.choice(_PAIRS[kind])
    ratio = table[big] // table[small]
    to_smaller = level == 'easy' or random.random() < 0.5
    from_u, to_u = (big, small) if to_smaller else (small, big)
    value, result = _draw_value(level, ratio, to_smaller)
    v, r = _num(value), _num(result)
    steps_fr, steps_en = _steps(value, result, from_u, to_u, ratio, to_smaller)
    answers = list(dict.fromkeys([r[0], r[1], r[0].replace(' ', '')]))
    return {
        'q_type':         'text_input',
        'answer_type':    'decimal',
        'prompt_en':      f'Convert {v[1]} {from_u} to {to_u}.',
        'prompt_fr':      f'Convertis {v[0]} {from_u} en {to_u}.',
        'hint_en':        f'Remember: 1 {big} = {_G(ratio)} {small}. Will you get more {to_u} than {from_u}, or fewer?',
        'hint_fr':        f'Rappelle-toi : 1 {big} = {_G(ratio)} {small}. Y aura-t-il plus de {to_u} que de {from_u}, ou moins ?',
        'shape_data':     [],
        'choices':        [],
        'correct_answers': answers,
        'time_limit':     45,
        'points':         2,
        'explanation_en': '\n'.join(steps_en + [f'Answer: {v[1]} {from_u} = {r[1]} {to_u}']),
        'explanation_fr': '\n'.join(steps_fr + [f'Réponse : {v[0]} {from_u} = {r[0]} {to_u}']),
    }


# ── mix_match ─────────────────────────────────────────────────────────────────

_MATCH_TEXT = {
    'length': (('Associe chaque mesure à son équivalent.', 'Match each measurement to its equivalent.'),
               ('Pense au sens des préfixes : kilo veut dire mille, centi veut dire centième et milli veut dire millième.',
                'Think about what the prefixes mean: kilo means thousand, centi means hundredth and milli means thousandth.')),
    'mass':   (('Associe chaque masse à son équivalent.', 'Match each mass to its equivalent.'),
               ('Pense au sens des préfixes : kilo veut dire mille et milli veut dire millième.',
                'Think about what the prefixes mean: kilo means thousand and milli means thousandth.')),
    'volume': (('Associe chaque capacité à son équivalent.', 'Match each capacity to its equivalent.'),
               ('Pense au sens du préfixe milli : un millilitre, c’est un millième de litre.',
                'Think about what milli means: a millilitre is one thousandth of a litre.')),
}


def _row_options(value, result, ratio, to_smaller, from_u, to_u):
    """The answer plus the three classic slips, all in the target unit, so the unit or the
    digits never give the row away: decimal point off by a place, the number copied
    unchanged, and the conversion done the wrong way round. Each slip carries the reason
    shown to the child who picks it, and the error type used for progress tracking."""
    big, small = (from_u, to_u) if to_smaller else (to_u, from_u)
    k = _G(ratio)
    shift_fr = (f'Pas tout à fait le bon décalage : 1 {big} = {k} {small}, donc on multiplie par {k}.' if to_smaller else
                f'Pas tout à fait le bon décalage : 1 {big} = {k} {small}, donc on divise par {k}.')
    shift_en = (f'The decimal point moved the wrong number of places: 1 {big} = {k} {small}, so multiply by {k}.' if to_smaller else
                f'The decimal point moved the wrong number of places: 1 {big} = {k} {small}, so divide by {k}.')
    same = ('place_value_shift',
            f'Le nombre n’a pas changé, seulement l’unité. Or 1 {big} = {k} {small} : le nombre doit changer aussi.',
            f'Only the unit changed, not the number. But 1 {big} = {k} {small}: the number must change too.')
    way = ('wrong_conversion',
           (f'Conversion à l’envers : les {small} sont plus petits, il en faut plus, donc le nombre devient plus grand (× {k}).' if to_smaller else
            f'Conversion à l’envers : les {big} sont plus grands, il en faut moins, donc le nombre devient plus petit (÷ {k}).'),
           (f'Converted the wrong way: {small} are smaller, so you need more of them and the number gets bigger (× {k}).' if to_smaller else
            f'Converted the wrong way: {big} are bigger, so you need fewer of them and the number gets smaller (÷ {k}).'))
    shift = ('place_value_shift', shift_fr, shift_en)
    wrong_way = value / ratio if to_smaller else value * ratio
    out, seen = [], {result}
    for f, why in ((result / 10, shift), (result * 10, shift), (value, same), (wrong_way, way),
                   (result * 100, shift), (result / 100, shift)):
        if len(out) == 3 or f in seen or f <= 0:
            continue
        try:
            out.append((_num(f), list(why)))
        except ValueError:            # more than 3 decimals: not a slip a child would write
            continue
        seen.add(f)
    opts = [(_num(result), None)] + out
    random.shuffle(opts)
    return ([f'{o[0]} {to_u}' for o, _ in opts], [f'{o[1]} {to_u}' for o, _ in opts], [w for _, w in opts])


def _conversion_match(kind, level):
    table = _TABLES[kind]
    n = 3 if level == 'easy' else 4
    pairs, lefts, rights, lines_fr, lines_en = [], set(), set(), [], []
    tries = 0
    while len(pairs) < n and tries < 200:
        tries += 1
        big, small = random.choice(_PAIRS[kind])
        ratio = table[big] // table[small]
        to_smaller = level == 'easy' or random.random() < 0.5
        value, result = _draw_value(level, ratio, to_smaller)
        from_u, to_u = (big, small) if to_smaller else (small, big)
        v, r = _num(value), _num(result)
        left = (f'{v[0]} {from_u}', f'{v[1]} {from_u}')
        right = (f'{r[0]} {to_u}', f'{r[1]} {to_u}')
        if left[0] in lefts or right[0] in rights or left[0] in rights or right[0] in lefts:
            continue
        lefts.add(left[0])
        rights.add(right[0])
        p = {'left': left[0], 'right': right[0]}
        if left[1] != left[0]:
            p['left_en'] = left[1]
        if right[1] != right[0]:
            p['right_en'] = right[1]
        p['options'], options_en, p['why'] = _row_options(value, result, ratio, to_smaller, from_u, to_u)
        if options_en != p['options']:
            p['options_en'] = options_en
        pairs.append(p)
        op = '×' if to_smaller else '÷'
        lines_fr.append(f'{left[0]} = {right[0]} ({op} {_G(ratio)}, car 1 {big} = {_G(ratio)} {small})')
        lines_en.append(f'{left[1]} = {right[1]} ({op} {_G(ratio)}, since 1 {big} = {_G(ratio)} {small})')
    (prompt_fr, prompt_en), (hint_fr, hint_en) = _MATCH_TEXT[kind]
    return {
        'q_type':          'mix_match',
        'prompt_en':       prompt_en,
        'prompt_fr':       prompt_fr,
        'hint_en':         hint_en,
        'hint_fr':         hint_fr,
        'shape_data':      [],
        'pairs':           pairs,
        'correct_answers': [],
        'time_limit':      45,
        'points':          3,
        'explanation_en':  'Correct pairs:\n' + '\n'.join(lines_en),
        'explanation_fr':  'Paires correctes :\n' + '\n'.join(lines_fr),
    }


def convert_length_gen(level='medium'):
    if random.random() < 0.40:
        return _conversion_match('length', level)
    return _build_conversion('length', level)


def convert_mass_gen(level='medium'):
    if random.random() < 0.40:
        return _conversion_match('mass', level)
    return _build_conversion('mass', level)


def convert_volume_gen(level='medium'):
    if random.random() < 0.40:
        return _conversion_match('volume', level)
    return _build_conversion('volume', level)
