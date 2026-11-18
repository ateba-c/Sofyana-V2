"""
g6_compare.py — Grade-6 comparing & ordering (content_g6.md §3).

Topics:
  g6_compare_gen        typed (symbol)  – 45 671 ⬜ 45 176, 456 131 ⬜ 45 376
  g6_order_gen          ordering        – 5 numbers (5–6 digits) with a scenario, croissant/décroissant
  g6_extreme_gen        QCM             – the largest / smallest of five numbers
  g6_money_compare_gen  typed           – stacks of $100/$50/$20/$5 bills: total (easy) or compare (medium/hard)
"""
import random
from .base import _tagged_shuffle_mc
from . import scenarios as sc
from .g4_comparison import compare_steps


def _num(level):
    return {'easy': random.randint(1_000, 99_999),
            'medium': random.randint(10_000, 999_999),
            'hard': random.randint(100_000, 999_999)}[level]


def _pair(level):
    a = _num(level)
    r = random.random()
    if r < 0.12:
        return a, a
    s = str(a)
    if level == 'easy':
        b = a + random.choice([-1, 1]) * random.randint(1, 900)
    elif level == 'medium':
        if random.random() < 0.5:                      # same digits, different length
            # appending a digit must stay below 1 000 000 (grade-6 limit)
            longer = len(s) < 6 and random.random() >= 0.5
            b = int(s + str(random.randint(0, 9))) if longer else int(s[:-1])
        else:                                           # scrambled tail
            d = list(s); i, j = random.sample(range(2, len(d)), 2); d[i], d[j] = d[j], d[i]
            b = int(''.join(d))
    else:
        d = list(s); i, j = random.sample(range(1, len(d)), 2); d[i], d[j] = d[j], d[i]
        b = int(''.join(d)) if d[0] != '0' else a + 1
    if b == a:
        b = a + 1
    return a, max(1, b)


def g6_compare_gen(level='easy'):
    a, b = _pair(level)
    sym = '<' if a < b else '>' if a > b else '='
    return {
        'q_type': 'text_input', 'answer_type': 'symbol',
        'prompt_fr': f"Compare : **{sc.fmt_n(a)}** ⬜ **{sc.fmt_n(b)}**. Écris <, > ou =.",
        'prompt_en': f"Compare: **{sc.fmt_n(a)}** ⬜ **{sc.fmt_n(b)}**. Type <, > or =.",
        'hint_fr': "Un nombre avec plus de chiffres est plus grand. À nombre de chiffres égal, compare position par position depuis la gauche.",
        'hint_en': 'A number with more digits is bigger. With the same number of digits, compare position by position from the left.',
        'show_illustration': False, 'shape_data': [], 'choices': [], 'pairs': [],
        'explanation_en': f'{compare_steps(a, b)[1]}\nAnswer: {sc.fmt_n(a)} {sym} {sc.fmt_n(b)}',
        'explanation_fr': f'{compare_steps(a, b)[0]}\nRéponse : {sc.fmt_n(a)} {sym} {sc.fmt_n(b)}',
        'correct_answers': [sym],
    }


