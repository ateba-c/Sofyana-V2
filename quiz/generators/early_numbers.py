"""
early_numbers.py — curriculum upgrade WP1, grades 1–2: numbers and operations (2026-10).

Counting, counting on, skip counting, estimating, base-ten blocks, the hundred
chart, comparing and ordering, addition and subtraction facts and strategies,
two-digit addition/subtraction on an open number line, story problems, equal
groups, true equalities and missing numbers. Short sentences, small numbers,
a picture whenever it helps (prompts can be read aloud).
"""
import random

from quiz import illustrations as I
from .kit import mc, typed, ordering, pick

L5 = list('ABCDE')
ICONS = [('🍎', 'pommes', 'apples'), ('⭐', 'étoiles', 'stars'), ('🐟', 'poissons', 'fish'), ('🎈', 'ballons', 'balloons'),
         ('🐞', 'coccinelles', 'ladybugs'), ('🌸', 'fleurs', 'flowers'), ('🚗', 'voitures', 'cars'), ('🍪', 'biscuits', 'cookies')]


def _de(noun):
    """« de pommes » / « d’étoiles » : elision before a vowel or a mute h."""
    return f'd’{noun}' if noun[:1].lower() in 'aeiouyhéèêàâîôû' else f'de {noun}'


def _pad_numbers(correct, lo, hi):
    def pad():
        return str(random.randint(lo, hi))
    return pad


# ── E1.1 Count objects ───────────────────────────────────────────────────────

def g1_count_objects_gen(level='easy'):
    """How many? (004, 006, 009)"""
    icon, fr, en = pick(ICONS)
    if level == 'easy':
        n = random.randint(3, 10)
        pic = I.emoji_set(icon, n, per_row=5)
    elif level == 'medium':
        n = random.randint(11, 20)
        pic = I.emoji_set(icon, n, group_tens=True)
    else:
        n = random.randint(21, 60)
        pic = I.emoji_set(icon, n, group_tens=True, size=18)
    hint = ('Touche chaque objet une seule fois en comptant.', 'Touch each object only once as you count.') if level == 'easy' else \
           ('Chaque rangée complète a 10 objets. Compte les dizaines, puis les autres.', 'Each full row has 10. Count the tens, then the rest.')
    if level == 'easy':
        counting = ', '.join(str(k) for k in range(1, n + 1))
        expl = ([f'On touche chaque objet en comptant : {counting}.', f'Il y a {n} {fr}.'],
                [f'Touch each object as you count: {counting}.', f'There are {n} {en}.'])
    else:
        t, u = n // 10, n % 10
        rows_fr = f'{t} rangée{"s" if t > 1 else ""} de 10 = {t * 10}'
        rows_en = f'{t} row{"s" if t > 1 else ""} of 10 = {t * 10}'
        if u:
            expl = ([rows_fr, f'{t * 10} + {u} = {n}', f'Il y a {n} {fr}.'],
                    [rows_en, f'{t * 10} + {u} = {n}', f'There are {n} {en}.'])
        else:                                # no « + 0 » line when every row is full
            expl = ([rows_fr, f'Il n’y a pas d’autres objets : il y a {n} {fr}.'],
                    [rows_en, f'There are no others: there are {n} {en}.'])
    return typed((f'Combien y a-t-il {_de(fr)} ?', f'How many {en} are there?'), [n], 'integer', hint, expl, shape=pic)


# ── E1.2 Count on ────────────────────────────────────────────────────────────

def g1_count_on_gen(level='easy'):
    """Count on from a number; what comes after / before (001, 005)."""
    hi = {'easy': 20, 'medium': 60, 'hard': 99}[level]
    if level == 'hard':
        a = random.randint(2, 9) * 10 - random.randint(1, 3)          # crosses a ten
    else:
        a = random.randint(1, hi - 5)
    k = random.randint(1, 3) if level != 'easy' else 1
    if random.random() < 0.5 or level == 'easy':
        seq = [a + i for i in range(3)]
        ans = a + 2 + k
        s = ', '.join(map(str, seq)) + (', …' if k > 1 else '')
        if k == 1:
            return typed((f'Continue à compter : {s}, ?', f'Keep counting: {s}, ?'), [ans], 'integer',
                         ('Ajoute 1 au dernier nombre.', 'Add 1 to the last number.'),
                         (f'Après {a + 2} vient {ans}.', f'After {a + 2} comes {ans}.'))
        return typed((f'Quel nombre vient {k} places après {a + 2} ?', f'Which number comes {k} places after {a + 2}?'), [ans], 'integer',
                     ('Compte en avançant de 1 à la fois.', 'Count forward one at a time.'),
                     (f'{", ".join(str(a + 2 + i) for i in range(k + 1))} → {ans}', f'{", ".join(str(a + 2 + i) for i in range(k + 1))} → {ans}'))
    b = a + 3
    return typed((f'Quel nombre vient juste **avant** {b} ?', f'Which number comes just **before** {b}?'), [b - 1], 'integer',
                 ('Recule de 1.', 'Go back 1.'), (f'Avant {b} vient {b - 1}.', f'Before {b} comes {b - 1}.'))


