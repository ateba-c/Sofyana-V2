"""
Comparison generators: whole numbers, decimals, fractions and fraction-vs-decimal.

Every number is written twice — French (decimal comma, « 1 000 ») and English
(decimal point) — and every explanation shows the comparison for THESE numbers
(the deciding place value, the common denominator, the fraction → decimal
conversion).  Decimals are kept as strings so a trick pair like 0,7 / 0,70 keeps
its written form; values are compared with Decimal / Fraction, never floats.
"""
import random
from decimal import Decimal
from fractions import Fraction
from .base import _gcd
from . import column

_G = column.grp


# ── shared helpers ───────────────────────────────────────────────────────────

def _cmp_choices(correct_sym):
    """3-choice comparison MC list (<, >, =) with misconception metadata."""
    def _wrong_meta(sym):
        if correct_sym == '=':
            return ('missed_equal',
                    'These two numbers have the same value — they are just written differently.',
                    'Ces deux nombres ont la même valeur — ils sont seulement écrits autrement.')
        if sym == '=':
            return ('wrong_operation',
                    'The numbers are not equal — compare them place by place.',
                    'Les nombres ne sont pas égaux — compare-les rang par rang.')
        return ('reversed_comparison',
                'You have the comparison backwards — the symbol opens toward the larger number.',
                'Tu as inversé la comparaison — le symbole s’ouvre du côté du plus grand nombre.')

    wrong = [s for s in ('<', '>', '=') if s != correct_sym]
    random.shuffle(wrong)
    choices = [{'label': s, 'correct': False, 'error_type': m[0], 'feedback_en': m[1], 'feedback_fr': m[2]}
               for s in wrong for m in [_wrong_meta(s)]]
    choices.insert(random.randint(0, len(choices)),
                   {'label': correct_sym, 'correct': True, 'error_type': '', 'feedback_en': '', 'feedback_fr': ''})
    return choices


def _sym(a, b):
    return '<' if a < b else '>' if a > b else '='


_WORD = {'<': ('plus petit que', 'less than'), '>': ('plus grand que', 'greater than'), '=': ('égal à', 'equal to')}


def _cmp_result(a, b, sym, hint, steps, shape=None):
    """a, b, hint: (fr, en) pairs; steps: (fr_lines, en_lines) ending before the conclusion."""
    w_fr, w_en = _WORD[sym]
    return {
        'q_type':         'multiple_choice',
        'prompt_en':      f'Compare: {a[1]} __ {b[1]} — choose the correct symbol.',
        'prompt_fr':      f'Compare : {a[0]} __ {b[0]} — choisis le bon symbole.',
        'hint_en':        hint[1],
        'hint_fr':        hint[0],
        'shape_data':     shape or [],
        'choices':        _cmp_choices(sym),
        'correct_answers': [sym],
        'time_limit':     20,
        'points':         1,
        'explanation_en': '\n'.join(steps[1] + [f'So {a[1]} is {w_en} {b[1]}.', f'Answer: {a[1]} {sym} {b[1]}']),
        'explanation_fr': '\n'.join(steps[0] + [f'Donc {a[0]} est {w_fr} {b[0]}.', f'Réponse : {a[0]} {sym} {b[0]}']),
    }


def _ordering_variant(labels, direction, hint, steps, time_limit=30, points=2):
    """labels: (fr, en) pairs already in the correct order; steps: (fr_lines, en_lines)."""
    direction_en = 'smallest to largest' if direction == 'asc' else 'largest to smallest'
    direction_fr = 'du plus petit au plus grand' if direction == 'asc' else 'du plus grand au plus petit'
    rel = ' < ' if direction == 'asc' else ' > '
    items = []
    for i, (fr, en) in enumerate(labels):
        it = {'label': fr, 'order': i + 1}
        if en != fr:
            it['label_en'] = en
        items.append(it)
    chain_fr = rel.join(fr for fr, _ in labels)
    chain_en = rel.join(en for _, en in labels)
    return {
        'q_type':          'ordering',
        'prompt_en':       f'Sort these numbers from {direction_en}.',
        'prompt_fr':       f'Range ces nombres {direction_fr}.',
        'hint_en':         hint[1],
        'hint_fr':         hint[0],
        'shape_data':      [],
        'items':           items,
        'correct_answers': [],
        'time_limit':      time_limit,
        'points':          points,
        'explanation_en':  '\n'.join(steps[1] + [chain_en, 'Answer: ' + ', '.join(en for _, en in labels)]),
        'explanation_fr':  '\n'.join(steps[0] + [chain_fr, 'Réponse : ' + ' ; '.join(fr for fr, _ in labels)]),
    }


