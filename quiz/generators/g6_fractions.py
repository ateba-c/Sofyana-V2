"""
g6_fractions.py — Grade-6 fractions on the number line (content_g6.md §6).

Topics:
  g6_fraction_on_line_gen   QCM + SVG        – which fraction is at the "?" point (proper & improper)
  g6_fraction_between_gen   QCM              – 5/3 lies between which two whole numbers?
  g6_fraction_order_gen     ordering         – sort fractions with different, related denominators (proper & improper)
"""
import random
from fractions import Fraction

from .base import _tagged_shuffle_mc
from . import scenarios as sc  # noqa: F401  (kept for parity; fractions need no story)


def _setup(level):
    if level == 'easy':
        d = random.choice([2, 3, 4, 5])
        units = 1
        num = random.randint(1, d - 1)
    elif level == 'medium':
        d = random.choice([3, 4, 5, 6, 7, 8])
        units = 2
        num = random.randint(1, 2 * d - 1)
    else:
        # 3 units: at most 18 equal parts on the line, so neighbouring ticks stay readable on a phone
        d = random.choice([3, 4, 5, 6])
        units = 3
        num = random.randint(d + 1, 3 * d - 1)      # always improper
    return d, units, num


def _frac(n, d):
    return f'{n}/{d}'


def g6_fraction_on_line_gen(level='easy'):
    d, units, num = _setup(level)
    correct = _frac(num, d)
    tagged = [
        (_frac(num + 1, d), 'off_by_one', 'Count the tick marks from 0 again.', 'Recompte les graduations à partir de 0.'),
        (_frac(max(1, num - 1), d), 'off_by_one', 'Count the tick marks from 0 again.', 'Recompte les graduations à partir de 0.'),
        (_frac(num, d + 1), 'wrong_denominator', 'The denominator is the number of equal parts in ONE unit.', "Le dénominateur est le nombre de parts égales dans UNE unité."),
        (_frac(num, d - 1) if d > 2 else _frac(num, d + 2), 'wrong_denominator', 'The denominator is the number of equal parts in ONE unit.', "Le dénominateur est le nombre de parts égales dans UNE unité."),
        (_frac(num % d if num % d else 1, d), 'ignored_units', 'Past 1 keep counting: the numerator keeps growing.', 'Après 1, continue à compter : le numérateur continue à grandir.'),
        (_frac(d, num) if num != d else _frac(d, num + 1), 'swapped', 'Numerator on top, denominator below.', 'Numérateur en haut, dénominateur en bas.'),
    ]
    # distinct VALUES: 4/4 and 3/3 are both 1, so only one of them may appear
    seen = {Fraction(num, d)}
    tagged = [t for t in tagged if Fraction(t[0]) not in seen and not seen.add(Fraction(t[0]))]
    whole, rem = divmod(num, d)
    ticks_en = 'tick' if num == 1 else 'ticks'
    ticks_fr = 'graduation' if num == 1 else 'graduations'
    return {
        'q_type': 'multiple_choice',
        'prompt_fr': "Quelle fraction se trouve au point « ? » sur cette droite numérique ?",
        'prompt_en': "Which fraction is at the “?” point on this number line?",
        'hint_fr': f"Chaque unité est partagée en {d} parts égales : le dénominateur est {d}. Compte les graduations depuis 0 pour trouver le numérateur.",
        'hint_en': f"Each unit is split into {d} equal parts: the denominator is {d}. Count the tick marks from 0 to find the numerator.",
        'show_illustration': True,
        'shape_data': [{'type': 'fraction_number_line', 'denominator': d, 'units': units, 'target': num}],
        'choices': _tagged_shuffle_mc(correct, tagged), 'pairs': [],
        'explanation_en': f'Each unit has {d} parts → denominator {d}. The point is {num} {ticks_en} after 0 → {correct}' + (f' = {whole} + {rem}/{d}' if whole and rem else f' = {whole}' if whole else '') + '.',
        'explanation_fr': f'Chaque unité a {d} parts → dénominateur {d}. Le point est à {num} {ticks_fr} après 0 → {correct}' + (f' = {whole} + {rem}/{d}' if whole and rem else f' = {whole}' if whole else '') + '.',
        'correct_answers': [correct],
    }