# ── E1.3 Skip count ──────────────────────────────────────────────────────────

def g1_skip_count_gen(level='easy'):
    """Count by 2, 5, 10, forwards and backwards (< 100) (002, 003)."""
    step = pick([10, 5] if level == 'easy' else [2, 5, 10])
    back = level == 'hard' and random.random() < 0.6
    if step == 10:
        start = random.randint(0, 5) * 10 if level == 'easy' else random.randint(1, 49)
    elif step == 5:
        start = random.randint(0, 8) * 5
    else:
        start = random.randint(0, 40) * 2 + (0 if level != 'hard' else random.randint(0, 1))
    seq = [start + i * step for i in range(5)]
    if back:
        seq = seq[::-1]
    hide = random.randint(2, 4) if level != 'easy' else 4
    ans = seq[hide]
    shown = ['?' if i == hide else str(v) for i, v in enumerate(seq)]
    return typed((f'Trouve le nombre qui manque : {", ".join(shown)}', f'Find the missing number: {", ".join(shown)}'), [ans], 'integer',
                 (f'On compte de {step} en {step}' + (' en reculant.' if back else '.'), f'We count by {step}s' + (' going backwards.' if back else '.')),
                 (f'{"−" if back else "+"}{step} chaque fois : le nombre manquant est {ans}.', f'{"−" if back else "+"}{step} each time: the missing number is {ans}.'))


# ── E1.4 Estimate a collection ───────────────────────────────────────────────

def g1_estimate_collection_gen(level='easy'):
    """About how many? (021)"""
    options = {'easy': [5, 10, 20, 40, 80], 'medium': [10, 20, 30, 50, 100], 'hard': [20, 40, 60, 80, 100]}[level]
    target = pick(options[1:4])
    spread = 2 if level == 'easy' else 3
    n = target + random.randint(-spread, spread)
    icon, fr, en = pick(ICONS)
    pic = I.emoji_set(icon, n, scatter=True)
    correct = (f'environ {target}', f'about {target}')
    return mc((f'Sans compter un par un : **environ** combien de {fr} vois-tu ?', f'Without counting one by one: **about** how many {en} do you see?'),
              correct, [(f'environ {o}', f'about {o}') for o in options if o != target],
              ('Imagine un petit groupe de 10, puis vois combien de groupes pareils il y a.', 'Picture a small group of 10, then see how many groups like it there are.'),
              (f'Il y en a {n} : c’est environ {target}.', f'There are {n}: about {target}.'),
              shape=pic, time_limit=30)


# ── E1.5 Tens and ones (base-ten blocks) ─────────────────────────────────────

def g2_tens_ones_picture_gen(level='easy'):
    """Base-ten blocks ↔ number (010, 012)."""
    if level == 'medium':
        n = random.randint(21, 99)
        while n % 10 == 0:
            n = random.randint(21, 99)
        t, o = divmod(n, 10)
        variants = [(t, o), (o, t) if o != t and o > 0 else (t, (o + 2) % 10), (t + 1, o), (t, o + 1 if o < 9 else o - 1), (t - 1, o)]
        seen, specs = set(), []
        for v in variants:
            if v not in seen and v[0] >= 0:
                seen.add(v)
                specs.append(v)
        while len(specs) < 5:
            v = (random.randint(1, 9), random.randint(0, 9))
            if v not in seen:
                seen.add(v)
                specs.append(v)
        order = list(range(5))
        random.shuffle(order)
        c, boxes = I.panels(5, 130, 100, cols=3, css_w='max-w-xl', reflow=True)
        for j, box in zip(order, boxes):
            tt, oo = specs[j]
            x0, y0, w, h = box
            unit = 7
            x = x0 + 4
            for _ in range(tt):
                c.rect(x, y0 + 4, unit, 10 * unit, fill=I.SHADES[I.BLUE][1], stroke=I.INK, sw=1.2)
                x += unit + 3
            x += 6
            for k in range(oo):
                col, row = divmod(k, 5)
                c.rect(x + col * (unit + 3), y0 + 4 + 10 * unit - (row + 1) * (unit + 3) + 3, unit, unit,
                       fill=I.SHADES[I.BLUE][0], stroke=I.INK, sw=1.1)
        i = order.index(0)
        q = mc((f'Quelle image montre le nombre **{n}** ?', f'Which picture shows the number **{n}**?'),
               L5[i], [x for x in L5 if x != L5[i]],
               ('Une barre = 10. Un petit cube = 1.', 'A rod = 10. A small cube = 1.'),
               (f'{n} = {t} dizaines et {o} unité{"s" if o > 1 else ""} : image {L5[i]}.',
                f'{n} = {t} tens and {o} one{"s" if o != 1 else ""}: picture {L5[i]}.'),
               shape=c.shape())
        # The buttons are letters naming the pictures: list them A, B, C, D, E like the pictures.
        q['choices'].sort(key=lambda ch: ch.get('label') or ch.get('label_fr') or '')
        return q
    hundreds = 0 if level == 'easy' else random.randint(1, 3)
    t, o = random.randint(1, 9), random.randint(0, 9)
    n = hundreds * 100 + t * 10 + o
    return typed(('Quel nombre est représenté ?', 'What number is shown?'), [n], 'integer',
                 ('Grande plaque = 100, barre = 10, petit cube = 1.' if hundreds else 'Une barre = 10. Un petit cube = 1.',
                  'Flat = 100, rod = 10, small cube = 1.' if hundreds else 'A rod = 10. A small cube = 1.'),
                 ((f'{hundreds} centaine{"s" if hundreds > 1 else ""}, ' if hundreds else '') + f'{t} dizaine{"s" if t > 1 else ""} et {o} unité{"s" if o > 1 else ""} = {n}',
                  (f'{hundreds} hundred{"s" if hundreds > 1 else ""}, ' if hundreds else '') + f'{t} ten{"s" if t > 1 else ""} and {o} one{"s" if o != 1 else ""} = {n}'),
                 shape=I.base_ten(hundreds, t, o))