# ── integer comparison ────────────────────────────────────────────────────────

_INT_PLACE = [('unités', 'ones'), ('dizaines', 'tens'), ('centaines', 'hundreds'),
              ('unités de mille', 'thousands'), ('dizaines de mille', 'ten thousands'),
              ('centaines de mille', 'hundred thousands')]


def _int_steps(a, b):
    sa, sb = str(a), str(b)
    if len(sa) != len(sb):
        big, small = (a, b) if len(sa) > len(sb) else (b, a)
        return ([f'{_G(big)} a {len(str(big))} chiffres et {_G(small)} en a {len(str(small))} : '
                 f'le nombre qui a le plus de chiffres est le plus grand.'],
                [f'{_G(big)} has {len(str(big))} digits and {_G(small)} has {len(str(small))}: '
                 f'the number with more digits is larger.'])
    i = next(k for k in range(len(sa)) if sa[k] != sb[k])
    pfr, pen = _INT_PLACE[len(sa) - 1 - i]
    rel = '>' if sa[i] > sb[i] else '<'
    if len(sa) == 1:
        return [f'{a} {rel} {b}.'], [f'{a} {rel} {b}.']
    lead_fr = 'Les chiffres de gauche sont les mêmes ; au' if i else 'On compare de gauche à droite. Au'
    lead_en = 'The digits on the left are the same; in' if i else 'Compare from left to right. In'
    return ([f'Les deux nombres ont {len(sa)} chiffres. {lead_fr} rang des {pfr}, {sa[i]} {rel} {sb[i]}.'],
            [f'Both numbers have {len(sa)} digits. {lead_en} the {pen} place, {sa[i]} {rel} {sb[i]}.'])


def _close_int(a):
    """A different number with the same digit count, differing at one place (hard pairs)."""
    s = list(str(a))
    i = random.randint(1, len(s) - 1)
    s[i] = random.choice([d for d in '0123456789' if d != s[i]])
    return int(''.join(s))


def _int_ordering(level):
    if level == 'easy':
        nums = random.sample(range(1, 51), 4)
        direction = 'asc'
    elif level == 'medium':
        nums = random.sample(range(1, 1000), 5)
        direction = random.choice(['asc', 'desc'])
    else:
        lead = random.randint(1, 9) * 1000
        pool = set()
        while len(pool) < 5:
            pool.add(lead + random.randint(0, 999) if random.random() < 0.7 else random.randint(100, 99_999))
        nums = list(pool)
        direction = random.choice(['asc', 'desc'])
    nums = sorted(nums, reverse=(direction == 'desc'))
    labels = [(_G(n), _G(n)) for n in nums]
    hint = ('Compare d’abord le nombre de chiffres, puis les chiffres de gauche à droite.',
            'Compare the number of digits first, then the digits from left to right.')
    steps = (['Compare d’abord le nombre de chiffres, puis les chiffres de gauche à droite.'],
             ['Compare the number of digits first, then the digits from left to right.'])
    return _ordering_variant(labels, direction, hint, steps)