def g6_fraction_between_gen(level='easy'):
    if level == 'easy':
        d = random.choice([2, 3, 4, 5]); num = random.randint(d + 1, 2 * d - 1)
    elif level == 'medium':
        d = random.choice([3, 4, 5, 6, 7]); num = random.randint(d + 1, 3 * d - 1)
    else:
        d = random.choice([4, 5, 6, 7, 8, 9]); num = random.randint(2 * d + 1, 5 * d - 1)
    if num % d == 0:
        num += 1
    lo = num // d
    correct = (f'{lo} et {lo + 1}', f'{lo} and {lo + 1}')
    # Every choice is a pair of CONSECUTIVE whole numbers, so exactly one contains num/d.
    cands = [(lo + 1, 'off_by_one', 'How many whole units fit in the fraction?', "Combien d'unités entières entrent dans la fraction ?"),
             (lo - 1, 'off_by_one', 'How many whole units fit in the fraction?', "Combien d'unités entières entrent dans la fraction ?"),
             (0, 'thinks_proper', f'{num}/{d} is bigger than 1 because {num} > {d}.', f'{num}/{d} est plus grand que 1 car {num} > {d}.'),
             (d, 'confused_denominator', 'Divide the numerator by the denominator.', 'Divise le numérateur par le dénominateur.'),
             (num - d, 'confused_numerator', 'Divide the numerator by the denominator.', 'Divise le numérateur par le dénominateur.'),
             (lo + 2, 'off_by_one', 'How many whole units fit in the fraction?', "Combien d'unités entières entrent dans la fraction ?"),
             (num % d, 'remainder', 'The remainder is the part left over, not the whole units.', "Le reste est la partie qui dépasse, pas les unités entières."),
             (lo + 3, 'off_by_one', 'How many whole units fit in the fraction?', "Combien d'unités entières entrent dans la fraction ?")]
    seen, tagged = {lo}, []
    for a, *meta in cands:
        if a >= 0 and a not in seen:
            seen.add(a)
            tagged.append((f'{a} et {a + 1}', *meta))
    return {
        'q_type': 'multiple_choice',
        'prompt_fr': f"Sur une droite numérique, la fraction **{num}/{d}** se situe entre quels deux nombres entiers **consécutifs** ?",
        'prompt_en': f"On a number line, the fraction **{num}/{d}** lies between which two **consecutive** whole numbers?",
        'hint_fr': f"Combien de fois {d} entre-t-il dans {num} sans dépasser ? Ce nombre de fois est l'entier juste avant la fraction.",
        'hint_en': f"How many times does {d} go into {num} without going over? That count is the whole number just below the fraction.",
        'show_illustration': False, 'shape_data': [],
        'choices': _tagged_shuffle_mc(correct, tagged), 'pairs': [],
        'explanation_en': f'{num} ÷ {d} = {lo} remainder {num - d * lo} → {num}/{d} = {lo} + {num - d * lo}/{d}, between {lo} and {lo + 1}.',
        'explanation_fr': f'{num} ÷ {d} = {lo} reste {num - d * lo} → {num}/{d} = {lo} + {num - d * lo}/{d}, entre {lo} et {lo + 1}.',
        'correct_answers': [correct[0], correct[1]],
    }