# ── E1.6 Hundred chart ───────────────────────────────────────────────────────

def g2_hundred_chart_gen(level='easy'):
    """Missing number in a piece of the hundred chart (017)."""
    rows, cols = (2, 5) if level == 'easy' else (3, 4) if level == 'medium' else (3, 3)
    r0, c0 = random.randint(0, 10 - rows), random.randint(0, 10 - cols)
    if level == 'hard':
        # only the four corners + centre are guaranteed visible: hide the centre's vertical neighbour
        hide_r, hide_c = random.choice([0, rows - 1]), cols // 2
    else:
        hide_r, hide_c = random.randrange(rows), random.randrange(cols)
    n = (r0 + hide_r) * 10 + c0 + hide_c + 1
    return typed(('Voici un morceau du tableau des nombres de 1 à 100. Quel nombre cache le « ? » ?',
                  'Here is a piece of the 1 to 100 chart. Which number is hiding under the “?”?'),
                 [n], 'integer',
                 ('Vers la droite : +1. Vers le bas : +10.', 'To the right: +1. Down: +10.'),
                 (f'Le nombre caché est {n}.', f'The hidden number is {n}.'),
                 shape=I.hundred_window(r0, c0, rows, cols, n))


# ── E1.7 Compare / E1.8 Order ────────────────────────────────────────────────

def g1_compare_gen(level='easy'):
    """Which number is the greatest / smallest? (014)"""
    # Grade 1 works with numbers up to 100: « hard » means close numbers (same tens,
    # reversed digits 36 / 63), not bigger numbers.
    want_big = random.random() < 0.5
    if level == 'hard':
        t = random.randint(4, 9)
        u = random.choice([d for d in range(1, 10) if d != t])
        base = 10 * t + u
        pool = {base, 10 * u + t}                       # 47 and 74
        if random.random() < 0.15:
            pool.add(100)
        while len(pool) < 5:
            cand = random.choice([10 * t + random.randint(0, 9), 10 * u + random.randint(0, 9),
                                  base + random.choice([-10, 10])])
            if 10 <= cand <= 100:
                pool.add(cand)
    else:
        hi = {'easy': 20, 'medium': 99}[level]
        base = random.randint(12, hi)
        pool = {base}
        while len(pool) < 5:
            s = str(base)
            cand = random.choice([int(s[::-1]) if len(s) > 1 and s[::-1][0] != '0' else base + 1,
                                  base + random.choice([-10, -1, 1, 10]), random.randint(10, hi)])
            if 1 <= cand <= hi:
                pool.add(cand)
    nums = sorted(pool)
    c = nums[-1] if want_big else nums[0]
    correct = str(c)
    word_fr, word_en = ('grand', 'greatest') if want_big else ('petit', 'smallest')
    others = [x for x in nums if x != c]

    def tens(x):
        return x // 10

    def diz(k):
        return f'{k} dizaine{"s" if k > 1 else ""}'

    def ten_en(k):
        return f'{k} ten{"s" if k != 1 else ""}'

    same = [x for x in others if tens(x) == tens(c)]
    rest = [x for x in others if tens(x) != tens(c)]
    more_fr, more_en = ('moins', 'fewer') if want_big else ('plus', 'more')
    steps_fr, steps_en = [], []
    if c == 100:
        steps_fr.append('100, c’est 10 dizaines : c’est plus que tous les autres nombres.')
        steps_en.append('100 is 10 tens: more than all the other numbers.')
    elif not same:
        steps_fr.append(f'{c} a {diz(tens(c))} ; les autres en ont {more_fr}.')
        steps_en.append(f'{c} has {ten_en(tens(c))}; the others have {more_en}.')
    else:
        grp = [str(x) for x in sorted(same + [c])]
        group = ', '.join(grp[:-1]) + ' et ' + grp[-1]
        group_en = ', '.join(grp[:-1]) + ' and ' + grp[-1]
        if rest:
            steps_fr.append(f'{group} ont {diz(tens(c))} ; les autres en ont {more_fr}.')
            steps_en.append(f'{group_en} have {ten_en(tens(c))}; the others have {more_en}.')
        else:
            steps_fr.append(f'{group} ont {diz(tens(c))}.')
            steps_en.append(f'{group_en} have {ten_en(tens(c))}.')
        units = ', '.join(str(x % 10) for x in sorted(same + [c]))
        steps_fr.append(f'On compare les unités ({units}) : {c % 10} est le plus {word_fr}.')
        steps_en.append(f'Compare the ones ({units}): {c % 10} is the {word_en}.')
    steps_fr.append(f'{correct} est le plus {word_fr}.')
    steps_en.append(f'{correct} is the {word_en}.')

    def wrong(x):
        if want_big:
            why_fr, why_en = f'{x} est plus petit que {c}.', f'{x} is smaller than {c}.'
        else:
            why_fr, why_en = f'{x} est plus grand que {c}.', f'{x} is greater than {c}.'
        if x >= 10 and c >= 10 and x != 100 and c != 100 and str(x) == str(c)[::-1]:
            return (str(x), 'digit_reversal', f'{why_en} Same digits, but not in the same places: look at the tens.',
                    f'{why_fr} Mêmes chiffres, mais pas à la même place : regarde les dizaines.')
        if tens(x) == tens(c):
            return (str(x), 'compare_ones', f'{why_en} Same tens: compare the ones.', f'{why_fr} Même nombre de dizaines : compare les unités.')
        return (str(x), 'compare_tens', f'{why_en} Compare the tens first.', f'{why_fr} Compare d’abord les dizaines.')

    return mc((f'Quel est le **plus {word_fr}** nombre ?', f'Which number is the **{word_en}**?'),
              correct, [wrong(x) for x in others],
              ('Compare d’abord les dizaines, puis les unités.', 'Compare the tens first, then the ones.'),
              (steps_fr, steps_en))