def compare_int_gen(level='medium'):
    if random.random() < 0.30:
        return _int_ordering(level)
    while True:
        if level == 'easy':
            a, b = random.randint(1, 100), random.randint(1, 100)
        elif level == 'medium':
            a = random.randint(10, 999)
            b = _close_int(a) if random.random() < 0.5 else random.randint(1, 999)
        else:
            # Primary school: whole numbers only, never negative.
            a = random.randint(1000, 99_999)
            b = _close_int(a) if random.random() < 0.6 else random.randint(100, 99_999)
        if a != b:
            break
    sym = _sym(a, b)
    hint = ('Compare d’abord le nombre de chiffres, puis les chiffres de gauche à droite.',
            'Compare the number of digits first, then the digits from left to right.')
    A, B = (_G(a), _G(a)), (_G(b), _G(b))
    return _cmp_result(A, B, sym, hint, _int_steps(a, b), shape=[{'type': 'fraction_expr', 'op1': _G(a), 'operator': '□',
                                                                   'op2': _G(b), 'format': 'compare'}])


# ── decimal comparison ────────────────────────────────────────────────────────

_DEC_PLACE = [('dixièmes', 'tenths'), ('centièmes', 'hundredths'), ('millièmes', 'thousandths')]


def _fr(s):
    return s.replace('.', ',')


def _ndec(s):
    return len(s.split('.')[1]) if '.' in s else 0


def _pad(s, k):
    """'2.4' padded to k decimals → '2.40' (the written form changes, not the value)."""
    if k == 0:
        return s
    whole, _, frac = s.partition('.')
    return f'{whole}.{frac.ljust(k, "0")}'


def _dec_steps(a, b):
    """(fr, en) lines comparing decimal strings a and b place by place."""
    k = max(_ndec(a), _ndec(b))
    pa, pb = _pad(a, k), _pad(b, k)
    fr, en = [], []
    if (pa, pb) != (a, b):
        fr.append(f'Écris les deux nombres avec {k} décimale{"s" if k > 1 else ""} : {_fr(pa)} et {_fr(pb)}.')
        en.append(f'Write both numbers with {k} decimal place{"s" if k > 1 else ""}: {pa} and {pb}.')
    wa, _, fa = pa.partition('.')
    wb, _, fb = pb.partition('.')
    if int(wa) != int(wb):
        rel = _sym(int(wa), int(wb))
        fr.append(f'Compare d’abord les parties entières : {wa} {rel} {wb}.')
        en.append(f'Compare the whole parts first: {wa} {rel} {wb}.')
    elif fa == fb:
        if a != b:
            fr.append(f'{_fr(a)} et {_fr(b)} s’écrivent avec les mêmes chiffres : un zéro à la fin de la partie décimale '
                      f'ne change pas la valeur.')
            en.append(f'{a} and {b} have the same digits: a zero at the end of the decimal part does not change the value.')
    else:
        i = next(j for j in range(k) if fa[j] != fb[j])
        pfr, pen = _DEC_PLACE[i]
        rel = _sym(fa[i], fb[i])
        same_fr = f'Mêmes unités ({wa})' + (f' et mêmes chiffres jusqu’aux {_DEC_PLACE[i - 1][0]}' if i else '')
        same_en = f'Same whole part ({wa})' + (f' and same digits up to the {_DEC_PLACE[i - 1][1]}' if i else '')
        fr.append(f'{same_fr} ; au rang des {pfr} : {fa[i]} {rel} {fb[i]}.')
        en.append(f'{same_en}; in the {pen} place: {fa[i]} {rel} {fb[i]}.')
    return fr, en


_DEC_HINT = ('Écris les deux nombres avec le même nombre de décimales, puis compare rang par rang à partir de la gauche.',
             'Write both numbers with the same number of decimal places, then compare place by place from the left.')

_TRICK_PAIRS = [
    ('0.7', '0.70'), ('0.50', '0.5'), ('1.20', '1.2'), ('0.3', '0.30'), ('2.10', '2.1'), ('0.08', '0.080'),
    ('1.005', '1.05'), ('0.99', '1'), ('0.101', '0.11'), ('0.9', '0.90'), ('3.14', '3.140'), ('0.4', '0.399'),
    ('2.05', '2.5'), ('0.6', '0.06'), ('1.7', '1.69'), ('0.25', '0.3'),
]

