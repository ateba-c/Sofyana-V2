"""
decimals_plus.py — WP3 of the curriculum upgrade (docs/curriculum/PLAN.md §4).

  g4_decimal_grid_gen          G4  10×10 grid / tenth strip / money ↔ decimal (041, 042)
  g4_decimal_equivalence_gen   G4  0,5 = 0,50 · 12 dixièmes = 1,2 (044, 046)
  g4_decimal_number_line_gen   G4  decimals between two whole numbers (047)
  g6_decimal_number_line_gen   G6  decimals between two decimals (048)
  g4_round_decimal_gen         G4  round to the unit / tenth (050)
  g5_times_power_of_ten_gen    G5  × and ÷ by 10, 100, 1000 (122)
  g5_estimate_decimal_gen      G5  estimate sums, products, quotients (118, 119)
  g5_decimal_story_gen         G5  +, −, ×, ÷ stories with decimals (075–078)
  g6_percent_gen               G6  fraction ↔ decimal ↔ percentage (034, 053, 127–129, 131)
  g6_choose_notation_gen       G6  which notation suits the context (130)
  fraction_to_decimal_gen      G3/4 rewrite: tenths AND hundredths (052)

All decimals are built from integers (value = k / 10**p) so nothing is ever a
float rounding artefact. French labels use a decimal comma, English a point.
"""
import random
from fractions import Fraction

from quiz import illustrations as ill
from .kit import mc, typed, match, frac
from . import scenarios as sc


def D(k, p):
    """k / 10**p as (fr, en) strings with exactly p decimals (p = 0 → integer)."""
    neg = k < 0
    k = abs(k)
    s = str(k) if p == 0 else f'{k // 10 ** p}.{k % 10 ** p:0{p}d}'
    s = ('-' if neg else '') + s
    return s.replace('.', ','), s


def _pad(k, p, spread=9):
    """Plausible nearby decimal (never ≤ 0) for padding a choice list."""
    def pad():
        return D(max(1, k + random.choice([i for i in range(-spread, spread + 1) if i])), p)
    return pad


def Dfr(k, p):
    return D(k, p)[0]


def Dtrim(k, p):
    """Like D but without trailing zeros (0,50 → 0,5)."""
    while p > 0 and k % 10 == 0:
        k //= 10
        p -= 1
    return D(k, p)


# ── G4 · Decimal grid / money ────────────────────────────────────────────────