def g2_order_gen(level='easy'):
    """Order numbers < 100 / < 1000 (015)."""
    hi = {'easy': 50, 'medium': 99, 'hard': 999}[level]
    nums = random.sample(range(1, hi + 1), 4)
    if level == 'hard':
        a = random.randint(100, 899)
        nums = list({a, int(str(a)[::-1]) if str(a)[-1] != '0' else a + 9, a + 10, a - 1, a + 100})[:4]
    desc = level != 'easy' and random.random() < 0.4
    asc = sorted(nums)
    nums = sorted(nums, reverse=desc)
    if all(len(str(x)) == 3 for x in nums):
        hint = ('Compare d’abord les centaines. Si elles sont pareilles, compare les dizaines, puis les unités.',
                'Compare the hundreds first. If they are the same, compare the tens, then the ones.')
    else:
        hint = ('Un nombre qui a plus de chiffres est plus grand. S’ils ont autant de chiffres, compare les dizaines, puis les unités.',
                'A number with more digits is greater. If they have the same number of digits, compare the tens, then the ones.')
    places = [('centaines', 'hundreds'), ('dizaines', 'tens'), ('unités', 'ones')]
    steps_fr, steps_en = [], []
    for a, b in zip(asc, asc[1:]):           # why each number comes before the next one
        sa, sb = str(a), str(b)
        if len(sa) < len(sb):
            steps_fr.append(f'{a} a moins de chiffres que {b}, donc {a} < {b}.')
            steps_en.append(f'{a} has fewer digits than {b}, so {a} < {b}.')
            continue
        if len(sa) == 1:
            steps_fr.append(f'En comptant, {a} vient avant {b}, donc {a} < {b}.')
            steps_en.append(f'Counting, {a} comes before {b}, so {a} < {b}.')
            continue
        k = next(i for i in range(len(sa)) if sa[i] != sb[i])
        pf, pe = places[3 - len(sa) + k]
        if k:
            steps_fr.append(f'{a} et {b} commencent pareil ; aux {pf}, {sa[k]} < {sb[k]}, donc {a} < {b}.')
            steps_en.append(f'{a} and {b} start the same; in the {pe}, {sa[k]} < {sb[k]}, so {a} < {b}.')
        else:
            steps_fr.append(f'Aux {pf}, {sa[k]} < {sb[k]}, donc {a} < {b}.')
            steps_en.append(f'In the {pe}, {sa[k]} < {sb[k]}, so {a} < {b}.')
    chain = ' > '.join(map(str, nums)) if desc else ' < '.join(map(str, nums))
    return ordering((f'Range ces nombres du plus {"grand au plus petit" if desc else "petit au plus grand"}.',
                     f'Order these numbers from {"greatest to smallest" if desc else "smallest to greatest"}.'),
                    [str(x) for x in nums], hint,
                    (steps_fr + [chain], steps_en + [chain]))


# ── E1.9–E1.11 Facts and strategies ──────────────────────────────────────────