_TRICK_POOLS = [
    ['0.3', '0.29', '0.305', '0.035', '0.31'],
    ['0.1', '0.09', '0.101', '0.11', '0.019'],
    ['0.5', '0.45', '0.505', '0.055', '0.51'],
    ['0.9', '0.89', '0.901', '0.099', '0.91'],
    ['1.01', '1.1', '1.011', '1.001', '1.11'],
    ['0.2', '0.19', '0.201', '0.025', '0.21'],
]


def _dec_s(scaled, places):
    return column.dec_str(scaled, places)[1]


def _decimal_ordering(level):
    if level == 'easy':
        nums = [_dec_s(v, 1) for v in random.sample([v for v in range(1, 100) if v % 10], 4)]
        direction = 'asc'
    elif level == 'medium':
        vals = set()
        while len(vals) < 5:
            vals.add(random.choice([random.randint(1, 99) * 10, random.randint(1, 999)]))
        nums = [_dec_s(v, 2) for v in vals]
        direction = 'asc'
    else:
        nums = list(random.choice(_TRICK_POOLS))
        direction = random.choice(['asc', 'desc'])
    nums.sort(key=Decimal, reverse=(direction == 'desc'))
    k = max(_ndec(n) for n in nums)
    padded = [_pad(n, k) for n in nums]
    steps = ([f'Écris tous les nombres avec {k} décimale{"s" if k > 1 else ""} : {" ; ".join(_fr(p) for p in padded)}.',
              'Compare-les rang par rang à partir de la gauche.'],
             [f'Write every number with {k} decimal place{"s" if k > 1 else ""}: {", ".join(padded)}.',
              'Compare them place by place from the left.'])
    hint = ('Écris tous les nombres avec le même nombre de décimales, puis compare-les rang par rang.',
            'Write every number with the same number of decimal places, then compare them place by place.')
    return _ordering_variant([(_fr(n), n) for n in nums], direction, hint, steps)


def compare_decimal_gen(level='medium'):
    if random.random() < 0.30:
        return _decimal_ordering(level)
    while True:
        if level == 'easy':
            a, b = (_dec_s(random.choice([v for v in range(1, 100) if v % 10]), 1) for _ in range(2))
        elif level == 'medium':
            if random.random() < 0.4:
                # a tenths number against a hundredths number close to it: 2,4 vs 2,39
                t = random.randint(2, 99)
                a, b = _dec_s(t, 1), _dec_s(t * 10 + random.choice([-1, 1, 9, -9]), 2)
            else:
                a, b = _dec_s(random.randint(1, 999), 2), _dec_s(random.randint(1, 999), 2)
        else:
            a, b = random.choice(_TRICK_PAIRS)
        if level == 'hard' or a != b:
            break
    if random.random() < 0.5:
        a, b = b, a
    sym = _sym(Decimal(a), Decimal(b))
    return _cmp_result((_fr(a), a), (_fr(b), b), sym, _DEC_HINT, _dec_steps(a, b))


# ── fraction comparison ───────────────────────────────────────────────────────

_RELATED = [(2, 4), (2, 6), (2, 8), (3, 6), (4, 8), (5, 10), (2, 10), (3, 9), (3, 12), (4, 12), (6, 12)]
_FAMILIES = {'medium': [[2, 4, 8], [3, 6, 12], [5, 10], [2, 4, 12], [2, 6, 12], [2, 5, 10]],
             'hard':   [[2, 3, 4, 6, 12], [2, 4, 8, 16], [2, 5, 10, 20], [3, 6, 9, 18]]}


def _lcm(a, b):
    return a * b // _gcd(a, b)


