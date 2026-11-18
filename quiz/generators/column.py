"""
Worked column arithmetic: the real steps for THESE numbers, not a generic recipe.

``add_steps(a, b)`` / ``sub_steps(a, b)`` return (steps_fr, steps_en): one line per
column, saying what is written and what is carried / borrowed.  The same pass also
computes the classic misconception answers, so distractors are only offered when
the mistake is actually possible with these numbers:

  ``add_no_carry(a, b)``        each column written mod 10, carries forgotten
  ``sub_smaller_from_larger(a, b)``  in each column the smaller digit is taken from the larger
"""

_PLACES = [('Unités', 'Ones'), ('Dizaines', 'Tens'), ('Centaines', 'Hundreds'),
           ('Unités de mille', 'Thousands'), ('Dizaines de mille', 'Ten thousands')]
# (fr singular, fr plural, en singular, en plural) for "1 centaine → 10 dizaines"
_UNITS = [('unité', 'unités', 'one', 'ones'), ('dizaine', 'dizaines', 'ten', 'tens'),
          ('centaine', 'centaines', 'hundred', 'hundreds'), ('millier', 'milliers', 'thousand', 'thousands'),
          ('dizaine de mille', 'dizaines de mille', 'ten thousand', 'ten thousands')]


def _digits(n, width):
    return [(n // 10 ** i) % 10 for i in range(width)]


def _place(i):
    return _PLACES[i] if i < len(_PLACES) else (f'Rang {i + 1}', f'Place {i + 1}')


def add_steps(a, b):
    width = max(len(str(a)), len(str(b)))
    da, db = _digits(a, width), _digits(b, width)
    fr, en, carry = [], [], 0
    for i in range(width):
        fr_p, en_p = _place(i)
        total = da[i] + db[i] + carry
        parts = [str(da[i]), str(db[i])] + (['1 (retenue)'] if carry else [])
        parts_en = [str(da[i]), str(db[i])] + (['1 (carried)'] if carry else [])
        expr_fr, expr_en = ' + '.join(parts), ' + '.join(parts_en)
        if i >= len(str(b)) and not carry and total < 10:
            fr.append(f'{fr_p} : rien à ajouter, j’écris {total}.')
            en.append(f'{en_p}: nothing to add, write {total}.')
            continue
        if total >= 10 and i < width - 1:
            fr.append(f'{fr_p} : {expr_fr} = {total} → j’écris {total % 10}, je retiens 1.')
            en.append(f'{en_p}: {expr_en} = {total} → write {total % 10}, carry 1.')
            carry = 1
        else:
            fr.append(f'{fr_p} : {expr_fr} = {total} → j’écris {total}.')
            en.append(f'{en_p}: {expr_en} = {total} → write {total}.')
            carry = 0
    return fr, en


def has_carry(a, b):
    width = max(len(str(a)), len(str(b)))
    da, db = _digits(a, width), _digits(b, width)
    carry = 0
    for i in range(width):
        total = da[i] + db[i] + carry
        carry = 1 if total >= 10 else 0
        if carry:
            return True
    return False


def add_no_carry(a, b):
    """The sum a child gets by writing every column mod 10 (carries forgotten)."""
    width = max(len(str(a)), len(str(b)))
    da, db = _digits(a, width), _digits(b, width)
    return sum(((x + y) % 10) * 10 ** i for i, (x, y) in enumerate(zip(da, db)))


def sub_steps(a, b):
    """Column subtraction a − b (a ≥ b ≥ 0) with explicit borrowing, including across zeros."""
    width = len(str(a))
    top, db = _digits(a, width), _digits(b, width)
    fr, en = [], []
    for i in range(width):
        if i == width - 1 and top[i] == 0 and db[i] == 0:
            break
        fr_p, en_p = _place(i)
        if top[i] < db[i]:
            j = i + 1
            while top[j] == 0:
                j += 1
            # Exchange down from column j to column i ("borrowing across zeros" when j > i + 1).
            chain_fr, chain_en = [], []
            for k in range(j, i, -1):
                top[k] -= 1
                top[k - 1] += 10
                chain_fr.append(f'1 {_UNITS[k][0]} contre 10 {_UNITS[k - 1][1]}')
                chain_en.append(f'1 {_UNITS[k][2]} for 10 {_UNITS[k - 1][3]}')
            fr.append(f'{fr_p} : je ne peux pas enlever {db[i]} de {top[i] - 10 if top[i] >= 10 else top[i]}. '
                      f'J’échange {", puis ".join(chain_fr)}.')
            en.append(f'{en_p}: I can’t take {db[i]} from {top[i] - 10 if top[i] >= 10 else top[i]}. '
                      f'Exchange {", then ".join(chain_en)}.')
            fr.append(f'{fr_p} : {top[i]} − {db[i]} = {top[i] - db[i]}.')
            en.append(f'{en_p}: {top[i]} − {db[i]} = {top[i] - db[i]}.')
        elif i >= len(str(b)):
            fr.append(f'{fr_p} : rien à enlever, j’écris {top[i]}.')
            en.append(f'{en_p}: nothing to take away, write {top[i]}.')
        else:
            fr.append(f'{fr_p} : {top[i]} − {db[i]} = {top[i] - db[i]}.')
            en.append(f'{en_p}: {top[i]} − {db[i]} = {top[i] - db[i]}.')
    return fr, en


def has_borrow(a, b):
    width = len(str(a))
    da, db = _digits(a, width), _digits(b, width)
    borrow = 0
    for i in range(width):
        x = da[i] - borrow
        borrow = 1 if x < db[i] else 0
        if borrow:
            return True
    return False


def sub_smaller_from_larger(a, b):
    """Classic bug: in every column subtract the smaller digit from the larger one."""
    width = len(str(a))
    da, db = _digits(a, width), _digits(b, width)
    return sum(abs(x - y) * 10 ** i for i, (x, y) in enumerate(zip(da, db)))


# ── number formatting shared by the decimal / fraction / conversion generators ──

NNBSP = ' '          # narrow no-break space: 12 345


def grp(n):
    """Whole number with French/SI digit grouping: 1000 → '1 000', 37728 → '37 728'."""
    s = str(int(n))
    out = []
    while len(s) > 3:
        out.insert(0, s[-3:])
        s = s[:-3]
    out.insert(0, s)
    return NNBSP.join(out)


def dec_str(scaled, places, keep=False):
    """scaled / 10**places as (fr, en): (3102, 2) → ('31,02', '31.02').

    Trailing decimal zeros are dropped unless ``keep`` (23,10 stays 23,10)."""
    s = str(int(scaled)).rjust(places + 1, '0')
    whole, frac = (s[:-places], s[-places:]) if places else (s, '')
    if not keep:
        frac = frac.rstrip('0')
    whole = grp(int(whole))
    if not frac:
        return whole, whole
    return f'{whole},{frac}', f'{whole}.{frac}'


def places_of(scaled, places):
    """Number of decimals actually written once trailing zeros are dropped."""
    while places and scaled % 10 == 0:
        scaled //= 10
        places -= 1
    return places


# ── decimal column work (numbers given as integers scaled by 10**places) ──────

_DEC_PLACES = [('Millièmes', 'Thousandths'), ('Centièmes', 'Hundredths'), ('Dixièmes', 'Tenths')]
_DEC_UNITS = {1: ('dixième', 'dixièmes', 'tenth', 'tenths'), 2: ('centième', 'centièmes', 'hundredth', 'hundredths'),
              3: ('millième', 'millièmes', 'thousandth', 'thousandths')}


def _dplace(i, places):
    """Column name for column i (0 = rightmost) when the numbers have ``places`` decimals."""
    if i < places:
        return _DEC_PLACES[3 - (places - i)]
    return _place(i - places)


def _dunit(i, places):
    if i < places:
        return _DEC_UNITS[places - i]
    k = i - places
    return _UNITS[k] if k < len(_UNITS) else _UNITS[-1]


def _width(n, places):
    return max(len(str(n)), places + 1)


def dec_add_steps(a, b, places):
    """Column addition of a and b (both scaled by 10**places), one line per column."""
    la, lb = _width(a, places), _width(b, places)
    width = max(la, lb)
    da, db = _digits(a, width), _digits(b, width)
    fr, en, carry = [], [], 0
    for i in range(width):
        fr_p, en_p = _dplace(i, places)
        present = ([da[i]] if i < la else []) + ([db[i]] if i < lb else [])
        total = sum(present) + carry
        if len(present) == 1 and not carry:
            fr.append(f'{fr_p} : rien à ajouter, j’écris {total}.')
            en.append(f'{en_p}: nothing to add, write {total}.')
            continue
        parts = [str(x) for x in present]
        expr_fr = ' + '.join(parts + (['1 (retenue)'] if carry else []))
        expr_en = ' + '.join(parts + (['1 (carried)'] if carry else []))
        if total >= 10 and i < width - 1:
            fr.append(f'{fr_p} : {expr_fr} = {total} → j’écris {total % 10}, je retiens 1.')
            en.append(f'{en_p}: {expr_en} = {total} → write {total % 10}, carry 1.')
            carry = 1
        else:
            fr.append(f'{fr_p} : {expr_fr} = {total} → j’écris {total}.')
            en.append(f'{en_p}: {expr_en} = {total} → write {total}.')
            carry = 0
    return fr, en


def dec_sub_steps(a, b, places):
    """Column subtraction a − b (a ≥ b, both scaled by 10**places) with explicit exchanges."""
    width = _width(a, places)
    lb = _width(b, places)
    top, db = _digits(a, width), _digits(b, width)
    fr, en = [], []
    for i in range(width):
        if i == width - 1 and i > places and top[i] == 0 and db[i] == 0:
            break
        fr_p, en_p = _dplace(i, places)
        if top[i] < db[i]:
            j = i + 1
            while top[j] == 0:
                j += 1
            chain_fr, chain_en = [], []
            for k in range(j, i, -1):
                top[k] -= 1
                top[k - 1] += 10
                chain_fr.append(f'1 {_dunit(k, places)[0]} contre 10 {_dunit(k - 1, places)[1]}')
                chain_en.append(f'1 {_dunit(k, places)[2]} for 10 {_dunit(k - 1, places)[3]}')
            fr.append(f'{fr_p} : je ne peux pas enlever {db[i]} de {top[i] - 10}. '
                      f'J’échange {", puis ".join(chain_fr)}.')
            en.append(f'{en_p}: I can’t take {db[i]} from {top[i] - 10}. '
                      f'Exchange {", then ".join(chain_en)}.')
            fr.append(f'{fr_p} : {top[i]} − {db[i]} = {top[i] - db[i]}.')
            en.append(f'{en_p}: {top[i]} − {db[i]} = {top[i] - db[i]}.')
        elif i >= lb:
            fr.append(f'{fr_p} : rien à enlever, j’écris {top[i]}.')
            en.append(f'{en_p}: nothing to take away, write {top[i]}.')
        else:
            fr.append(f'{fr_p} : {top[i]} − {db[i]} = {top[i] - db[i]}.')
            en.append(f'{en_p}: {top[i]} − {db[i]} = {top[i] - db[i]}.')
    return fr, en


def sub_forgot_decrement(a, b):
    """Bug: the child exchanges (adds 10 to the column) but never takes 1 from the next column."""
    width = len(str(a))
    da, db = _digits(a, width), _digits(b, width)
    return sum(((x + 10 if x < y else x) - y) * 10 ** i for i, (x, y) in enumerate(zip(da, db)))


def add_no_carry_w(a, b, width):
    """add_no_carry for numbers padded to ``width`` columns (decimals: 0,5 + 0,7)."""
    da, db = _digits(a, width), _digits(b, width)
    return sum(((x + y) % 10) * 10 ** i for i, (x, y) in enumerate(zip(da, db)))


def has_carry_w(a, b, width):
    da, db = _digits(a, width), _digits(b, width)
    carry = 0
    for i in range(width):
        carry = 1 if da[i] + db[i] + carry >= 10 else 0
        if carry:
            return True
    return False


# ── multiplication with partial products ─────────────────────────────────────

def mul_steps(a, b):
    """
    (fr, en) lines computing a × b for these numbers.

    One-digit multiplier: a is split by place value (524 × 2 = 500 × 2 + 20 × 2 + 4 × 2).
    Two-digit multiplier: one partial product per digit of b (524 × 2 ; 524 × 70), then their sum.
    """
    fr, en = [], []
    if b < 10:
        parts = [int(d) * 10 ** (len(str(a)) - 1 - k) for k, d in enumerate(str(a)) if d != '0']
        if len(parts) == 1:
            line = f'{grp(a)} × {b} = {grp(a * b)}.'
            return [line], [line]
        dec = ' + '.join(grp(p) for p in parts)
        fr.append(f'Décompose {grp(a)} : {dec}.')
        en.append(f'Split {grp(a)}: {dec}.')
        line = ' ; '.join(f'{grp(p)} × {b} = {grp(p * b)}' for p in parts)
        fr.append(f'Multiplie chaque partie par {b} : {line}.')
        en.append(f'Multiply each part by {b}: {line}.')
        s = f'{" + ".join(grp(p * b) for p in parts)} = {grp(a * b)}'
        fr.append(f'Additionne : {s}.')
        en.append(f'Add: {s}.')
        return fr, en
    parts = [int(d) * 10 ** (len(str(b)) - 1 - k) for k, d in enumerate(str(b)) if d != '0']
    parts.reverse()                                   # ones first, like the written algorithm
    if len(parts) == 1:                               # 20, 30, … : × 2 then × 10
        p = parts[0]
        tens = 10 ** (len(str(p)) - 1)
        digit = p // tens
        if digit == 1:
            line = f'{grp(a)} × {grp(p)} = {grp(a * b)}.'
        else:
            line = f'{grp(a)} × {grp(p)} = {grp(a)} × {digit} × {grp(tens)} = {grp(a * digit)} × {grp(tens)} = {grp(a * b)}.'
        return [line], [line]
    split = ' + '.join(grp(p) for p in reversed(parts))
    fr.append(f'Décompose {grp(b)} : {split}.')
    en.append(f'Split {grp(b)}: {split}.')
    for p in parts:
        fr.append(f'{grp(a)} × {grp(p)} = {grp(a * p)}.')
        en.append(f'{grp(a)} × {grp(p)} = {grp(a * p)}.')
    s = f'{" + ".join(grp(a * p) for p in parts)} = {grp(a * b)}'
    fr.append(f'Additionne les produits partiels : {s}.')
    en.append(f'Add the partial products: {s}.')
    return fr, en


def mul_no_shift(a, b):
    """Bug: the tens partial product is written without shifting (a × 7 instead of a × 70)."""
    return sum(a * int(d) for d in str(b))


def mul_no_carry(a, b):
    """Bug (one-digit b): each digit product written mod 10, carries forgotten."""
    n = len(str(a))
    return sum(((int(d) * b) % 10) * 10 ** (n - 1 - k) for k, d in enumerate(str(a)))


def distinct_choices(key, candidates, n=4):
    """
    Keep at most ``n`` tagged distractors whose VALUE is positive, different from
    ``key`` (a Fraction) and from each other.  Labels may be (fr, en) pairs.
    """
    from fractions import Fraction
    from quiz.answers import parse_number
    seen, out = {Fraction(key)}, []
    for c in candidates:
        label = c[0]
        fr = label[0] if isinstance(label, (tuple, list)) else label
        v = parse_number(str(fr))
        if v is None or v <= 0 or v in seen:
            continue
        seen.add(v)
        out.append(c)
        if len(out) == n:
            break
    return out


def mul_has_carry(a, b):
    """True when a one-digit multiplier produces a carry that is not in the leftmost digit."""
    return b < 10 and any(int(d) * b >= 10 for d in str(a)[1:])