def g1_add_facts_gen(level='easy'):
    """Addition facts to 10 / 20 (085, 087)."""
    hi = 10 if level == 'easy' else 20
    if level == 'hard':                      # facts that cross 10: 8 + 5, 9 + 7…
        a = random.randint(2, 9)
        b = random.randint(11 - a, 9)
    else:
        a = random.randint(0, hi if level == 'easy' else 10)
        b = random.randint(0, hi - a) if level == 'easy' else random.randint(0, min(10, hi - a))
    return typed((f'**{a} + {b} = ?**', f'**{a} + {b} = ?**'), [a + b], 'integer',
                 ('Pars du plus grand nombre et avance.', 'Start from the bigger number and count on.'),
                 (f'{a} + {b} = {a + b}',) * 2, time_limit=15 if level == 'hard' else 30)


def g1_sub_facts_gen(level='easy'):
    """Subtraction facts within 10 / 20 (085, 087)."""
    hi = 10 if level == 'easy' else 20
    if level == 'hard':                      # back through 10: 13 − 5, 16 − 8…
        a = random.randint(11, 18)
        b = random.randint(a - 9, 9)
    else:
        a = random.randint(2, hi)
        b = random.randint(0, a)
    return typed((f'**{a} − {b} = ?**', f'**{a} − {b} = ?**'), [a - b], 'integer',
                 ('Recule à partir du plus grand nombre, ou pense à l’addition : ? + ' + str(b) + ' = ' + str(a),
                  'Count back from the bigger number, or think addition: ? + ' + str(b) + ' = ' + str(a)),
                 (f'{a} − {b} = {a - b}',) * 2, time_limit=15 if level == 'hard' else 30)


def g1_fact_strategies_gen(level='easy'):
    """Doubles, near doubles, making ten (086)."""
    kind = pick(['double'] if level == 'easy' else ['near', 'ten'] if level == 'medium' else ['near', 'ten', 'choose'])
    if kind == 'double':
        a = random.randint(1, 10)
        return typed((f'Un double : **{a} + {a} = ?**', f'A double: **{a} + {a} = ?**'), [2 * a], 'integer',
                     ('Un double, c’est le même nombre deux fois.', 'A double is the same number twice.'),
                     (f'{a} + {a} = {2 * a}',) * 2)
    if kind == 'near':
        a = random.randint(2, 9)
        return typed((f'Tu sais que {a} + {a} = {2 * a}. Alors **{a} + {a + 1} = ?**', f'You know {a} + {a} = {2 * a}. So **{a} + {a + 1} = ?**'),
                     [2 * a + 1], 'integer',
                     ('C’est le double, plus 1.', 'It is the double, plus 1.'),
                     (f'{a} + {a + 1} = {a} + {a} + 1 = {2 * a + 1}',) * 2)
    if kind == 'ten':
        a = random.randint(6, 9)
        b = random.randint(11 - a, 9)
        need = 10 - a
        return typed((f'Pour calculer {a} + {b}, on fait d’abord 10 : {a} + {need} = 10. Combien reste-t-il à ajouter ?',
                      f'To work out {a} + {b}, first make 10: {a} + {need} = 10. How much is left to add?'),
                     [b - need], 'integer',
                     (f'On a pris {need} dans {b}.', f'We took {need} out of {b}.'),
                     (f'{b} − {need} = {b - need}, donc {a} + {b} = 10 + {b - need} = {a + b}',
                      f'{b} − {need} = {b - need}, so {a} + {b} = 10 + {b - need} = {a + b}'))
    a = random.randint(2, 9)
    q = pick([('double', f'{a} + {a}'), ('near', f'{a} + {a + 1}'), ('ten', f'9 + {a}')])
    labels = {'double': ('les doubles', 'doubles'), 'near': ('presque un double', 'near doubles'), 'ten': ('faire 10', 'make ten')}
    return mc((f'Quelle stratégie aide le plus pour calculer **{q[1]}** ?', f'Which strategy helps most with **{q[1]}**?'),
              labels[q[0]], [v for k, v in labels.items() if k != q[0]] + [('compter jusqu’à 100', 'count to 100'), ('soustraire', 'subtract')],
              ('Regarde les nombres : sont-ils pareils, presque pareils, ou proches de 10 ?', 'Look at the numbers: the same, almost the same, or close to 10?'),
              ({'double': f'{q[1]} : le même nombre deux fois → les doubles.', 'near': f'{q[1]} : un double plus 1.', 'ten': f'{q[1]} : 9 est presque 10 → faire 10.'}[q[0]],
               {'double': f'{q[1]}: the same number twice → doubles.', 'near': f'{q[1]}: a double plus 1.', 'ten': f'{q[1]}: 9 is almost 10 → make ten.'}[q[0]]))


# ── E1.12 Two-digit + / − on an open number line ─────────────────────────────