def _frac_steps(n1, d1, n2, d2):
    """Common-denominator comparison of n1/d1 and n2/d2 (as written)."""
    if d1 == d2:
        rel = _sym(n1, n2)
        line = (f'Même dénominateur ({d1}) : les parts ont la même taille, compare les numérateurs : {n1} {rel} {n2}.',
                f'Same denominator ({d1}): the parts are the same size, compare the numerators: {n1} {rel} {n2}.')
        return [line[0]], [line[1]]
    if n1 == n2:
        rel = _sym(d2, d1)
        return ([f'Même numérateur ({n1}) : plus le dénominateur est grand, plus les parts sont petites. '
                 f'{d1} et {d2} : {n1}/{d1} {rel} {n2}/{d2}.'],
                [f'Same numerator ({n1}): the bigger the denominator, the smaller the parts. '
                 f'{d1} and {d2}: {n1}/{d1} {rel} {n2}/{d2}.'])
    L = _lcm(d1, d2)
    fr, en = [], []
    if L in (d1, d2):
        small = min(d1, d2)
        fr.append(f'{L} est un multiple de {small} ({small} × {L // small} = {L}) : écris les fractions sur {L}.')
        en.append(f'{L} is a multiple of {small} ({small} × {L // small} = {L}): write the fractions over {L}.')
    else:
        fr.append(f'Dénominateur commun : {L} ({d1} × {L // d1} = {L} et {d2} × {L // d2} = {L}).')
        en.append(f'Common denominator: {L} ({d1} × {L // d1} = {L} and {d2} × {L // d2} = {L}).')
    for n, d in ((n1, d1), (n2, d2)):
        if d != L:
            k = L // d
            fr.append(f'{n}/{d} = ({n} × {k})/({d} × {k}) = {n * k}/{L}.')
            en.append(f'{n}/{d} = ({n} × {k})/({d} × {k}) = {n * k}/{L}.')
    N1, N2 = n1 * L // d1, n2 * L // d2
    rel = _sym(N1, N2)
    fr.append(f'Compare {N1}/{L} et {N2}/{L} : {N1} {rel} {N2}.')
    en.append(f'Compare {N1}/{L} and {N2}/{L}: {N1} {rel} {N2}.')
    return fr, en


def _fraction_ordering(level):
    if level == 'easy':
        d = random.choice([5, 6, 8, 10])
        fracs = [(n, d) for n in random.sample(range(1, d), 4)]
        direction = 'asc'
    else:
        fam = random.choice(_FAMILIES['hard' if level == 'hard' else 'medium'])
        want = 5 if level == 'hard' else 4
        fracs, seen = [], set()
        while len(fracs) < want:
            d = random.choice(fam)
            n = random.randint(1, d - 1)
            if Fraction(n, d) not in seen and (_gcd(n, d) == 1 or random.random() < 0.2):
                seen.add(Fraction(n, d))
                fracs.append((n, d))
        direction = 'asc' if level == 'medium' else random.choice(['asc', 'desc'])
    fracs.sort(key=lambda t: Fraction(*t), reverse=(direction == 'desc'))
    L = 1
    for _, d in fracs:
        L = _lcm(L, d)
    labels = [(f'{n}/{d}', f'{n}/{d}') for n, d in fracs]
    if all(d == L for _, d in fracs):
        steps = ([f'Même dénominateur ({L}) : compare les numérateurs.'],
                 [f'Same denominator ({L}): compare the numerators.'])
    else:
        conv = [f'{n}/{d} = {n * L // d}/{L}' if d != L else f'{n}/{d}' for n, d in fracs]
        steps = ([f'Écris toutes les fractions sur {L} : {" ; ".join(conv)}.', 'Compare les numérateurs.'],
                 [f'Write every fraction over {L}: {", ".join(conv)}.', 'Compare the numerators.'])
    hint = ('Écris toutes les fractions avec le même dénominateur, puis compare les numérateurs.',
            'Write all the fractions with the same denominator, then compare the numerators.')
    return _ordering_variant(labels, direction, hint, steps)