def _sample_numbers(level, count):
    things_fr, things_en, unit_fr, unit_en, lo, hi, verb_fr, verb_en = random.choice(sc.LARGE_QUANTITIES)
    if level == 'easy':
        nums = random.sample(range(lo, hi + 1), count)
    else:
        # cluster: some share leading digits (99 001 vs 98 890), some differ in length
        base = random.randint(lo, hi)
        nums = {base}
        while len(nums) < count:
            r = random.random()
            if r < 0.4:
                nums.add(max(1, base + random.randint(-2_000, 2_000)))
            elif r < 0.7:
                nums.add(max(1, base // 10 + random.randint(0, 99)))
            else:
                nums.add(random.randint(lo, hi))
        nums = list(nums)
    return sorted(set(nums)), things_fr, things_en, unit_fr, unit_en, verb_fr, verb_en


def _lab(n, unit, lang='fr'):
    if unit == '$':
        return f'{sc.fmt_n(n)} $' if lang == 'fr' else f'${sc.fmt_n(n)}'
    return f'{sc.fmt_n(n)} {unit}'


def _lab2(n, unit_fr, unit_en):
    """(fr, en) label: '99 245 habitants' / '99 245 inhabitants'."""
    return _lab(n, unit_fr, 'fr'), _lab(n, unit_en, 'en')


def _digits_hint(nums, smallest=False):
    if len({len(str(n)) for n in nums}) > 1:
        if smallest:
            return ('Le nombre qui a le moins de chiffres est le plus petit ; à nombre de chiffres égal, compare les chiffres de gauche.',
                    'The number with fewer digits is smaller; with the same number of digits, compare the leftmost digits.')
        return ("Compare d'abord le nombre de chiffres, puis les chiffres de gauche à droite.",
                'Compare the number of digits first, then the digits from left to right.')
    return ('Tous les nombres ont autant de chiffres : compare les chiffres de gauche à droite, colonne par colonne.',
            'All the numbers have the same number of digits: compare the digits from left to right, column by column.')


# « Range les nombres de places du plus petit au plus grand » reads better than « en ordre croissant ».
_MEASURE_PLURAL = {'villes': ('les populations', 'the populations'), 'maisons': ('les prix', 'the prices'),
                   'musées': ('les nombres de visiteurs', 'the numbers of visitors'), 'fleuves': ('les longueurs', 'the lengths'),
                   'camions': ('les masses', 'the masses'), 'stades': ('les nombres de places', 'the numbers of seats'),
                   'vidéos': ('les nombres de vues', 'the numbers of views'), 'montagnes': ('les altitudes', 'the heights')}

_FEMININE = {'les populations', 'les longueurs', 'les masses', 'les altitudes'}


def g6_order_gen(level='easy'):
    count = 4 if level == 'easy' else 5
    nums, things_fr, things_en, unit_fr, unit_en, verb_fr, verb_en = _sample_numbers(level, count)
    desc = level != 'easy' and random.random() < 0.5
    ordered = nums[::-1] if desc else nums
    who, _ = sc.pick_actor()
    items = [{'label': _lab(n, unit_fr), 'label_en': _lab(n, unit_en, 'en'), 'order': i + 1} for i, n in enumerate(ordered)]
    hint = _digits_hint(nums)
    o_fr = 'décroissant' if desc else 'croissant'
    o_en = 'descending' if desc else 'ascending'
    sep = ' > ' if desc else ' < '
    what_fr, what_en = _MEASURE_PLURAL.get(things_fr, ('les nombres', 'the numbers'))
    return {
        'q_type': 'ordering',
        'prompt_fr': (f"{who} {verb_fr} {len(nums)} {things_fr}. Range {what_fr} "
                      + (("de la **plus grande à la plus petite**." if desc else "de la **plus petite à la plus grande**.")
                         if what_fr in _FEMININE else
                         ("du **plus grand au plus petit**." if desc else "du **plus petit au plus grand**."))),
        'prompt_en': (f"{who} {verb_en} {len(nums)} {things_en}. Order {what_en} "
                      + ("from **greatest to least**." if desc else "from **least to greatest**.")),
        'hint_fr': hint[0],
        'hint_en': hint[1],
        'show_illustration': False, 'shape_data': [], 'choices': [], 'pairs': [],
        'items': items, 'correct_answers': [i['label'] for i in items],
        'time_limit': 45, 'points': 1,
        'explanation_en': (f'{o_en.capitalize()} order (' + ('greatest to least' if desc else 'least to greatest') + '): '
                           + sep.join(sc.fmt_n(n) for n in ordered)),
        'explanation_fr': (f'Ordre {o_fr} (' + ('du plus grand au plus petit' if desc else 'du plus petit au plus grand') + ') : '
                           + sep.join(sc.fmt_n(n) for n in ordered)),
    }


# What the numbers of each LARGE_QUANTITIES context measure (keyed by the French plural).
_MEASURE = {'villes': ('la population', 'the population'), 'maisons': ('le prix', 'the price'),
            'musées': ('le nombre de visiteurs', 'the number of visitors'), 'fleuves': ('la longueur', 'the length'),
            'camions': ('la masse', 'the mass'), 'stades': ('le nombre de places', 'the number of seats'),
            'vidéos': ('le nombre de vues', 'the number of views'), 'montagnes': ("l'altitude", 'the height')}


def g6_extreme_gen(level='easy'):
    nums, things_fr, things_en, unit_fr, unit_en, verb_fr, verb_en = _sample_numbers(level, 5)
    biggest = random.random() < 0.5
    target = max(nums) if biggest else min(nums)
    tagged = [(_lab2(n, unit_fr, unit_en), 'not_extreme', 'Compare digit counts, then leading digits.',
               'Compare le nombre de chiffres, puis les premiers chiffres.') for n in nums if n != target]
    random.shuffle(tagged)          # never listed in increasing order: the answer is not just « first or last »
    hint = _digits_hint(nums, smallest=not biggest)
    m_fr, m_en = _MEASURE.get(things_fr, ('les nombres', 'the numbers'))
    return {
        'q_type': 'multiple_choice',
        # the values are listed once, in the choices
        'prompt_fr': f"Voici {m_fr} de {len(nums)} {things_fr}. Quel nombre est le **{'plus grand' if biggest else 'plus petit'}** ?",
        'prompt_en': f"Here is {m_en} of {len(nums)} {things_en}. Which number is the **{'largest' if biggest else 'smallest'}**?",
        'hint_fr': hint[0],
        'hint_en': hint[1],
        'show_illustration': False, 'shape_data': [],
        'choices': _tagged_shuffle_mc(_lab2(target, unit_fr, unit_en), tagged), 'pairs': [],
        'explanation_en': f'Sorted: {" < ".join(sc.fmt_n(n) for n in sorted(nums))} → {"largest" if biggest else "smallest"} = {sc.fmt_n(target)}',
        'explanation_fr': f'Rangés : {" < ".join(sc.fmt_n(n) for n in sorted(nums))} → le {"plus grand" if biggest else "plus petit"} = {sc.fmt_n(target)}',
        'correct_answers': [_lab(target, unit_fr)],
    }


_BILLS = [100, 50, 20, 5]


def _stack(level):
    hi = {'easy': 4, 'medium': 7, 'hard': 12}[level]
    counts = {b: random.randint(0, hi) for b in _BILLS}
    if sum(counts.values()) == 0:
        counts[20] = 1
    return counts


def _stack_nb(c, lang):
    """« 2 billets de 100 $, 1 billet de 50 $ et … » where each group of bills never splits across lines."""
    nb = '\u00a0'
    if lang == 'fr':
        parts = [f"{n} billet{'s' if n > 1 else ''} de {b} $".replace(' ', nb) for b, n in c.items() if n]
        last = ' et '
    else:
        parts = [f"{n} ${b} bill{'s' if n > 1 else ''}".replace(' ', nb) for b, n in c.items() if n]
        last = ' and '
    return ', '.join(parts[:-1]) + (last if len(parts) > 1 else '') + parts[-1]


def _stack_line(who, c, lang):
    """One bullet: « Inès : 2 billets de 100 $, 1 billet de 50 $ et … »."""
    if lang == 'fr':
        return f'{who}\u00a0: {_stack_nb(c, lang)}'
    return f'{who}: {_stack_nb(c, lang)}'


def _total(c):
    return sum(b * n for b, n in c.items())


def _calc(c):
    return ' + '.join(f'{n} × {b}' for b, n in c.items() if n) + f' = {sc.fmt_n(_total(c))} $'


def g6_money_compare_gen(level='easy'):
    a = _stack(level)
    who_a, _ = sc.pick_actor()
    if level == 'easy':
        return {
            'q_type': 'text_input', 'answer_type': 'money',
            'prompt_fr': f"{who_a} a {_stack_nb(a, 'fr')}. Quelle somme d'argent cela fait-il ?",
            'prompt_en': f"{who_a} has {_stack_nb(a, 'en')}. How much money is that?",
            'hint_fr': 'Multiplie chaque sorte de billet par son nombre, puis additionne.',
            'hint_en': 'Multiply each kind of bill by how many there are, then add.',
            'show_illustration': False, 'shape_data': [], 'choices': [], 'pairs': [],
            'explanation_en': _calc(a), 'explanation_fr': _calc(a),
            'correct_answers': [f'{_total(a)} $', str(_total(a))],
        }
    b = _stack(level)
    while _total(b) == _total(a) and random.random() < 0.8:
        b = _stack(level)
    who_b, _ = sc.pick_actor()
    while who_b == who_a:
        who_b, _ = sc.pick_actor()
    ta, tb = _total(a), _total(b)
    sym = '<' if ta < tb else '>' if ta > tb else '='
    NB = '\u00a0'
    return {
        'q_type': 'text_input', 'answer_type': 'symbol',
        # The bills are listed one child per line (a 6-line paragraph was hard to read), and the
        # comparison « Inès ⬜ Kenji » sits alone on its own line; « <, > ou = » never splits.
        'prompt_fr': f"Qui a le plus d'argent ? Compare les deux sommes et écris <,{NB}>{NB}ou{NB}= dans la case.",
        'prompt_en': f"Who has more money? Compare the two amounts and type <,{NB}>{NB}or{NB}= in the box.",
        'bullets': [(_stack_line(who_a, a, 'fr'), _stack_line(who_a, a, 'en')),
                    (_stack_line(who_b, b, 'fr'), _stack_line(who_b, b, 'en'))],
        'statement': f'{who_a}{NB}⬜{NB}{who_b}',
        'hint_fr': "Calcule d'abord chaque somme (nombre de billets × valeur), puis compare les totaux.",
        'hint_en': 'Work out each total first (number of bills × value), then compare.',
        'show_illustration': False, 'shape_data': [], 'choices': [], 'pairs': [],
        'explanation_en': f'{who_a}: {_calc(a)}\n{who_b}: {_calc(b)}\n{sc.fmt_n(ta)} {sym} {sc.fmt_n(tb)}',
        'explanation_fr': f'{who_a} : {_calc(a)}\n{who_b} : {_calc(b)}\n{sc.fmt_n(ta)} {sym} {sc.fmt_n(tb)}',
        'correct_answers': [sym],
    }
