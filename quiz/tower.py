"""
tower.py — La Tour des Nombres (Number Tower): challenges where the child *builds* the answer.

Each floor of the tower is one challenge: a target and a tray of blocks. The child picks blocks; the server checks
the construction, and every valid one counts (there are often several). Three kinds:

  sum      pick blocks that add up to the target                     (recorded under 'add')
  product  pick blocks that multiply to the target                   (recorded under 'g4-missing-factor')
  chain    from a start number, pick operations in order to reach    (recorded under 'g5-expression-for-story')
           the target (left to right, a number machine)

The generator plants one solution and adds decoy blocks; the solution is only shown after two missed checks.
Block values are shown, never the solution. A construction needs at least two blocks (one for a chain), and a block
can be used once.
"""
import random
from math import prod

R = random.randint

# (topic, emoji, label_fr, label_en, grade, kind)
TOWER_SKILLS = [
    ('add',                     '➕', 'Sommes',               'Sums',           1, 'sum'),
    ('g4-missing-factor',       '✖️', 'Produits',             'Products',       3, 'product'),
    ('g5-expression-for-story', '⚙️', 'Machine à calculer',   'Number machine', 4, 'chain'),
]
TOWER_TOPICS = {s[0]: s[5] for s in TOWER_SKILLS}
NEXT_SKILL = {'add': 'g4-missing-factor', 'g4-missing-factor': 'g5-expression-for-story'}
FLOORS = 10
MAX_CHECKS = 2


def skills_for_grade(grade):
    return [s for s in TOWER_SKILLS if not grade or s[4] <= grade]


def _distinct(n, lo, hi, avoid=()):
    out, avoid = [], set(avoid)
    while len(out) < n:
        v = R(lo, hi)
        if v not in out and v not in avoid:
            out.append(v)
    return out


def _sum(level):
    k, lo, hi, size = {'easy': (2, 1, 9, 5), 'medium': (random.choice((2, 3)), 6, 45, 6),
                       'hard': (3, 15, 350, 7)}[level]
    sol = _distinct(k, lo, hi)
    target = sum(sol)
    blocks = sol + _distinct(size - k, lo, hi, avoid=sol + [target])
    return {'target': target, 'values': blocks, 'solution': sol}


def _product(level):
    while True:
        if level == 'easy':
            sol, lo, hi, size = _distinct(2, 2, 9), 2, 9, 5
        elif level == 'medium':
            sol = _distinct(2, 3, 12) if random.random() < 0.6 else _distinct(3, 2, 5)
            lo, hi, size = 2, 12, 6
        else:
            sol, lo, hi, size = _distinct(3, 2, 12), 2, 12, 7
        target = prod(sol)
        if target <= 500:
            break
    blocks = sol + _distinct(size - len(sol), lo, hi, avoid=sol + [target, 1])
    return {'target': target, 'values': blocks, 'solution': sol}


OPS = {'+': lambda x, n: x + n, '−': lambda x, n: x - n, '×': lambda x, n: x * n,
       '÷': lambda x, n: x // n if n and x % n == 0 else None}


def apply_op(x, op):
    """One machine step; None when it is not allowed (below zero, an inexact division)."""
    sym, n = op
    y = OPS[sym](x, n)
    return y if y is not None and y >= 0 else None


def _rand_op(level, x=None):
    syms = {'easy': '+−', 'medium': '+−×', 'hard': '+−×÷'}[level]
    sym = random.choice(syms)
    if sym in '+−':
        return sym, R(1, 9) if level == 'easy' else R(2, 25)
    if sym == '×':
        return sym, R(2, 5)
    if x:                                                   # a division that works on x
        ds = [d for d in range(2, 10) if x % d == 0]
        if ds:
            return sym, random.choice(ds)
    return sym, random.choice((2, 3, 4, 5))


def _chain(level):
    steps, size = {'easy': (2, 4), 'medium': (random.choice((2, 3)), 5), 'hard': (3, 6)}[level]
    cap = {'easy': 40, 'medium': 150, 'hard': 400}[level]
    while True:
        start = R(2, 20) if level == 'easy' else R(2, 12)
        x, sol, ok = start, [], True
        for _ in range(steps):
            op = _rand_op(level, x)
            y = apply_op(x, op)
            if y is None or y == x or y > cap or op in sol:
                ok = False
                break
            sol.append(op)
            x = y
        if ok and x != start and len({o[0] for o in sol}) > 1:
            break
    decoys = []
    while len(decoys) < size - steps:
        op = _rand_op(level)
        if op not in sol and op not in decoys:
            decoys.append(op)
    return {'target': x, 'start': start, 'values': sol + decoys, 'solution': sol}


GENERATORS = {'sum': _sum, 'product': _product, 'chain': _chain}


def op_label(op):
    return f'{op[0]}{op[1]}'


def challenge(topic, level):
    """A floor: the challenge with its blocks shuffled. The solution stays on the server."""
    kind = TOWER_TOPICS[topic]
    c = GENERATORS[kind](level)
    order = list(range(len(c['values'])))
    random.shuffle(order)
    c['values'] = [c['values'][i] for i in order]
    c['kind'] = kind
    c['labels'] = [op_label(v) if kind == 'chain' else str(v) for v in c['values']]
    return c


def evaluate(c, picks):
    """What the picked blocks build: (value, steps) — value None when the construction is not allowed."""
    vals = [c['values'][i] for i in picks]
    if c['kind'] == 'sum':
        return sum(vals), []
    if c['kind'] == 'product':
        return prod(vals), []
    x, steps = c['start'], []
    for op in vals:
        x = apply_op(x, op)
        if x is None:
            return None, steps
        steps.append(x)
    return x, steps


def check(c, picks):
    """(correct, value, reason). Any construction that reaches the target counts."""
    n = len(c['values'])
    if len(picks) != len(set(picks)) or any(not 0 <= i < n for i in picks):
        return False, None, 'invalid'
    if len(picks) < (1 if c['kind'] == 'chain' else 2):
        return False, None, 'too_few'
    value, _ = evaluate(c, picks)
    if value is None:
        return False, None, 'not_allowed'
    if value == c['target']:
        return True, value, ''
    return False, value, 'too_big' if value > c['target'] else 'too_small'


def expression(c, picks=None, lang='fr'):
    """The construction written out: '12 + 8 + 4', '4 × 9', '4 → ×3 → 12 → ×2 → 24'."""
    vals = c['solution'] if picks is None else [c['values'][i] for i in picks]
    if c['kind'] == 'sum':
        return ' + '.join(str(v) for v in vals)
    if c['kind'] == 'product':
        return ' × '.join(str(v) for v in vals)
    x, parts = c['start'], [str(c['start'])]
    for op in vals:
        x = apply_op(x, op)
        parts.append(f'{op_label(op)} → {"?" if x is None else x}')
        if x is None:
            break
    return ' → '.join(parts)


def prompt(c, lang):
    t = c['target']
    if c['kind'] == 'sum':
        return f'Construis {t} en additionnant des blocs' if lang == 'fr' else f'Build {t} by adding blocks'
    if c['kind'] == 'product':
        return f'Construis {t} en multipliant des blocs' if lang == 'fr' else f'Build {t} by multiplying blocks'
    return (f'Pars de {c["start"]} et arrive à {t} : choisis les opérations dans l’ordre' if lang == 'fr'
            else f'Start at {c["start"]} and reach {t}: pick the operations in order')