def g2_add_sub_2digit_gen(level='easy'):
    """Add/subtract with an open number line (088, 090)."""
    sub = level == 'hard' and random.random() < 0.6 or level == 'medium' and random.random() < 0.4
    a = random.randint(21, 69)
    # the small jump is at least 3: a jump of 1 is too short to see on the line
    tens, ones = random.randint(1, 3), random.randint(3, 8) if level != 'easy' else 0
    if sub:
        a = random.randint(45, 98)
        tens, ones = random.randint(1, 3), random.randint(3, 8)
    b = tens * 10 + ones
    jumps = [10] * tens + ([ones] if ones else [])
    if sub:
        jumps = [-j for j in jumps]
    ans = a - b if sub else a + b
    op = '−' if sub else '+'
    # the worked solution redoes every jump of the line
    parts = ' + '.join(str(abs(j)) for j in jumps)
    steps_fr = [f'{b} = {parts} : {tens} bond{"s" if tens > 1 else ""} de 10' + (f', puis un petit bond de {ones}.' if ones else '.')]
    steps_en = [f'{b} = {parts}: {tens} jump{"s" if tens > 1 else ""} of 10' + (f', then a small jump of {ones}.' if ones else '.')]
    if len(jumps) == 1:
        steps_fr = [f'{b}, c’est 1 bond de 10.']
        steps_en = [f'{b} is 1 jump of 10.']
    cur = a
    for j in jumps:
        nxt = cur + j
        line = f'{cur} {op} {abs(j)} = {nxt}'
        steps_fr.append(line)
        steps_en.append(line)
        cur = nxt
    steps_fr.append(f'Réponse : {a} {op} {b} = {ans}')
    steps_en.append(f'Answer: {a} {op} {b} = {ans}')
    expr = f'{a} {op} {b} = ?'          # no-break spaces: the expression never splits
    return typed((f'Utilise les bonds sur la droite : **{expr}**', f'Use the jumps on the line: **{expr}**'), [ans], 'integer',
                 ('Fais d’abord les bonds de 10, puis le petit bond.', 'Do the jumps of 10 first, then the small jump.'),
                 (steps_fr, steps_en), shape=I.number_jumps(a, jumps))


# ── E1.13 Story problems ─────────────────────────────────────────────────────

NAMES = ['Léo', 'Emma', 'Nathan', 'Lily', 'Adam', 'Zoé', 'Malik', 'Rose']
GIRLS = {'Emma', 'Lily', 'Zoé', 'Rose'}


def _que(name):
    """« que Léo » / « qu’Adam », « qu’Emma » : elision before a vowel."""
    return f'qu’{name}' if name[:1].lower() in 'aeiouyéèêàâîôû' else f'que {name}'


def _pron(name):
    """« Zoé a-t-elle » / « Léo a-t-il »."""
    return 'elle' if name in GIRLS else 'il'


def _nfr(n, plural):
    """« 1 pomme », « 3 pommes »."""
    return f'{n} {plural[:-1] if n == 1 and plural.endswith("s") else plural}'


def _nen(n, plural):
    return f'{n} {plural[:-1] if n == 1 and plural.endswith("s") else plural}'