def g4_decimal_grid_gen(level='medium'):
    variant = 'tenths' if level == 'easy' else 'hundredths' if level == 'medium' else random.choice(['hundredths', 'more_than_one'])
    if variant == 'tenths':
        k = random.randint(1, 9)
        shape = ill.hundred_grid(k, size=1, color=ill.TEAL)
        correct = D(k, 1)
        distr = [(D(k, 2), 'place', 'Each part is one TENTH of the strip.', 'Chaque case est un DIXIÈME de la bande.'),
                 ((str(k), str(k)), 'whole', 'The whole strip is 1: the coloured part is less than 1.', 'La bande entière vaut 1 : la partie coloriée est plus petite que 1.'),
                 (D(10 - k, 1), 'complement', 'Count the coloured parts, not the white ones.', 'Compte les cases coloriées, pas les blanches.'),
                 (D(k + 1, 1) if k < 9 else D(k - 2, 1), 'miscount', 'Count the coloured parts again.', 'Recompte les cases coloriées.')]
        return mc(('La bande entière vaut 1. Quel nombre décimal représente la partie coloriée ?',
                   'The whole strip is 1. Which decimal number shows the coloured part?'),
                  correct, distr,
                  ('La bande a 10 cases égales : chaque case est un dixième de la bande.', 'The strip has 10 equal parts: each part is one tenth of the strip.'),
                  ([f'{k} case{"s" if k > 1 else ""} sur 10 = {k}/10 = {correct[0]}'],
                   [f'{k} part{"s" if k > 1 else ""} out of 10 = {k}/10 = {correct[1]}']),
                  shape=shape, pad=_pad(k, 1, 4))
    if variant == 'hundredths':
        k = random.randint(1, 99) if level != 'hard' else random.choice([random.randint(1, 9), random.randint(11, 99)])
        if k % 10 == 0:
            k += random.randint(1, 9) if k < 90 else -3
        shape = ill.hundred_grid(k, color=ill.BLUE)
        correct = D(k, 2)
        rev = int(str(k).zfill(2)[::-1])
        distr = [(D(k, 1) if k < 100 and k // 10 else D(k, 3), 'place', 'Each small square is one HUNDREDTH.', 'Chaque petit carré est un CENTIÈME.'),
                 ((str(k), str(k)), 'whole', 'The whole grid is 1.', 'Le quadrillage entier vaut 1.'),
                 (D(100 - k, 2), 'complement', 'Count the coloured squares, not the white ones.', 'Compte les carrés coloriés, pas les blancs.'),
                 (D(rev, 2) if rev != k else D(k + 10, 2), 'swapped', 'Tenths = full rows, hundredths = the extra squares.', 'Dixièmes = lignes complètes, centièmes = les carrés en plus.'),
                 (D(k, 3), 'place', 'Each small square is one HUNDREDTH.', 'Chaque petit carré est un CENTIÈME.')]
        return mc(('Le quadrillage entier vaut 1. Quel nombre décimal représente la partie coloriée ?',
                   'The whole grid is 1. Which decimal number shows the coloured part?'),
                  correct, distr,
                  ('Une ligne = 0,1 (un dixième) ; un petit carré = 0,01 (un centième).', 'One row = 0.1 (a tenth); one small square = 0.01 (a hundredth).'),
                  _grid_explanation(k, correct),
                  shape=shape, pad=_pad(k, 2))
    # More than one whole: a full grid plus a partly coloured one (1,47).
    k = random.randint(1, 99)
    if k % 10 == 0:
        k += random.randint(1, 9) if k < 90 else -3
    ans = D(100 + k, 2)
    line_fr, line_en = _grid_explanation(k, D(k, 2))
    return typed(('Chaque quadrillage entier vaut 1. Écris en nombre décimal la partie coloriée des deux quadrillages.',
                  'Each whole grid is 1. Write the coloured part of the two grids as a decimal number.'),
                 list(dict.fromkeys(ans)), 'decimal',
                 ('Un quadrillage complet = 1 unité. Dans l’autre, une ligne = 0,1 et un petit carré = 0,01.',
                  'A full grid = 1 one. In the other grid, a row = 0.1 and a small square = 0.01.'),
                 (['Le premier quadrillage est complet : 1 unité.', line_fr[0], f'1 + {D(k, 2)[0]} = {ans[0]}'],
                  ['The first grid is full: 1 one.', line_en[0], f'1 + {D(k, 2)[1]} = {ans[1]}']),
                 shape=[ill.hundred_grid(100, color=ill.BLUE), ill.hundred_grid(k, color=ill.BLUE)])


def _plural(n, word):
    return f'{n} {word}' + ('s' if n > 1 else '')


def _grid_explanation(k, correct):
    """« 4 lignes = 4 dixièmes, 1 carré = 1 centième » with agreement; a zero part is left out."""
    t, c = divmod(k, 10)
    fr, en = [], []
    if t:
        fr.append(f'{_plural(t, "ligne")} = {_plural(t, "dixième")}')
        en.append(f'{_plural(t, "row")} = {_plural(t, "tenth")}')
    if c:
        fr.append(f'{_plural(c, "carré")} = {_plural(c, "centième")}')
        en.append(f'{_plural(c, "square")} = {_plural(c, "hundredth")}')
    return ([', '.join(fr) + f' = {correct[0]}'], [', '.join(en) + f' = {correct[1]}'])


# ── G4 · Equivalent decimal writings ─────────────────────────────────────────

def _equiv_pair():
    kind = random.choice(['zeros', 'tenths', 'hundredths', 'mixed'])
    if kind == 'zeros':
        k = random.randint(1, 9)
        w = random.randint(0, 9)
        return (Dfr(w * 10 + k, 1), D(w * 10 + k, 1)[1]), (Dfr(w * 100 + k * 10, 2), D(w * 100 + k * 10, 2)[1])
    if kind == 'tenths':
        t = random.randint(11, 49)
        return (f'{t} dixièmes', f'{t} tenths'), D(t, 1)
    if kind == 'hundredths':
        h = random.randint(101, 499)
        return (f'{h} centièmes', f'{h} hundredths'), D(h, 2)
    u, t, h = random.randint(1, 9), random.randint(0, 9), random.randint(1, 9)

    def w(n, fr, en):
        return f'{n} {fr}' + ('s' if n > 1 else ''), f'{n} {en}' + ('s' if n > 1 else '')
    parts = [w(u, 'unité', 'one')] + ([w(t, 'dixième', 'tenth')] if t else []) + [w(h, 'centième', 'hundredth')]
    return (' '.join(x[0] for x in parts), ' '.join(x[1] for x in parts)), D(u * 100 + t * 10 + h, 2)


def g4_decimal_equivalence_gen(level='medium'):
    if level == 'easy' or random.random() < 0.4:
        k = random.randint(1, 9)
        w = random.randint(0, 9)
        target = D(w * 10 + k, 1)
        correct = D(w * 100 + k * 10, 2)
        distr = [(D(w * 100 + k, 2), 'zero_inside', f'A zero in the tenths place changes the value: {D(w * 100 + k, 2)[1]} ≠ {target[1]}.', f'Un zéro aux dixièmes change la valeur : {D(w * 100 + k, 2)[0]} ≠ {target[0]}.'),
                 (D(w * 1000 + k, 3), 'zero_inside', 'Only zeros added at the END keep the value.', 'Seuls les zéros ajoutés à la FIN gardent la valeur.'),
                 # with w = 0 the swap « k,0 » equals the no-point distractor « k »: skip it
                 ((D(k * 10 + w, 1) if k != w else D(w * 10 + k + 1, 1), 'swapped', 'Keep each digit in its place.', 'Garde chaque chiffre à sa place.') if w else None),
                 ((f'{w}{k}', f'{w}{k}') if w else (f'{k}', f'{k}'), 'no_point', 'Removing the decimal point changes the value.', 'Enlever la virgule change la valeur.'),
                 (D(w * 10 + k, 2), 'shift', 'Compare tenths with tenths.', 'Compare les dixièmes avec les dixièmes.')]
        return mc((f'Quel nombre est égal à **{target[0]}** ?', f'Which number is equal to **{target[1]}**?'),
                  correct, distr,
                  (f'Lis chaque nombre en dixièmes et en centièmes : {target[0]}, c’est combien de centièmes ?',
                   f'Read each number in tenths and in hundredths: how many hundredths is {target[1]}?'),
                  ([f'{k} dixième{"s" if k > 1 else ""} = {k * 10} centièmes', f'{target[0]} = {correct[0]}'],
                   [f'{k} tenth{"s" if k > 1 else ""} = {k * 10} hundredths', f'{target[1]} = {correct[1]}']),
                  pad=_pad(w * 100 + k * 10, 2, 30))
    pairs, seen = [], set()
    while len(pairs) < (3 if level == 'medium' else 4):
        left, right = _equiv_pair()
        if right[0] in seen or left[0] in seen:
            continue
        seen.update({right[0], left[0]})
        pairs.append((left, right))
    return match(('Associe chaque écriture au nombre décimal égal.', 'Match each writing to the equal decimal number.'),
                 pairs,
                 ('10 dixièmes = 1 unité ; 10 centièmes = 1 dixième.', '10 tenths = 1 one; 10 hundredths = 1 tenth.'),
                 ([f'{l[0]} = {r[0]}' for l, r in pairs], [f'{l[1]} = {r[1]}' for l, r in pairs]))


# ── G4 / G6 · Decimals on a number line ──────────────────────────────────────

def g4_decimal_number_line_gen(level='medium'):
    a = random.randint(0, 9)
    t = random.randint(1, 9)
    k = a * 10 + t
    if level == 'hard':
        shape = ill.number_line([D(a, 0), D(a + 1, 0)], minor=10, point=t)
    elif level == 'medium':
        shape = ill.number_line([D(a, 0), D(a + 1, 0), D(a + 2, 0)], minor=10, point=t)
    else:
        shape = ill.number_line([D(a, 0), D(a + 1, 0)], minor=10, point=t)
    correct = D(k, 1)
    distr = [(D(k + 1, 1) if t < 9 else D(k - 2, 1), 'miscount', 'Count the small ticks from the whole number again.', 'Recompte les petites graduations à partir de l’entier.'),
             (D(k - 1, 1) if t > 1 else D(k + 2, 1), 'miscount', 'Count the small ticks from the whole number again.', 'Recompte les petites graduations à partir de l’entier.'),
             (D(a * 100 + t, 2), 'place', 'Each small tick is one tenth (0.1).', 'Chaque petite graduation vaut un dixième (0,1).'),
             ((D((a + 1) * 10 - t, 1), 'from_right', 'Count from the left whole number.', 'Compte à partir de l’entier de gauche.') if 10 - t != t else
              (D(k + 3, 1), 'miscount', 'Count the small ticks from the whole number again.', 'Recompte les petites graduations à partir de l’entier.')),
             ((str(t), str(t)), 'whole', f'The point is between {a} and {a + 1}.', f'Le point est entre {a} et {a + 1}.')]
    return mc(('Quel nombre décimal se trouve au point « ? » ?', 'Which decimal number is at the “?” point?'),
              correct, distr,
              ('L’unité est partagée en 10 : chaque petite graduation vaut 0,1.', 'Each unit is split into 10: each small tick is 0.1.'),
              ([f'{a} + {t} × 0,1 = {correct[0]}'], [f'{a} + {t} × 0.1 = {correct[1]}']),
              shape=shape, pad=_pad(k, 1, 4))


def g6_decimal_number_line_gen(level='medium'):
    if level == 'easy':
        start = random.randint(1, 98)            # in tenths: e.g. 23 → 2,3
        h = random.randint(1, 9)
        shape = ill.number_line([D(start, 1), D(start + 1, 1)], minor=10, point=h)
        k, p = start * 10 + h, 2
        step = ('0,01', '0.01')
    else:
        start = random.randint(10, 989)          # in hundredths: 2,35
        h = random.randint(1, 9)
        if level == 'medium':
            shape = ill.number_line([D(start, 2), D(start + 1, 2)], minor=10, point=h)
            k, p = start * 10 + h, 3
            step = ('0,001', '0.001')
        else:
            start = random.randint(1, 98)
            h = random.choice([i for i in range(1, 20) if i != 10])     # tick 10 carries a label
            shape = ill.number_line([D(start, 1), D(start + 1, 1), D(start + 2, 1)], minor=10, point=h)
            k, p = start * 10 + h, 2
            step = ('0,01', '0.01')
    correct = D(k, p)
    m = k % 10                                   # small ticks after the nearest label on the left
    left = D((k - m) // 10, p - 1)               # exactly as written on the line
    distr = [(D(k + 1, p), 'miscount', 'Count the small ticks again.', 'Recompte les petites graduations.'),
             (D(k - 1, p), 'miscount', 'Count the small ticks again.', 'Recompte les petites graduations.'),
             (D(k, p + 1) if p < 3 else D(k * 10 + 1, p + 1), 'place', f'Each small tick is {step[1]}.', f'Chaque petite graduation vaut {step[0]}.'),
             ((D(k // 10 * 10 + 10 - (k % 10), p), 'from_right', 'Count from the left mark.', 'Compte à partir du repère de gauche.') if k % 10 != 5 else
              (D(k + 2, p), 'miscount', 'Count the small ticks again.', 'Recompte les petites graduations.')),
             (D(k + 10, p), 'big_step', 'A small tick is ten times smaller than the gap between labels.', 'Une petite graduation est dix fois plus petite que l’écart entre les nombres écrits.')]
    return mc(('Quel nombre décimal se trouve au point « ? » ?', 'Which decimal number is at the “?” point?'),
              correct, distr,
              (f'Entre deux nombres écrits, il y a 10 petites graduations : chacune vaut {step[0]}.',
               f'Between two labelled numbers there are 10 small ticks: each is {step[1]}.'),
              ([f'Chaque petite graduation vaut {step[0]}.',
                f'De {left[0]} au point « ? », il y a {m} graduation{"s" if m > 1 else ""} : {left[0]} + {m} × {step[0]} = {correct[0]}',
                f'Réponse : {correct[0]}'],
               [f'Each small tick is {step[1]}.',
                f'From {left[1]} to the “?” point there {"are" if m > 1 else "is"} {m} tick{"s" if m > 1 else ""}: {left[1]} + {m} × {step[1]} = {correct[1]}',
                f'Answer: {correct[1]}']),
              shape=shape, pad=_pad(k, p, 5))


# ── G4 · Rounding & truncating ───────────────────────────────────────────────

_PLACE = {0: ("à l'unité près", 'to the nearest whole number'), 1: ('au dixième près', 'to the nearest tenth'),
          2: ('au centième près', 'to the nearest hundredth')}


def g4_round_decimal_gen(level='medium'):
    # Grade 4 (2nd cycle) works with tenths and hundredths only: no thousandths and
    # no truncation. Hard rounds hundredths numbers in the tricky cases (a 5 that
    # decides, a carry into the next whole number: 19,96 → 20,0).
    if level == 'easy':
        p, to = 1, 0
    else:
        p, to = 2, random.choice([0, 1])
    k = random.randint(10 ** p, 99 * 10 ** p)
    if level == 'hard':
        k = random.randint(100, 9_999) if random.random() < 0.5 else random.randint(1, 99) * 100 + random.randint(90, 99)
        if random.random() < 0.4:                     # the deciding digit is exactly 5
            k = k - k % 10 ** (p - to) + 5 * 10 ** (p - to - 1) + (random.randint(0, 9) if to == 0 else 0)
    if k % 10 == 0:
        k += random.randint(1, 9)
    f = 10 ** (p - to)
    down = k // f
    up = down + 1
    res = down if (k % f) * 2 < f else up
    place = _PLACE[to]
    ans = D(res, to)
    digit = (k // 10 ** (p - to - 1)) % 10          # the digit just right of the rounding place
    name = {1: ('dixièmes', 'tenths'), 2: ('centièmes', 'hundredths')}[to + 1]
    why = (('c’est 5 ou plus, on arrondit vers le haut', 'that is 5 or more, so round up') if digit >= 5 else
           ('c’est moins que 5, on arrondit vers le bas', 'that is less than 5, so round down'))
    expl = ([f'{Dfr(k, p)} est entre {Dfr(down, to)} et {Dfr(up, to)}', f'Le chiffre des {name[0]} est {digit} : {why[0]}.', f'{Dfr(k, p)} → {ans[0]}'],
            [f'{D(k, p)[1]} is between {D(down, to)[1]} and {D(up, to)[1]}', f'The {name[1]} digit is {digit}: {why[1]}.', f'{D(k, p)[1]} → {ans[1]}'])
    return typed((f'Arrondis **{Dfr(k, p)}** {place[0]}.', f'Round **{D(k, p)[1]}** {place[1]}.'),
                 list(dict.fromkeys(ans)), 'decimal',
                 ('Regarde le chiffre juste à droite de la position : 5 ou plus → on arrondit vers le haut.', 'Look at the digit just to the right: 5 or more → round up.'),
                 expl)


# ── G5 · × and ÷ by 10, 100, 1000 ────────────────────────────────────────────

def g5_times_power_of_ten_gen(level='medium'):
    e = random.choice([1, 2]) if level == 'easy' else random.choice([1, 2, 3])
    p = random.choice([1, 2]) if level != 'hard' else random.choice([1, 2, 3])
    k = random.randint(10 ** p + 1, 99 * 10 ** p)
    if k % 10 == 0:
        k += 3
    times = random.random() < (0.6 if level == 'easy' else 0.5)
    factor = 10 ** e
    if not times and p + e > 3:          # results stay within thousandths (primary limit)
        p = 3 - e
        k = random.randint(10 ** p + 1, 99 * 10 ** p) if p else random.randint(12, 999)
        if k % 10 == 0:
            k += 3
    if times:
        res_k, res_p = k * factor, p
        op = '×'
    else:
        res_k, res_p = k, p + e
        op = '÷'
    ans = Dtrim(res_k, res_p)
    return typed((f'Calcule : **{Dfr(k, p)} {op} {factor}**', f'Calculate: **{D(k, p)[1]} {op} {factor}**'),
                 list(dict.fromkeys(ans)), 'decimal',
                 ((f'× {factor} : chaque chiffre prend une valeur {factor} fois plus grande (la virgule se déplace de {e} rang{"s" if e > 1 else ""} vers la droite).',
                   f'× {factor}: every digit becomes {factor} times bigger (the point moves {e} place{"s" if e > 1 else ""} right).') if times else
                  (f'÷ {factor} : chaque chiffre prend une valeur {factor} fois plus petite (la virgule avance de {e} rang{"s" if e > 1 else ""} vers la gauche).',
                   f'÷ {factor}: every digit becomes {factor} times smaller (the point moves {e} place{"s" if e > 1 else ""} left).')),
                 ([f'{Dfr(k, p)} {op} {factor} = {ans[0]}'], [f'{D(k, p)[1]} {op} {factor} = {ans[1]}']))


# ── G5 · Estimate decimal results ────────────────────────────────────────────

def _round_half_up(num, den):
    """num / den rounded to the nearest whole, halves up (school rounding, not banker's)."""
    return (2 * num + den) // (2 * den)


def _far_pad(est, exact, gap):
    def pad():
        while True:
            v = est + random.choice([-6, -5, 5, 6, 7, 8, 9, 10])
            if v > 0 and abs(v - exact) > gap:
                return str(v)
    return pad


def _value(label):
    fr = label[0] if isinstance(label, tuple) else label
    return Fraction(fr.replace(',', '.'))


def g5_estimate_decimal_gen(level='medium'):
    ops = ['+', '−'] if level == 'easy' else ['+', '−', '×'] if level == 'medium' else ['×', '÷', '+']
    op = random.choice(ops)
    if op in '+−':
        a, b = random.randint(110, 980), random.randint(110, 980)      # hundredths: 1,10 … 9,80
        if op == '−' and a < b:
            a, b = b, a
        ra, rb = _round_half_up(a, 100), _round_half_up(b, 100)
        est = ra + rb if op == '+' else ra - rb
        if est <= 0:
            a += 300
            ra = _round_half_up(a, 100)
            est = ra - rb
        prompt_nums = (Dfr(a, 2), Dfr(b, 2), D(a, 2)[1], D(b, 2)[1])
        exact = Fraction(a + b if op == '+' else a - b, 100)
    elif op == '×':
        a, b = random.randint(15, 99), random.randint(2, 9)            # a in tenths: 1,5 … 9,9 × whole
        ra, rb = _round_half_up(a, 10), b
        est = ra * rb
        prompt_nums = (Dfr(a, 1), str(b), D(a, 1)[1], str(b))
        exact = Fraction(a * b, 10)
    else:
        q, b = random.randint(2, 12), random.randint(2, 9)
        a = q * b * 10 + random.choice([-3, -2, 2, 3])                  # tenths, close to a multiple of b
        ra, rb = _round_half_up(a, 10), b
        est = _round_half_up(ra, rb)
        prompt_nums = (Dfr(a, 1), str(b), D(a, 1)[1], str(b))
        exact = Fraction(a, 10 * b)
    distr = [(str(est * 10), 'decimal_place', 'Check where the decimal point goes: is that a sensible size?', 'Vérifie la place de la virgule : est-ce une grandeur raisonnable ?'),
             (D(est, 1), 'decimal_place', 'Check where the decimal point goes: is that a sensible size?', 'Vérifie la place de la virgule : est-ce une grandeur raisonnable ?'),
             (str(est + 2), 'far', 'Round each number to the nearest whole first.', 'Arrondis d’abord chaque nombre à l’unité.'),
             (str(max(1, est - 2)) if est > 2 else str(est + 3), 'far', 'Round each number to the nearest whole first.', 'Arrondis d’abord chaque nombre à l’unité.'),
             (str(est + 1), 'close', 'Round to the NEAREST whole number.', 'Arrondis à l’unité la PLUS PROCHE.'),
             (str(est - 1) if est > 1 else None, 'close', 'Round to the NEAREST whole number.', 'Arrondis à l’unité la PLUS PROCHE.'),
             (str(est + 3), 'far', 'Round each number to the nearest whole first.', 'Arrondis d’abord chaque nombre à l’unité.'),
             (str(est + 4), 'far', 'Round each number to the nearest whole first.', 'Arrondis d’abord chaque nombre à l’unité.')]
    # The key must be the choice closest to the exact result: drop any distractor that is as close or closer.
    gap = abs(est - exact)
    distr = [t for t in distr if t[0] is not None and abs(_value(t[0]) - exact) > gap]
    lines = ([f'{prompt_nums[0]} ≈ {ra}'] + ([f'{prompt_nums[1]} ≈ {rb}'] if op in '+−' else []),
             [f'{prompt_nums[2]} ≈ {ra}'] + ([f'{prompt_nums[3]} ≈ {rb}'] if op in '+−' else []))
    return mc((f'Sans calculer exactement, quelle est la meilleure **estimation** de **{prompt_nums[0]} {op} {prompt_nums[1]}** ?',
               f'Without calculating exactly, what is the best **estimate** of **{prompt_nums[2]} {op} {prompt_nums[3]}**?'),
              str(est), distr,
              ('Arrondis chaque nombre décimal à l’unité, puis calcule mentalement.', 'Round each decimal to the nearest whole number, then calculate mentally.'),
              (lines[0] + [f'{ra} {op} {rb} ≈ {est}'], lines[1] + [f'{ra} {op} {rb} ≈ {est}']),
              pad=_far_pad(est, exact, gap))


# ── G5 · Decimal word problems ───────────────────────────────────────────────

_ITEMS = [('un cahier', 'a notebook'), ('un jus', 'a juice'), ('une règle', 'a ruler'), ('un crayon', 'a pencil'),
          ('une gomme', 'an eraser'), ('un muffin', 'a muffin')]


def g5_decimal_story_gen(level='medium'):
    who, g = random.choice(sc.ACTORS)
    il = sc.pronoun_fr(g).capitalize()
    he = sc.pronoun_en(g).capitalize()
    kind = random.choice(['total', 'change', 'compare'] if level == 'easy' else ['total', 'change', 'unit', 'many', 'compare'])
    if kind == 'total':
        (i1, i2) = random.sample(_ITEMS, 2)
        a, b = random.randint(105, 899), random.randint(105, 899)
        return typed((f'{who} achète {i1[0]} à **{Dfr(a, 2)} $** et {i2[0]} à **{Dfr(b, 2)} $**. Combien paie-t-{"elle" if g == "f" else "il"} en tout ?',
                      f'{who} buys {i1[1]} for **${D(a, 2)[1]}** and {i2[1]} for **${D(b, 2)[1]}**. How much does {sc.pronoun_en(g)} pay in all?'),
                     [Dfr(a + b, 2), D(a + b, 2)[1]], 'money',
                     ('Additionne en alignant les virgules.', 'Add with the decimal points lined up.'),
                     ([f'{Dfr(a, 2)} + {Dfr(b, 2)} = {Dfr(a + b, 2)} $'], [f'{D(a, 2)[1]} + {D(b, 2)[1]} = ${D(a + b, 2)[1]}']))
    if kind == 'change':
        bill = random.choice([500, 1000, 2000])
        a = random.randint(105, bill - 55)
        return typed((f'{who} paie un article de **{Dfr(a, 2)} $** avec un billet de **{bill // 100} $**. Combien d’argent lui rend-on ?',
                      f'{who} pays for an item costing **${D(a, 2)[1]}** with a **${bill // 100}** bill. How much change does {sc.pronoun_en(g)} get?'),
                     [Dfr(bill - a, 2), D(bill - a, 2)[1]], 'money',
                     ('Monnaie = billet − prix.', 'Change = bill − price.'),
                     ([f'{bill // 100},00 − {Dfr(a, 2)} = {Dfr(bill - a, 2)} $'], [f'{bill // 100}.00 − {D(a, 2)[1]} = ${D(bill - a, 2)[1]}']))
    if kind == 'unit':
        n = random.randint(2, 9)
        unit = random.randint(35, 650)
        total = unit * n
        return typed((f'{who} paie **{Dfr(total, 2)} $** pour **{n}** muffins identiques. Combien coûte un muffin ?',
                      f'{who} pays **${D(total, 2)[1]}** for **{n}** identical muffins. How much does one muffin cost?'),
                     [Dfr(unit, 2), D(unit, 2)[1]], 'money',
                     (f'Partage le total en {n} parts égales.', f'Split the total into {n} equal parts.'),
                     ([f'{Dfr(total, 2)} ÷ {n} = {Dfr(unit, 2)} $'], [f'{D(total, 2)[1]} ÷ {n} = ${D(unit, 2)[1]}']))
    if kind == 'many':
        n = random.randint(3, 9)
        l = random.randint(12, 95)                 # tenths of a metre
        return typed((f'{who} coupe **{n}** morceaux de ruban de **{Dfr(l, 1)} m** chacun. Quelle longueur de ruban utilise-t-{"elle" if g == "f" else "il"} ?',
                      f'{who} cuts **{n}** pieces of ribbon, each **{D(l, 1)[1]} m** long. What length of ribbon does {sc.pronoun_en(g)} use?'),
                     [Dtrim(l * n, 1)[0], Dtrim(l * n, 1)[1]], 'decimal',
                     ('Multiplie comme avec des nombres entiers, puis place la virgule.', 'Multiply as with whole numbers, then place the decimal point.'),
                     ([f'{n} × {Dfr(l, 1)} = {Dtrim(l * n, 1)[0]} m'], [f'{n} × {D(l, 1)[1]} = {Dtrim(l * n, 1)[1]} m']))
    a, b = random.randint(120, 480), random.randint(120, 480)
    if a == b:
        b += 7
    other = random.choice([n for n, _ in sc.ACTORS if n != who])
    hi_, lo_ = max(a, b), min(a, b)
    return typed((f'{who} saute **{Dfr(a, 2)} m** et {other} saute **{Dfr(b, 2)} m**. Quelle est la différence entre les deux sauts ?',
                  f'{who} jumps **{D(a, 2)[1]} m** and {other} jumps **{D(b, 2)[1]} m**. What is the difference between the two jumps?'),
                 [Dtrim(hi_ - lo_, 2)[0], Dtrim(hi_ - lo_, 2)[1]], 'decimal',
                 ('Différence = le plus grand − le plus petit.', 'Difference = larger − smaller.'),
                 ([f'{Dfr(hi_, 2)} − {Dfr(lo_, 2)} = {Dtrim(hi_ - lo_, 2)[0]} m'], [f'{D(hi_, 2)[1]} − {D(lo_, 2)[1]} = {Dtrim(hi_ - lo_, 2)[1]} m']))


# ── G6 · Percentages ─────────────────────────────────────────────────────────

_NICE = [(1, 2), (1, 4), (3, 4), (1, 5), (2, 5), (3, 5), (4, 5), (1, 10), (3, 10), (7, 10), (9, 10), (1, 20), (1, 25)]


def _pct_pad(n, d):
    def pad():
        while True:
            a, b = random.randint(1, 9), random.choice([3, 6, 8, 10, 20])
            if Fraction(a, b) != Fraction(n, d) and a < b:
                return frac(a, b)
    return pad


def g6_percent_gen(level='medium'):
    variant = random.choice(['grid', 'from_frac', 'from_dec'] if level == 'easy'
                            else ['from_frac', 'from_dec', 'to_dec', 'to_frac', 'grid'] if level == 'medium'
                            else ['from_frac', 'to_frac', 'of', 'of'])
    if variant == 'grid':
        k = random.randint(1, 99)
        return typed(('Le quadrillage entier représente 100 %. Quel pourcentage est colorié ?', 'The whole grid is 100%. What percentage is coloured?'),
                     [f'{k} %', str(k)], 'integer',
                     ('Pour cent = sur cent : chaque petit carré vaut 1 %.', 'Per cent = out of a hundred: each small square is 1%.'),
                     ([f'{k} carrés sur 100 = {k} %'], [f'{k} squares out of 100 = {k}%']),
                     shape=ill.hundred_grid(k, color=ill.PURPLE))
    if variant in ('from_frac', 'to_frac'):
        n, d = random.choice(_NICE if level != 'easy' else [(1, 2), (1, 4), (3, 4), (1, 10), (7, 10)])
        pct = n * 100 // d
        if variant == 'from_frac':
            return typed((f'Écris **{frac(n, d)}** en pourcentage.', f'Write **{frac(n, d)}** as a percentage.'),
                         [f'{pct} %', str(pct)], 'integer',
                         (f'Trouve la fraction équivalente sur 100 : {frac(n, d)} = ?/100.', f'Find the equivalent fraction over 100: {frac(n, d)} = ?/100.'),
                         ([f'{frac(n, d)} = {frac(pct, 100)} = {pct} %'], [f'{frac(n, d)} = {frac(pct, 100)} = {pct}%']))
        distr = [(frac(pct, 10) if pct % 10 == 0 and frac(pct, 10) != frac(n, d) else frac(n + 1, d) if n + 1 < d else frac(n, d * 2), 'scale', 'Per cent means out of 100.', 'Pour cent veut dire sur 100.'),
                 (frac(1, pct) if pct > 1 else frac(1, 3), 'inverted', f'{pct}% = {pct}/100, then simplify.', f'{pct} % = {pct}/100, puis simplifie.'),
                 (frac(d - n, d) if d - n != n else frac(n, d + 1), 'complement', 'That is the part that is left.', 'C’est la partie qui reste.'),
                 (frac(n, d * 10), 'scale', 'Per cent means out of 100.', 'Pour cent veut dire sur 100.'),
                 (frac(pct, 1000), 'scale', 'Per cent means out of 100.', 'Pour cent veut dire sur 100.') if Fraction(pct, 1000) != Fraction(n, d * 10) else None]
        return mc((f'Quelle fraction est égale à **{pct} %** ?', f'Which fraction is equal to **{pct}%**?'),
                  frac(n, d), distr,
                  (f'{pct} % = {pct}/100 : simplifie cette fraction.', f'{pct}% = {pct}/100: simplify this fraction.'),
                  ([f'{pct} % = {frac(pct, 100)} = {frac(n, d)}'], [f'{pct}% = {frac(pct, 100)} = {frac(n, d)}']),
                  pad=_pct_pad(n, d))
    if variant in ('from_dec', 'to_dec'):
        k = random.choice([random.randint(1, 99), random.choice([5, 25, 50, 75, 10, 20])])
        if variant == 'from_dec':
            return typed((f'Écris **{Dfr(k, 2)}** en pourcentage.', f'Write **{D(k, 2)[1]}** as a percentage.'),
                         [f'{k} %', str(k)], 'integer',
                         ('0,01 = 1 % : le nombre de centièmes donne le pourcentage.', '0.01 = 1%: the number of hundredths is the percentage.'),
                         ([f'{Dfr(k, 2)} = {k} centièmes = {k} %'], [f'{D(k, 2)[1]} = {k} hundredths = {k}%']))
        ans = Dtrim(k, 2)
        return typed((f'Écris **{k} %** en nombre décimal.', f'Write **{k}%** as a decimal number.'),
                     [ans[0], ans[1]], 'decimal',
                     (f'{k} % = {k} centièmes.', f'{k}% = {k} hundredths.'),
                     ([f'{k} % = {k}/100 = {ans[0]}'], [f'{k}% = {k}/100 = {ans[1]}']))
    pct = random.choice([10, 20, 25, 50, 75, 5])
    base = random.choice([b for b in range(20, 401, 20) if b * pct % 100 == 0])
    res = base * pct // 100
    return typed((f'Combien font **{pct} % de {base}** ?', f'What is **{pct}% of {base}**?'),
                 [res], 'integer',
                 (f'{pct} % = {frac(pct, 100)} : trouve cette fraction de {base}.', f'{pct}% = {frac(pct, 100)}: find that fraction of {base}.'),
                 ([f'1 % de {base} = {base} ÷ 100', f'{pct} % de {base} = {base} × {pct} ÷ 100 = {res}'],
                  [f'1% of {base} = {base} ÷ 100', f'{pct}% of {base} = {base} × {pct} ÷ 100 = {res}']))


# ── G6 · Choose the right notation ───────────────────────────────────────────
# One situation at a time, with the SAME quantity written several ways: the child
# picks the writing people really use there (price tag, recipe, sale sign, phone
# screen…). No unit gives the match away and the hint does not list the mapping.

_SAME_FR = 'C’est la même valeur, mais ce n’est pas ainsi qu’on l’écrit ici.'
_SAME_EN = 'Same value, but that is not how it is written here.'


def _ugly_hundredths(lo, hi):
    """A number of hundredths whose fraction does not simplify to a « nice » one (2,35 = 47/20)."""
    while True:
        k = random.randint(lo, hi)
        if k % 10 and Fraction(k, 100).denominator in (20, 25, 50, 100):
            return k


def _measure(k, unit_fr, unit_en, of_fr, of_en):
    """Decimal measure k/100 (key) and the same value as fractions / percent (distractors).
    unit_en '$' is written in front ($3.88, $97/25)."""
    f = Fraction(k, 100)
    w, r = divmod(f.numerator, f.denominator)

    def en(x):
        return f'${x}' if unit_en == '$' else f'{x} {unit_en}'
    correct = (f'{Dfr(k, 2)} {unit_fr}', en(D(k, 2)[1]))
    same = [((f'{k}/100 {unit_fr}', en(f'{k}/100')), 'fraction'),
            ((f'{f.numerator}/{f.denominator} {unit_fr}', en(f'{f.numerator}/{f.denominator}')), 'fraction'),
            ((f'{w} {r}/{f.denominator} {unit_fr}', en(f'{w} {r}/{f.denominator}')), 'mixed'),
            ((f'{k} % {of_fr}', f'{k}% {of_en}'), 'percent')]
    wrong = [(lab, err, _SAME_EN, _SAME_FR) for lab, err in same]
    # k/100 already in lowest terms (1,93 = 193/100): one more choice, still the SAME value
    # (the quantity is not stated, so a different value such as 19,3 would also be defensible).
    wrong.append(((f'{k * 10}/1000 {unit_fr}', en(f'{k * 10}/1000')), 'fraction_1000', _SAME_EN, _SAME_FR))
    return correct, wrong


def _notation_item(ctx, who):
    if ctx in ('price', 'mass', 'height', 'fabric'):
        if ctx == 'price':
            item = random.choice([('d’un jus', 'a juice'), ('d’un cahier', 'a notebook'), ('d’une collation', 'a snack'), ('d’un ballon', 'a ball')])
            k = _ugly_hundredths(105, 995)
            correct, wrong = _measure(k, '$', '$', 'de 1 $', 'of $1')
            q = (f'le prix {item[0]} sur l’étiquette', f'the price of {item[1]} on the tag')
            why = ('Un prix s’écrit en dollars et en cents : avec un nombre décimal.', 'A price is written in dollars and cents: with a decimal number.')
        elif ctx == 'mass':
            k = _ugly_hundredths(105, 995)
            correct, wrong = _measure(k, 'kg', 'kg', 'd’un kilogramme', 'of a kilogram')
            q = ('la masse d’un colis affichée par la balance', 'the mass of a parcel shown on the scale')
            why = ('Une balance affiche une mesure avec un nombre décimal.', 'A scale shows a measure with a decimal number.')
        elif ctx == 'height':
            k = _ugly_hundredths(121, 169)
            correct, wrong = _measure(k, 'm', 'm', 'd’un mètre', 'of a metre')
            q = (f'la taille de {who} mesurée à l’infirmerie', f'{who}’s height measured by the school nurse')
            why = ('Une mesure de longueur s’écrit avec un nombre décimal (mètres et centimètres).', 'A length measure is written with a decimal number (metres and centimetres).')
        else:
            k = _ugly_hundredths(105, 395)
            correct, wrong = _measure(k, 'm', 'm', 'd’un mètre', 'of a metre')
            q = ('la longueur de tissu indiquée sur le reçu du magasin', 'the length of fabric printed on the store receipt')
            why = ('Une mesure de longueur s’écrit avec un nombre décimal (mètres et centimètres).', 'A length measure is written with a decimal number (metres and centimetres).')
        return q, correct, wrong, why
    if ctx == 'pizza':
        n = random.choice([1, 3, 5, 7])
        dec_ = {1: '125', 3: '375', 5: '625', 7: '875'}[n]
        correct = (f'{n}/8 de la pizza', f'{n}/8 of the pizza')
        wrong = [((f'0,{dec_} de la pizza', f'0.{dec_} of the pizza'), 'decimal', _SAME_EN, _SAME_FR),
                 ((f'{dec_[:2]},{dec_[2]} % de la pizza', f'{dec_[:2]}.{dec_[2]}% of the pizza'), 'percent', _SAME_EN, _SAME_FR),
                 ((f'{dec_}/1000 de la pizza', f'{dec_}/1000 of the pizza'), 'fraction_1000', _SAME_EN, _SAME_FR),
                 ((f'{n},8 de la pizza', f'{n}.8 of the pizza'), 'bar_as_point',
                  'The fraction bar is not a decimal point.', 'La barre de fraction n’est pas une virgule.')]
        q = (f'la part mangée par {who}, qui a pris {"une" if n == 1 else n} des 8 pointes égales d’une pizza',
             f'the part eaten by {who}, who took {"one" if n == 1 else n} of the 8 equal slices of a pizza')
        why = (f'La pizza est partagée en 8 parts égales et {who} en prend {n} : une fraction le dit exactement.',
               f'The pizza is cut into 8 equal slices and {who} takes {n}: a fraction says it exactly.')
        return q, correct, wrong, why
    if ctx == 'recipe':
        n = random.choice([1, 2])
        correct = (f'{n}/3 tasse', f'{n}/3 cup')
        rep_ = '3' if n == 1 else '6'
        approx = ('0,33', '0.33') if n == 1 else ('0,67', '0.67')
        pct = '33' if n == 1 else '67'
        wrong = [((f'0,{rep_}{rep_}{rep_}… tasse', f'0.{rep_}{rep_}{rep_}… cup'), 'decimal',
                  'A decimal never ends here: nobody measures that.', 'Ce décimal ne finit jamais : personne ne mesure ainsi.'),
                 ((f'{approx[0]} tasse', f'{approx[1]} cup'), 'approx', 'That is only an approximate value.', 'Ce n’est qu’une valeur approchée.'),
                 ((f'environ {pct} % d’une tasse', f'about {pct}% of a cup'), 'percent', 'That is only an approximate value.', 'Ce n’est qu’une valeur approchée.'),
                 ((f'0,{n} tasse', f'0.{n} cup'), 'bar_as_point', f'{n}/3 is not 0.{n}.', f'{n}/3, ce n’est pas 0,{n}.')]
        q = ('la quantité de lait dans une recette de muffins', 'the amount of milk in a muffin recipe')
        why = ('Les tasses à mesurer sont graduées en fractions (1/4, 1/3, 1/2…) : une recette écrit une fraction.',
               'Measuring cups are marked in fractions (1/4, 1/3, 1/2…): a recipe uses a fraction.')
        return q, correct, wrong, why
    if ctx == 'time':
        correct = ('3/4 h', '3/4 h')
        wrong = [(('0,75 h', '0.75 h'), 'decimal', _SAME_EN, _SAME_FR),
                 (('75 % de 1 h', '75% of 1 h'), 'percent', _SAME_EN, _SAME_FR),
                 (('0,45 h', '0.45 h'), 'minutes_as_decimal', 'An hour has 60 minutes, not 100.', 'Une heure compte 60 minutes, pas 100.'),
                 (('45/100 h', '45/100 h'), 'minutes_as_decimal', 'An hour has 60 minutes, not 100.', 'Une heure compte 60 minutes, pas 100.')]
        q = ('la durée d’une récréation de 45 minutes, dite en heure', 'the length of a 45-minute recess, said in hours')
        why = ('45 minutes, c’est trois quarts d’heure : on le dit avec une fraction.', '45 minutes is three quarters of an hour: we say it with a fraction.')
        return q, correct, wrong, why
    # percent contexts
    if ctx == 'discount':
        p = random.choice([15, 35, 45, 55, 65])
        thing_fr, thing_en, q = 'de rabais', 'off', ('le rabais écrit sur l’affiche d’un magasin', 'the discount written on a store sign')
        why = ('Les rabais s’affichent en pourcentage.', 'Discounts are shown as a percentage.')
    elif ctx == 'battery':
        p = random.choice([12, 36, 64, 72, 88])
        thing_fr, thing_en, q = 'de batterie', 'battery', ('la charge affichée par l’écran d’un téléphone', 'the charge shown on a phone screen')
        why = ('Un téléphone affiche sa charge en pourcentage.', 'A phone shows its charge as a percentage.')
    else:
        p = random.choice([20, 30, 40, 60, 70, 80])
        thing_fr, thing_en, q = 'de risque de pluie', 'chance of rain', ('le risque de pluie annoncé à la météo', 'the chance of rain in the weather forecast')
        why = ('La météo annonce le risque de pluie en pourcentage.', 'The forecast gives the chance of rain as a percentage.')
    f = Fraction(p, 100)
    correct = (f'{p} % {thing_fr}', f'{p}% {thing_en}')
    wrong = [((f'{f.numerator}/{f.denominator} {thing_fr}', f'{f.numerator}/{f.denominator} {thing_en}'), 'fraction', _SAME_EN, _SAME_FR),
             ((f'{Dtrim(p, 2)[0]} {thing_fr}', f'{Dtrim(p, 2)[1]} {thing_en}'), 'decimal', _SAME_EN, _SAME_FR),
             ((f'{p}/100 {thing_fr}', f'{p}/100 {thing_en}'), 'fraction', _SAME_EN, _SAME_FR),
             # same value again: the amount is not stated, so 3,5 % would also be a defensible discount
             ((f'{p * 10}/1000 {thing_fr}', f'{p * 10}/1000 {thing_en}'), 'fraction_1000', _SAME_EN, _SAME_FR)]
    return q, correct, wrong, why


def g6_choose_notation_gen(level='medium'):
    who = random.choice(sc.ACTORS)[0]
    pool = ['price', 'mass', 'height', 'pizza', 'recipe', 'discount', 'battery']
    if level != 'easy':
        pool += ['fabric', 'rain']
    if level == 'hard':                 # contexts where the « obvious » unit misleads
        pool += ['time', 'time', 'recipe', 'pizza']
    ctx = random.choice(pool)
    q, correct, wrong, why = _notation_item(ctx, who)
    return mc((f'Quelle écriture convient le mieux pour **{q[0]}** ?',
               f'Which way of writing it is the most suitable for **{q[1]}**?'),
              correct, wrong,
              ('Pense à la façon dont on l’écrit dans la vraie vie : qu’est-ce qu’on voit le plus souvent à cet endroit ?',
               'Think of how it is written in real life: what do you usually see there?'),
              ([why[0], f'Réponse : {correct[0]}'], [why[1], f'Answer: {correct[1]}']))


# ── G3/G4 · Fraction → decimal (rewrite: tenths and hundredths) ─────────────

def fraction_to_decimal_gen(level='easy'):
    if level == 'easy':
        n, d = random.randint(1, 9), 10
    elif level == 'medium':
        n, d = random.choice([(random.randint(1, 9), 10), (random.randint(1, 99), 100), (random.randint(1, 9), 100)])
    else:
        n, d = random.choice([(random.randint(11, 29), 10), (random.randint(101, 299), 100), (1, 2), (1, 4), (3, 4), (2, 5), (3, 5)])
    f = Fraction(n, d)
    if 100 % f.denominator == 0:
        k100 = f.numerator * (100 // f.denominator)
    else:
        k100 = n * 100 // d
    correct = Dtrim(k100, 2)
    if d == 10:
        second = ((str(n), str(n)), 'no_point', 'Tenths are smaller than 1: write them after the decimal point.', 'Les dixièmes sont plus petits que 1 : écris-les après la virgule.')
    elif d == 100:
        second = (D(n, 1), 'place', 'Tenths: 1 digit after the decimal point; hundredths: 2 digits.', 'Dixièmes : 1 chiffre après la virgule ; centièmes : 2 chiffres.')
    else:
        second = (D(d, 1), 'denominator', 'The denominator is not the decimal part: rewrite the fraction over 10 or 100.', 'Le dénominateur n’est pas la partie décimale : réécris la fraction sur 10 ou sur 100.')
    distr = [(D(n, 3) if d == 100 else D(n, 2), 'place', 'Tenths: 1 digit after the decimal point; hundredths: 2 digits.', 'Dixièmes : 1 chiffre après la virgule ; centièmes : 2 chiffres.'),
             second,
             ((f'{n},{d}', f'{n}.{d}'), 'concat', 'The fraction bar is not a decimal point.', 'La barre de fraction n’est pas une virgule.'),
             ((f'{d},{n}', f'{d}.{n}'), 'concat', 'The fraction bar is not a decimal point.', 'La barre de fraction n’est pas une virgule.'),
             (Dtrim(k100 + 10, 2), 'close', 'Check the tenths digit.', 'Vérifie le chiffre des dixièmes.')]
    return mc((f'La fraction **{frac(n, d)}** s’écrit aussi :', f'The fraction **{frac(n, d)}** can also be written as:'),
              correct, distr,
              ('Écris la fraction sur 10 ou sur 100, puis lis les dixièmes ou les centièmes.', 'Write the fraction over 10 or 100, then read the tenths or hundredths.'),
              _f2d_explanation(n, d, k100, correct),
              pad=_pad(k100, 2, 20))


def _f2d_explanation(n, d, k100, correct):
    """148/100 → « 148 centièmes = 1 unité et 48 centièmes = 1,48 » (no « 148/100 = 148/100 »)."""
    if d == 10:
        return ([f'{frac(n, d)} = {n} dixième{"s" if n > 1 else ""} = {correct[0]}'],
                [f'{frac(n, d)} = {n} tenth{"s" if n > 1 else ""} = {correct[1]}'])
    head_fr = [] if d == 100 else [f'{frac(n, d)} = {frac(k100, 100)}']
    head_en = [] if d == 100 else [f'{frac(n, d)} = {frac(k100, 100)}']
    u, c = divmod(k100, 100)
    if u:
        body_fr = f'{k100} centièmes = {u} unité{"s" if u > 1 else ""} et {c} centième{"s" if c > 1 else ""} = {correct[0]}'
        body_en = f'{k100} hundredths = {u} one{"s" if u > 1 else ""} and {c} hundredth{"s" if c != 1 else ""} = {correct[1]}'
    else:
        body_fr = f'{k100} centième{"s" if k100 > 1 else ""} = {correct[0]}'
        body_en = f'{k100} hundredth{"s" if k100 != 1 else ""} = {correct[1]}'
    return head_fr + [body_fr], head_en + [body_en]