def g6_fraction_order_gen(level='easy'):
    """
    Order fractions whose denominators are DIFFERENT but related (all divide a
    common denominator L): the child must convert before comparing, so the task
    is never just sorting whole numbers.
      easy   – 4 proper fractions, two denominators (one a multiple of the other)
      medium – 5 proper fractions, three or more denominators dividing 6, 8, 10 or 12
      hard   – 5 fractions, some bigger than 1, denominators dividing 12, 18, 20 or 24
    """
    if level == 'easy':
        small, L = random.choice([(3, 6), (4, 8), (5, 10), (3, 9), (4, 12), (6, 12)])
        dens, count, top = [small, L], 4, 1
    elif level == 'medium':
        L = random.choice([6, 8, 10, 12])
        dens, count, top = [d for d in range(2, L + 1) if L % d == 0], 5, 1
    else:
        L = random.choice([12, 18, 20, 24])
        dens, count, top = [d for d in range(2, L + 1) if L % d == 0], 5, 2
    while True:
        picked, values = [], set()
        tries = 0
        while len(picked) < count and tries < 200:
            tries += 1
            d = random.choice(dens)
            n = random.randint(1, top * d - 1)
            if n % d == 0 or Fraction(n, d) in values:
                continue
            if Fraction(n, d).denominator != d:        # written in lowest terms (no 2/4 next to 1/2)
                continue
            values.add(Fraction(n, d))
            picked.append((n, d))
        if len(picked) < count:
            continue
        used = {d for _, d in picked}
        if L not in used or len(used) < (2 if level == 'easy' else 3):
            continue
        if level == 'easy' and sum(1 for _, d in picked if d == L) != 2:     # two of each denominator
            continue
        if level == 'hard' and not any(n > d for n, d in picked):
            continue
        break
    desc = level == 'hard' and random.random() < 0.5
    ordered = sorted(picked, key=lambda t: Fraction(*t), reverse=desc)
    items = [{'label': _frac(n, d), 'order': i + 1} for i, (n, d) in enumerate(ordered)]
    sign = ' > ' if desc else ' < '
    conv_fr, conv_en = [], []
    for n, d in ordered:
        k = L // d
        if k > 1:
            conv_fr.append(f'{n}/{d} = ({n} × {k})/({d} × {k}) = {n * k}/{L}')
            conv_en.append(f'{n}/{d} = ({n} × {k})/({d} × {k}) = {n * k}/{L}')
    same = sign.join(f'{n * (L // d)}/{L}' for n, d in ordered)
    steps_fr = ([f'Les dénominateurs sont différents : on écrit toutes les fractions sur {L}, '
                 f'un multiple de {", ".join(str(d) for d in sorted(used)[:-1])} et {sorted(used)[-1]}.']
                + conv_fr
                + [f'Même dénominateur, on compare les numérateurs : {same}.',
                   f'Réponse : {sign.join(_frac(n, d) for n, d in ordered)}'])
    steps_en = ([f'The denominators are different: write every fraction over {L}, '
                 f'a multiple of {", ".join(str(d) for d in sorted(used)[:-1])} and {sorted(used)[-1]}.']
                + conv_en
                + [f'Same denominator, so compare the numerators: {same}.',
                   f'Answer: {sign.join(_frac(n, d) for n, d in ordered)}'])
    improper = level == 'hard'
    more_fr = ' Repère aussi celles qui dépassent 1 (numérateur plus grand que le dénominateur).' if improper else ''
    more_en = ' Also spot the ones bigger than 1 (numerator bigger than the denominator).' if improper else ''
    return {
        'q_type': 'ordering',
        'prompt_fr': (f"Range ces fractions en ordre **décroissant** (de la plus grande à la plus petite)." if desc else
                      f"Range ces fractions en ordre **croissant**, comme sur une droite numérique."),
        'prompt_en': (f"Sort these fractions in **descending** order (largest to smallest)." if desc else
                      f"Sort these fractions in **ascending** order, as on a number line."),
        'hint_fr': ("Les dénominateurs ne sont pas les mêmes : écris les fractions avec un dénominateur commun "
                    "(un multiple de tous les dénominateurs), ou compare-les à 1/2 et à 1." + more_fr),
        'hint_en': ('The denominators are not the same: rewrite the fractions with a common denominator '
                    '(a multiple of every denominator), or compare them with 1/2 and 1.' + more_en),
        'show_illustration': False, 'shape_data': [], 'choices': [], 'pairs': [],
        'items': items, 'correct_answers': [i['label'] for i in items], 'time_limit': 60, 'points': 1,
        'explanation_en': '\n'.join(steps_en),
        'explanation_fr': '\n'.join(steps_fr),
    }