def _two_groups(icon, a, b):
    """The two quantities of a join story side by side: a objects, « + », b objects (not the total)."""
    cell, per = 28, 5
    wa, wb = min(a, per) * cell, min(b, per) * cell
    rows = max(-(-a // per), -(-b // per))
    h = rows * cell + 16
    w = wa + wb + 64
    c = I.Canvas(w, h, max_h=min(h + 10, 120), css_w='max-w-md')
    for x0, n, color in ((6, a, I.TINTS[I.BLUE]), (wa + 58, b, I.TINTS[I.AMBER])):
        c.rect(x0 - 2, 4, min(n, per) * cell + 4, -(-n // per) * cell + 8, fill=color, stroke=I.SOFT, sw=1.2, rx=8)
        for k in range(n):
            r, i = divmod(k, per)
            c.text(x0 + i * cell + cell / 2, 8 + r * cell + cell * 0.8, icon, size=20)
    c.text(wa + 32, h / 2 + 8, '+', size=26, bold=True, color=I.INK)
    return c.shape()


def g1_story_add_sub_gen(level='easy'):
    """Join, separate and compare stories (062, 063)."""
    icon, fr, en = pick(ICONS)
    who, other = random.sample(NAMES, 2)
    hi = 10 if level == 'easy' else 20
    kind = pick(['join', 'separate'] if level == 'easy' else ['join', 'separate', 'compare'])
    # the hint helps picture the story without naming the operation (choosing it is the skill)
    hint_change = ('À la fin, y en a-t-il plus ou moins qu’au début ? Tu peux dessiner les objets pour t’aider.',
                   'At the end, are there more or fewer than at the start? You can draw the objects to help.')
    if kind == 'join':
        a, b = random.randint(1, hi - 2), random.randint(1, 5)
        b = min(b, hi - a)
        return typed((f'{who} a {_nfr(a, fr)}. On lui en donne {b} de plus. Combien {_de(fr)} a {who} maintenant ?',
                      f'{who} has {_nen(a, en)}. {who} gets {b} more. How many {en} does {who} have now?'),
                     [a + b], 'integer', hint_change,
                     ([f'{who} en reçoit {b} de plus : il y en a plus à la fin, on ajoute.', f'{a} + {b} = {a + b}',
                       f'{who} a maintenant {a + b} {fr}.'],
                      [f'{who} gets {b} more: there are more at the end, so we add.', f'{a} + {b} = {a + b}',
                       f'{who} now has {a + b} {en}.']),
                     shape=_two_groups(icon, a, b) if level == 'easy' else None)
    if kind == 'separate':
        a = random.randint(4, hi)
        b = random.randint(1, a - 1)
        return typed((f'{who} a {a} {fr}. {who} en donne {b} à {other}. Combien lui en reste-t-il ?',
                      f'{who} has {a} {en}. {who} gives {b} to {other}. How many are left?'),
                     [a - b], 'integer', hint_change,
                     ([f'{who} en donne {b} : il en reste moins, on enlève.', f'{a} − {b} = {a - b}',
                       f'Il reste {_nfr(a - b, fr)} à {who}.'],
                      [f'{who} gives {b} away: fewer are left, so we take away.', f'{a} − {b} = {a - b}',
                       f'{who} has {_nen(a - b, en)} left.']),
                     shape=I.emoji_set(icon, a, per_row=10) if level == 'easy' else None)
    a = random.randint(6, hi)
    b = random.randint(1, a - 1)
    return typed((f'{who} a {a} {fr}. {other} en a {b}. Combien {_de(fr)} {who} a-t-{_pron(who)} de plus {_que(other)} ?',
                  f'{who} has {a} {en}. {other} has {b}. How many more {en} does {who} have than {other}?'),
                 [a - b], 'integer',
                 ('Dessine les deux collections et fais des paires : combien d’objets n’ont pas de partenaire ?',
                  'Draw both groups and make pairs: how many objects have no partner?'),
                 ([f'{who} en a {a} et {other} en a {b} : on cherche l’écart entre les deux.', f'{a} − {b} = {a - b}',
                   f'{who} en a {a - b} de plus {_que(other)}.'],
                  [f'{who} has {a} and {other} has {b}: find the difference between them.', f'{a} − {b} = {a - b}',
                   f'{who} has {a - b} more than {other}.']))


# ── E1.14 Equal groups ───────────────────────────────────────────────────────

def g2_equal_groups_gen(level='easy'):
    """Equal groups and sharing: meaning of × and ÷ (066)."""
    icon = pick(['🍪', '🍓', '⚽', '🌸', '🐟'])
    g, e = random.randint(2, 4 if level == 'easy' else 5), random.randint(2, 5)
    pic = I.equal_groups(g, e, icon)
    jumps = ', '.join(str(e * k) for k in range(1, g + 1))
    adds = ' + '.join([str(e)] * g)
    if level == 'easy':
        # the hint only starts the skip count: the full count ends on the answer
        return typed((f'Il y a {g} assiettes avec {e} {icon} dans chacune. Combien de {icon} en tout ?',
                      f'There are {g} plates with {e} {icon} on each. How many {icon} in all?'),
                     [g * e], 'integer',
                     (f'Compte par bonds de {e} : un bond pour chaque assiette.', f'Skip count by {e}: one jump for each plate.'),
                     ([f'Compte par bonds de {e} : {jumps}.', f'{adds} = {g * e}', f'{g} groupes de {e} = {g * e}'],
                      [f'Skip count by {e}: {jumps}.', f'{adds} = {g * e}', f'{g} groups of {e} = {g * e}']), shape=pic)
    if level == 'medium':
        correct = (f'{g} groupes de {e}', f'{g} groups of {e}')
        each_fb = (f'Recount the objects on one plate: there are {e}.', f'Recompte les objets dans une assiette : il y en a {e}.')
        wrong = [((f'{e} groupes de {g}', f'{e} groups of {g}'), 'swapped',
                  f'Swapped: there are {g} plates (groups) with {e} on each.', f'C’est inversé : il y a {g} assiettes (groupes) avec {e} dans chacune.')
                 if e != g else None,
                 ((f'{g} groupes de {e + 1}', f'{g} groups of {e + 1}'), 'miscount_each') + each_fb,
                 ((f'{g + 1} groupes de {e}', f'{g + 1} groups of {e}'), 'miscount_groups',
                  f'Recount the plates: there are {g}.', f'Recompte les assiettes : il y en a {g}.'),
                 ((f'1 groupe de {g * e}', f'1 group of {g * e}'), 'one_group',
                  f'The objects are not all in one group: there are {g} plates.', f'Les objets ne sont pas dans un seul groupe : il y a {g} assiettes.'),
                 ((f'{g} groupes de {e - 1}', f'{g} groups of {e - 1}'), 'miscount_each') + each_fb,
                 ((f'{g} groupes de {e + 2}', f'{g} groups of {e + 2}'), 'miscount_each') + each_fb]
        return mc(('Que montre cette image ?', 'What does this picture show?'), correct, wrong,
                  ('Compte les assiettes, puis les objets dans une assiette.', 'Count the plates, then the objects on one plate.'),
                  ([f'Il y a {g} assiettes et {e} {icon} dans chacune.', f'{adds} = {g * e}', f'L’image montre {g} groupes de {e}.'],
                   [f'There are {g} plates and {e} {icon} on each.', f'{adds} = {g * e}', f'The picture shows {g} groups of {e}.']),
                  shape=pic)
    total = g * e
    return typed((f'On partage également {total} {icon} sur {g} assiettes. Combien de {icon} dans chaque assiette ?',
                  f'{total} {icon} are shared equally on {g} plates. How many {icon} on each plate?'),
                 [e], 'integer', ('Distribue un objet à la fois dans chaque assiette.', 'Deal out one object at a time to each plate.'),
                 ([f'On distribue les {total} {icon} un à la fois sur les {g} assiettes.', f'{adds} = {total}',
                   f'Il y a {e} {icon} dans chaque assiette.'],
                  [f'Deal the {total} {icon} out one at a time onto the {g} plates.', f'{adds} = {total}',
                   f'There are {e} {icon} on each plate.']),
                 shape=[I.emoji_set(icon, total, per_row=10), I.equal_groups(g, 0, icon)])


# ── E1.15 True equality / E1.16 Missing number ───────────────────────────────

def _expr(v, hi):
    if random.random() < 0.5 and v > 0:
        a = random.randint(0, v)
        return f'{a} + {v - a}'
    b = random.randint(0, hi - v)
    return f'{v + b} − {b}'


def g1_true_equality_gen(level='easy'):
    """Is 3 + 2 = 6 − 1 true? (068, 069)"""
    hi = 10 if level == 'easy' else 20
    v = random.randint(2, hi - 2)
    left, right = _expr(v, hi), _expr(v, hi)
    while right == left:
        right = _expr(v, hi)
    correct = f'{left} = {right}'
    wrong = set()
    while len(wrong) < 4:
        w = v + random.choice([-2, -1, 1, 2])
        if 0 <= w <= hi:
            wrong.add(f'{_expr(v, hi)} = {_expr(w, hi)}')
    return mc(('Quelle égalité est **vraie** ?', 'Which equality is **true**?'), correct, sorted(wrong),
              ('Calcule les deux côtés du signe =. Ils doivent être pareils.', 'Work out both sides of the = sign. They must be the same.'),
              (f'{left} = {v} et {right} = {v}.', f'{left} = {v} and {right} = {v}.'))


def g1_missing_number_gen(level='easy'):
    """□ + 4 = 9 and the other forms (093)."""
    hi = 10 if level == 'easy' else 20
    a = random.randint(1, hi - 1)
    b = random.randint(1, hi - a)
    if b == a and hi - a > 1:                # the hint shows one addend: it must not equal the hidden one
        b = random.choice([x for x in range(1, hi - a + 1) if x != a])
    c = a + b
    # The hint gives a way to start (count on, or the related operation) using only
    # the numbers that are shown — never the hidden one.
    add_from_b = (f'Pars de {b} et compte jusqu’à {c} sur tes doigts. Tu peux aussi calculer {c} − {b}.',
                  f'Start at {b} and count up to {c} on your fingers. You can also work out {c} − {b}.')
    add_from_a = (f'Pars de {a} et compte jusqu’à {c} sur tes doigts. Tu peux aussi calculer {c} − {a}.',
                  f'Start at {a} and count up to {c} on your fingers. You can also work out {c} − {a}.')
    take_away = (f'Combien faut-il enlever à {c} pour qu’il reste {a} ? Compte de {a} jusqu’à {c}.',
                 f'How many must you take from {c} to leave {a}? Count from {a} up to {c}.')
    put_back = (f'On a enlevé {b} et il reste {a}. Remets les {b} pour retrouver le nombre du début.',
                f'{b} were taken away and {a} are left. Put the {b} back to find the starting number.')
    rev = ('Le signe = veut dire « pareil que » : ', 'The = sign means “the same as”: ')
    forms = [(f'? + {b} = {c}', a, add_from_b, f'{c} − {b} = {a}'),
             (f'{a} + ? = {c}', b, add_from_a, f'{c} − {a} = {b}'),
             (f'{c} − ? = {a}', b, take_away, f'{c} − {a} = {b}'),
             (f'? − {b} = {a}', c, put_back, f'{a} + {b} = {c}'),
             (f'{c} = ? + {b}', a, (rev[0] + add_from_b[0], rev[1] + add_from_b[1]), f'{c} − {b} = {a}'),
             (f'{a} = {c} − ?', b, (rev[0] + take_away[0], rev[1] + take_away[1]), f'{c} − {a} = {b}')]
    pool = forms[:2] if level == 'easy' else forms[:4] if level == 'medium' else forms
    expr, ans, hint, work = pick(pool)
    filled = expr.replace('?', str(ans))
    return typed((f'Quel nombre cache le « ? » : **{expr}**', f'Which number is hiding under the “?”: **{expr}**'), [ans], 'integer',
                 hint, ([work, f'Donc ? = {ans} : {filled}'], [work, f'So ? = {ans}: {filled}']))
