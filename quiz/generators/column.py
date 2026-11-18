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