def compare_fraction_gen(level='medium'):
    if random.random() < 0.30:
        return _fraction_ordering(level)
    while True:
        r = random.random()
        if level == 'easy':
            d1 = d2 = random.choice([3, 4, 5, 6, 8, 10])
            n1, n2 = random.sample(range(1, d1), 2)
        elif r < 0.15:
            # equivalent fractions written differently: 1/2 = 3/6
            d1, d2 = random.choice(_RELATED)
            n1 = random.choice([n for n in range(1, d1) if _gcd(n, d1) == 1])
            n2 = n1 * d2 // d1
        elif level == 'hard' and r < 0.40:
            n1 = n2 = random.randint(1, 5)
            d1, d2 = random.sample([d for d in range(n1 + 1, 13)], 2)
        elif level == 'hard' and r < 0.60:
            d1, d2 = random.sample([3, 4, 5, 6], 2)
            n1, n2 = random.randint(1, d1 - 1), random.randint(1, d2 - 1)
        else:
            d1, d2 = random.choice(_RELATED)
            n1, n2 = random.randint(1, d1 - 1), random.randint(1, d2 - 1)
        if random.random() < 0.5:
            n1, d1, n2, d2 = n2, d2, n1, d1
        if (n1, d1) != (n2, d2) and (level == 'easy' or r < 0.15 or Fraction(n1, d1) != Fraction(n2, d2)):
            break
    sym = _sym(Fraction(n1, d1), Fraction(n2, d2))
    a, b = f'{n1}/{d1}', f'{n2}/{d2}'
    hint = (('Les parts ont la même taille : regarde les numérateurs.',
             'The parts are the same size: look at the numerators.') if d1 == d2 else
            ('Écris les deux fractions avec le même dénominateur pour les comparer.',
             'Write both fractions with the same denominator to compare them.'))
    shape = [{'type': 'fraction_expr', 'op1': {'num': n1, 'den': d1}, 'operator': '□',
              'op2': {'num': n2, 'den': d2}, 'format': 'compare'}]
    return _cmp_result((a, a), (b, b), sym, hint, _frac_steps(n1, d1, n2, d2), shape=shape)


# ── mixed comparison (decimal vs fraction) ────────────────────────────────────

_MIXED_DENS = {'easy': [2, 4, 10], 'medium': [2, 4, 5, 10], 'hard': [2, 4, 5, 8, 10, 20, 25]}


def _frac_to_dec(n, d):
    """(decimal string 'en', (fr, en) conversion line) for n/d with d | a power of 10."""
    p = 10
    while p % d:
        p *= 10
    k = p // d
    val = format((Decimal(n) / Decimal(d)).normalize(), 'f')
    if k == 1:
        line = f'{n}/{d} = {_fr(val)}', f'{n}/{d} = {val}'
    else:
        line = (f'{n}/{d} = ({n} × {k})/({d} × {k}) = {n * k}/{p} = {_fr(val)}',
                f'{n}/{d} = ({n} × {k})/({d} × {k}) = {n * k}/{p} = {val}')
    return val, line


def _mixed_fraction(level):
    while True:
        d = random.choice(_MIXED_DENS.get(level, _MIXED_DENS['medium']))
        top = 2 * d if level == 'hard' else d
        n = random.randint(1, top - 1)
        if _gcd(n, d) == 1 and n != d:
            return n, d


def _mixed_pair(level):
    """(n, d, decimal string): a fraction and a decimal close to it — equal, near, or a classic trap."""
    if level == 'hard' and random.random() < 0.2:
        n, d = random.choice([(1, 3), (2, 3)])
        dec = random.choice({1: ['0.3', '0.4', '0.33', '0.34'], 2: ['0.6', '0.7', '0.66', '0.67']}[n])
        return n, d, dec
    n, d = _mixed_fraction(level)
    v = Fraction(n, d)
    r = random.random()
    if r < 0.35:
        return n, d, _frac_to_dec(n, d)[0]
    if r < 0.55 and n == 1 and d < 10:
        return n, d, f'0.{d}'                                  # 1/4 vs 0,4: reading the denominator
    step = Fraction(1, 10) if level == 'easy' else random.choice([Fraction(1, 10), Fraction(1, 20), Fraction(1, 100)])
    w = v + random.choice([-1, 1]) * step
    if w <= 0:
        w = v + step
    return n, d, format((Decimal(w.numerator) / Decimal(w.denominator)).normalize(), 'f')


def _mixed_ordering(level):
    items, seen = [], set()
    while len(items) < 4:
        if len(items) % 2 == 0:
            n, d = _mixed_fraction(level)
            v, lab = Fraction(n, d), (f'{n}/{d}', f'{n}/{d}')
        else:
            v = Fraction(random.randint(1, 19 if level == 'hard' else 9), 10)
            if random.random() < 0.4:
                v += Fraction(random.choice([1, 5]), 100)
            s = format((Decimal(v.numerator) / Decimal(v.denominator)).normalize(), 'f')
            lab = (_fr(s), s)
        if v not in seen:
            seen.add(v)
            items.append((v, lab))
    direction = 'asc' if level == 'medium' else random.choice(['asc', 'desc'])
    items.sort(key=lambda t: t[0], reverse=(direction == 'desc'))
    conv = [_frac_to_dec(*map(int, lab[1].split('/')))[1] for _, lab in items if '/' in lab[1]]
    steps = ([f'Écris les fractions en nombres décimaux : {" ; ".join(c[0] for c in conv)}.',
              'Compare ensuite les nombres décimaux rang par rang.'],
             [f'Write the fractions as decimals: {"; ".join(c[1] for c in conv)}.',
              'Then compare the decimals place by place.'])
    hint = ('Écris toutes les fractions sous forme de nombres décimaux avant de ranger.',
            'Write every fraction as a decimal before sorting.')
    return _ordering_variant([lab for _, lab in items], direction, hint, steps)


def compare_mixed_gen(level='medium'):
    if level in ('medium', 'hard') and random.random() < 0.30:
        return _mixed_ordering(level)
    n, d, dec = _mixed_pair(level)
    frac = f'{n}/{d}'
    if d == 3:
        rep = '3' if n == 1 else '6'
        fv = Fraction(n, d)
        conv = ([f'{frac} = {n} ÷ 3 = 0,{rep}{rep}{rep}… (le {rep} se répète sans fin).'],
                [f'{frac} = {n} ÷ 3 = 0.{rep}{rep}{rep}… (the {rep} repeats forever).'])
        k = _ndec(dec)
        cmp_fr = f'Compare 0,{rep * (k + 1)}… et {_fr(dec)} : on regarde rang par rang, {_fr(dec)} est ' \
                 f'{"plus petit" if Fraction(Decimal(dec)) < fv else "plus grand"}.'
        cmp_en = f'Compare 0.{rep * (k + 1)}… and {dec} place by place: {dec} is ' \
                 f'{"smaller" if Fraction(Decimal(dec)) < fv else "larger"}.'
        steps_c = ([cmp_fr], [cmp_en])
    else:
        fdec, line = _frac_to_dec(n, d)
        fv = Fraction(n, d)
        conv = ([f'Écris la fraction en nombre décimal : {line[0]}.'], [f'Write the fraction as a decimal: {line[1]}.'])
        steps_c = _dec_steps(fdec, dec)
    dv = Fraction(Decimal(dec))
    A, B = (frac, frac), (_fr(dec), dec)
    if random.random() < 0.5:
        sym = _sym(fv, dv)
    else:
        A, B = B, A
        sym = _sym(dv, fv)
    hint = ('Écris la fraction sous forme de nombre décimal, puis compare les deux nombres décimaux.',
            'Write the fraction as a decimal, then compare the two decimals.')
    steps = (conv[0] + steps_c[0], conv[1] + steps_c[1])
    return _cmp_result(A, B, sym, hint, steps)
