"""
numeration.py — Grade-3 number-sense generators.

Topics (from content.md Thème 1, sections 1-3):
  read_number_gen         QCM     – read {n} in French words
  write_number_gen        typed   – write in digits from French words
  digit_position_gen      QCM     – which position holds digit d in n?
  digit_value_gen         typed   – what is the value of digit d in n?
  expanded_form_gen       typed   – compute a+b+c+d expanded form
  decomposition_match_gen mix_match – number ↔ decomposition string
  base10_match_gen        mix_match – number ↔ "X centaines Y dizaines Z unités"
  build_number_gen        ordering  – sort place-value tiles into ascending order
  order_numbers_gen       ordering  – order 4-5 numbers from smallest to largest

Difficulty governs the numeric range:
  easy   → 3-digit numbers (100-999)
  medium → 4-digit numbers, no internal zeros (1000-9999)
  hard   → 4-digit numbers, may include internal zeros
"""

import random

from quiz import illustrations as I
from .base import _tagged_shuffle_mc

# ─── French / English number words ────────────────────────────────────────────

_ONES_FR = [
    'zéro', 'un', 'deux', 'trois', 'quatre', 'cinq', 'six', 'sept',
    'huit', 'neuf', 'dix', 'onze', 'douze', 'treize', 'quatorze',
    'quinze', 'seize', 'dix-sept', 'dix-huit', 'dix-neuf',
]
_TENS_FR = {
    2: 'vingt', 3: 'trente', 4: 'quarante',
    5: 'cinquante', 6: 'soixante',
}

_ONES_EN = [
    'zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven',
    'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen', 'fourteen',
    'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen',
]
_TENS_EN = [
    '', '', 'twenty', 'thirty', 'forty',
    'fifty', 'sixty', 'seventy', 'eighty', 'ninety',
]


def _to_fr(n: int) -> str:
    """Integer 0-9 999 → French words."""
    if n < 20:
        return _ONES_FR[n]
    if n < 70:
        t, u = divmod(n, 10)
        tw = _TENS_FR[t]
        if u == 0:
            return tw
        if u == 1:
            return f'{tw} et un'
        return f'{tw}-{_ONES_FR[u]}'
    if n < 80:
        rem = n - 60  # 10-19
        if rem == 11:
            return 'soixante et onze'
        return f'soixante-{_ONES_FR[rem]}'
    if n < 100:
        rem = n - 80  # 0-19
        if rem == 0:
            return 'quatre-vingts'
        return f'quatre-vingt-{_ONES_FR[rem]}'
    if n < 200:
        rest = n - 100
        return 'cent' if rest == 0 else f'cent {_to_fr(rest)}'
    if n < 1000:
        c, rest = divmod(n, 100)
        c_word = _ONES_FR[c]
        if rest == 0:
            return f'{c_word} cents'
        return f'{c_word} cent {_to_fr(rest)}'
    if n < 2000:
        rest = n - 1000
        return 'mille' if rest == 0 else f'mille {_to_fr(rest)}'
    m, rest = divmod(n, 1000)
    m_word = _ONES_FR[m]
    return f'{m_word} mille' if rest == 0 else f'{m_word} mille {_to_fr(rest)}'


def _to_en(n: int) -> str:
    """Integer 0-9 999 → English words."""
    if n < 20:
        return _ONES_EN[n]
    if n < 100:
        t, u = divmod(n, 10)
        if u == 0:
            return _TENS_EN[t]
        return f'{_TENS_EN[t]}-{_ONES_EN[u]}'
    if n < 1000:
        c, rest = divmod(n, 100)
        s = f'{_ONES_EN[c]} hundred'
        if rest:
            s += f' {_to_en(rest)}'
        return s
    m, rest = divmod(n, 1000)
    s = f'{_to_en(m)} thousand'
    if rest:
        s += f' {_to_en(rest)}'
    return s


# ─── place names that actually occur (hints never mention absent places) ─────

_PLACES_FR = ['milliers', 'centaines', 'dizaines', 'unités']
_PLACES_EN = ['thousands', 'hundreds', 'tens', 'ones']


def _places(max_n):
    """(fr list, en list) of place names, biggest first, for numbers up to max_n."""
    k = 4 if max_n >= 1000 else 3 if max_n >= 100 else 2
    return _PLACES_FR[4 - k:], _PLACES_EN[4 - k:]


def _join(words, last):
    return words[0] if len(words) == 1 else ', '.join(words[:-1]) + f' {last} ' + words[-1]


def _places_text(max_n):
    """('centaines, dizaines et unités', 'hundreds, tens and ones')."""
    fr, en = _places(max_n)
    return _join(fr, 'et'), _join(en, 'and')


def _expand_parts(n):
    parts = []
    if n >= 1000:
        parts.append(f'{(n // 1000) * 1000}')
    if (n // 100) % 10:
        parts.append(f'{((n // 100) % 10) * 100}')
    if (n // 10) % 10:
        parts.append(f'{((n // 10) % 10) * 10}')
    if n % 10:
        parts.append(f'{n % 10}')
    return parts or ['0']


# ─── level ranges ──────────────────────────────────────────────────────────────

def _pick_n(level: str) -> int:
    """Random number appropriate to the difficulty level."""
    if level == 'easy':
        # 3-digit, avoid leading-zero confusion
        return random.randint(100, 999)
    elif level == 'medium':
        # 4-digit, tens digit ≠ 0 (no internal zeros)
        n = random.randint(1000, 9999)
        while (n // 10) % 10 == 0 or (n // 100) % 10 == 0:
            n = random.randint(1000, 9999)
        return n
    else:  # hard
        # 4-digit, may have internal zeros — tests place-value robustness
        return random.randint(1000, 9999)


# ─── 1. read_number_gen ────────────────────────────────────────────────────────

def read_number_gen(level: str = 'medium') -> dict:
    """
    QCM — given digits, choose the correct French reading.
    Distractors: permutations of place values.
    """
    n = _pick_n(level)
    correct_fr = _to_fr(n)
    correct_en = _to_en(n)

    # Build plausible distractors by tweaking place values
    def _distract_variants():
        variants = []
        c, d, u = (n // 100) % 10, (n // 10) % 10, n % 10
        th = n // 1000

        # Swap hundreds and tens
        if level in ('medium', 'hard') and th > 0:
            v = th * 1000 + d * 100 + c * 10 + u
        else:
            v = c * 100 + d + u * 10  # swap d and u
        if v != n and 100 <= v <= 9999:
            variants.append((v, 'inversion',
                             'Check the position of each digit.',
                             'Vérifie la position de chaque chiffre.'))

        # Off by one hundred
        v2 = n + 100
        if v2 <= 9999:
            variants.append((v2, 'place_value',
                             'Watch out for the hundreds.',
                             'Attention aux centaines.'))

        # Off by one thousand (for 4-digit numbers)
        if n >= 1000:
            v3 = n - 1000
            if v3 >= 100:
                variants.append((v3, 'place_value',
                                 'Did you forget the thousands?',
                                 'As-tu oublié les milliers ?'))

        # Replace units digit
        u_new = (u + 3) % 10
        v4 = n - u + u_new
        if v4 != n:
            variants.append((v4, 'digit_error',
                             'Reread the units digit.',
                             'Relis le chiffre des unités.'))

        return variants

    distractors = _distract_variants()
    # Build choices list manually (labels are words)
    seen = {correct_fr}
    pool = []
    for (dv, etype, fb_en, fb_fr) in distractors:
        lbl_fr = _to_fr(dv)
        lbl_en = _to_en(dv)
        if lbl_fr not in seen:
            seen.add(lbl_fr)
            pool.append({
                'label': lbl_fr,
                'label_en': lbl_en,
                'correct': False,
                'error_type': etype,
                'feedback_en': fb_en,
                'feedback_fr': fb_fr,
            })
        if len(pool) == 4:
            break
    # Padding with nearby numbers if needed
    pad = 1
    while len(pool) < 4:
        v = n + pad * 11
        if v <= 9999:
            lbl = _to_fr(v)
            lbl_en = _to_en(v)
            if lbl not in seen:
                seen.add(lbl)
                pool.append({'label': lbl, 'label_en': lbl_en, 'correct': False,
                             'error_type': 'distractor', 'feedback_en': '', 'feedback_fr': ''})
        pad += 1
    pos = random.randint(0, 4)
    pool.insert(pos, {'label': correct_fr, 'label_en': correct_en, 'correct': True,
                      'error_type': '', 'feedback_en': '', 'feedback_fr': ''})
    choices = pool[:5]

    return {
        'q_type': 'multiple_choice',
        'prompt_fr': f'Comment lit-on le nombre **{n}** ?',
        'prompt_en': f'How do you read the number **{n}**?',
        'hint_fr': f'Lis chaque groupe : {", ".join(_places(n)[0])}.',
        'hint_en': f'Read each group: {", ".join(_places(n)[1])}.',
        'shape_data': [],
        'choices': choices,
        'correct_answers': [correct_fr],
        'time_limit': 30,
        'points': 1,
        'explanation_fr': (
            f'Le nombre {n} se lit : {correct_fr}.\n'
            f'Lis de gauche à droite : {" → ".join(_places(n)[0])}.'
        ),
        'explanation_en': (
            f'The number {n} is read: {correct_en}.\n'
            f'Read left to right: {" → ".join(_places(n)[1])}.'
        ),
    }


# ─── 2. write_number_gen ──────────────────────────────────────────────────────

def write_number_gen(level: str = 'medium') -> dict:
    """
    Typed — given the number in words (in the session language), write the digits.
    """
    n = _pick_n(level)
    words_fr = _to_fr(n)
    words_en = _to_en(n)

    return {
        'q_type': 'text_input',
        'prompt_fr': f'Écris en chiffres : **{words_fr}**',
        'prompt_en': f'Write in digits: **{words_en}**',
        'hint_fr': f'Identifie les {_places_text(n)[0]}.',
        'hint_en': f'Identify the {_places_text(n)[1]}.',
        'shape_data': [],
        'choices': [],
        'correct_answers': [str(n)],
        'time_limit': 30,
        'points': 1,
        'explanation_fr': f'« {words_fr} » = {" + ".join(_expand_parts(n))} = **{n}**.',
        'explanation_en': f'"{words_en}" = {" + ".join(_expand_parts(n))} = **{n}**.',
    }


# ─── 3. digit_position_gen ────────────────────────────────────────────────────

_POSITIONS_FR = {0: 'unités', 1: 'dizaines', 2: 'centaines', 3: 'milliers'}
_POSITIONS_EN = {0: 'ones', 1: 'tens', 2: 'hundreds', 3: 'thousands'}


def digit_position_gen(level: str = 'medium') -> dict:
    """
    QCM — given n and a digit d (non-zero, unique in n), identify its position.
    """
    # Ensure digit appears exactly once and is non-zero
    for _ in range(200):
        n = _pick_n(level)
        digits = [n % 10, (n // 10) % 10, (n // 100) % 10, (n // 1000) % 10]
        # Non-zero digits appearing exactly once
        candidates = [pos for pos in range(4) if digits[pos] != 0 and digits.count(digits[pos]) == 1]
        if candidates:
            pos_idx = random.choice(candidates)
            d = digits[pos_idx]
            break
    else:
        n, pos_idx, d = 312, 2, 3  # fallback

    correct_fr = _POSITIONS_FR[pos_idx]
    correct_en = _POSITIONS_EN[pos_idx]

    # Distractors: adjacent positions
    other_pos = [p for p in range(4) if p != pos_idx]
    random.shuffle(other_pos)
    distractors = [
        (_POSITIONS_FR[p], 'wrong_position',
         "Count from the right: ones, tens, hundreds, thousands.",
         "Compte depuis la droite : unités, dizaines, centaines, milliers.")
        for p in other_pos[:3]
    ]
    # 4th distractor: "mille" confuse
    distractors.append(('dizaines de mille', 'wrong_position',
                        'There are no ten thousands here.', 'Il n\'y a pas de dizaines de mille ici.'))

    seen = {correct_fr}
    pool = []
    for (lbl, etype, fb_en, fb_fr) in distractors:
        if lbl not in seen:
            seen.add(lbl)
            pool.append({'label': lbl, 'correct': False,
                         'error_type': etype, 'feedback_en': fb_en, 'feedback_fr': fb_fr})
        if len(pool) == 4:
            break

    insert_pos = random.randint(0, 4)
    pool.insert(insert_pos, {'label': correct_fr, 'correct': True,
                              'error_type': '', 'feedback_en': '', 'feedback_fr': ''})
    choices = pool[:5]

    return {
        'q_type': 'multiple_choice',
        'prompt_fr': f'Dans le nombre {n}, quelle est la position du chiffre {d} ?',
        'prompt_en': f'In the number {n}, what is the position of the digit {d}?',
        'hint_fr': f'Lis de droite à gauche : {", ".join(reversed(_places(n)[0]))}.',
        'hint_en': f'Read right to left: {", ".join(reversed(_places(n)[1]))}.',
        'shape_data': [],
        'choices': choices,
        'correct_answers': [correct_fr],
        'time_limit': 25,
        'points': 1,
        'explanation_fr': (
            f'Dans {n}, le chiffre {d} est en position des **{correct_fr}**.\n'
            f'Compte de droite à gauche : 1re position = unités, 2e = dizaines, 3e = centaines'
            f'{", 4e = milliers" if n >= 1000 else ""}.'
        ),
        'explanation_en': (
            f'In {n}, the digit {d} is in the **{correct_en}** position.\n'
            f'Count from the right: 1st place = ones, 2nd = tens, 3rd = hundreds'
            f'{", 4th = thousands" if n >= 1000 else ""}.'
        ),
    }


# ─── 4. digit_value_gen ───────────────────────────────────────────────────────

def digit_value_gen(level: str = 'medium') -> dict:
    """
    Typed — given n and a digit d, find its place value (e.g. digit 3 in 312 → 300).
    """
    multipliers = [1, 10, 100, 1000]

    for _ in range(200):
        n = _pick_n(level)
        digits = [n % 10, (n // 10) % 10, (n // 100) % 10, (n // 1000) % 10]
        candidates = [pos for pos in range(4) if digits[pos] != 0 and digits.count(digits[pos]) == 1]
        if candidates:
            pos_idx = random.choice(candidates)
            d = digits[pos_idx]
            value = d * multipliers[pos_idx]
            break
    else:
        n, d, value = 312, 3, 300

    pos_fr = _POSITIONS_FR[pos_idx]
    pos_en = _POSITIONS_EN[pos_idx]

    return {
        'q_type': 'text_input',
        'prompt_fr': f'Dans le nombre **{n}**, quelle est la valeur du chiffre **{d}** ?',
        'prompt_en': f'In the number **{n}**, what is the value of the digit **{d}**?',
        'hint_fr': f'Le chiffre {d} est en position des {pos_fr}.',
        'hint_en': f'The digit {d} is in the {pos_en} position.',
        'shape_data': [],
        'choices': [],
        'correct_answers': [str(value)],
        'time_limit': 25,
        'points': 1,
        'explanation_fr': (
            f'Le chiffre {d} est en position des {pos_fr}.\n'
            f'Sa valeur = {d} × {multipliers[pos_idx]} = **{value}**.'
        ),
        'explanation_en': (
            f'The digit {d} is in the {pos_en} position.\n'
            f'Its value = {d} × {multipliers[pos_idx]} = **{value}**.'
        ),
    }


# ─── 5. expanded_form_gen ─────────────────────────────────────────────────────

def expanded_form_gen(level: str = 'medium') -> dict:
    """
    Typed — given an expanded form like 300 + 10 + 2, compute the number.
    """
    n = _pick_n(level)

    expanded = ' + '.join(_expand_parts(n))   # zero places are skipped

    return {
        'q_type': 'text_input',
        'prompt_fr': f'Calcule : **{expanded}**',
        'prompt_en': f'Calculate: **{expanded}**',
        'hint_fr': "Chaque terme donne la valeur d'une position : place chaque chiffre à son rang, puis additionne.",
        'hint_en': 'Each term gives the value of one place: put each digit in its place, then add.',
        'shape_data': [],
        'choices': [],
        'correct_answers': [str(n)],
        'time_limit': 25,
        'points': 1,
        'explanation_fr': f'{expanded} = **{n}**',
        'explanation_en': f'{expanded} = **{n}**',
    }


# ─── 6. decomposition_match_gen ───────────────────────────────────────────────

def decomposition_match_gen(level: str = 'medium') -> dict:
    """
    Mix & match — match each number to its expanded decomposition.
    3-4 pairs to avoid cognitive overload.
    """
    count = 3 if level == 'easy' else 4

    numbers = []
    seen = set()
    while len(numbers) < count:
        n = _pick_n(level)
        if n not in seen:
            seen.add(n)
            numbers.append(n)

    def _expand(n):
        parts = []
        if n >= 1000:
            parts.append(f'{(n // 1000) * 1000}')
        if (n // 100) % 10:
            parts.append(f'{((n // 100) % 10) * 100}')
        if (n // 10) % 10:
            parts.append(f'{((n // 10) % 10) * 10}')
        if n % 10:
            parts.append(f'{n % 10}')
        return ' + '.join(parts) if parts else '0'

    pairs = [{'left': str(n), 'right': _expand(n)} for n in numbers]

    return {
        'q_type': 'mix_match',
        'prompt_fr': 'Relie chaque nombre à sa décomposition.',
        'prompt_en': 'Match each number to its decomposition.',
        'hint_fr': f'Décompose chaque nombre en {_places_text(max(numbers))[0]}.',
        'hint_en': f'Break each number into {_places_text(max(numbers))[1]}.',
        'shape_data': [],
        'choices': [],
        'pairs': pairs,
        'correct_answers': [p['right'] for p in pairs],
        'time_limit': 45,
        'points': count,
        'explanation_fr': '\n'.join(f'{p["left"]} = {p["right"]}' for p in pairs),
        'explanation_en': '\n'.join(f'{p["left"]} = {p["right"]}' for p in pairs),
    }


# ─── 7. base10_match_gen ──────────────────────────────────────────────────────

def base10_match_gen(level: str = 'medium') -> dict:
    """
    Mix & match — match each number to its centaines/dizaines/unités description.
    3-4 pairs.
    """
    count = 3 if level == 'easy' else 4

    numbers = []
    seen = set()
    while len(numbers) < count:
        n = _pick_n(level)
        if n not in seen:
            seen.add(n)
            numbers.append(n)

    def _base10_fr(n):
        th = n // 1000
        c = (n // 100) % 10
        d = (n // 10) % 10
        u = n % 10
        parts = []
        if th:
            parts.append(f'{th} millier{"s" if th > 1 else ""}')
        if c:
            parts.append(f'{c} centaine{"s" if c > 1 else ""}')
        if d:
            parts.append(f'{d} dizaine{"s" if d > 1 else ""}')
        if u:
            parts.append(f'{u} unité{"s" if u > 1 else ""}')
        return ' '.join(parts) if parts else '0 unité'

    def _base10_en(n):
        th, c, d, u = n // 1000, (n // 100) % 10, (n // 10) % 10, n % 10
        parts = []
        if th: parts.append(f'{th} thousand{"s" if th > 1 else ""}')
        if c:  parts.append(f'{c} hundred{"s" if c > 1 else ""}')
        if d:  parts.append(f'{d} ten{"s" if d > 1 else ""}')
        if u:  parts.append(f'{u} one{"s" if u > 1 else ""}')
        return ' '.join(parts) if parts else '0 ones'

    pairs = [{'left': str(n), 'right': _base10_fr(n), 'right_en': _base10_en(n)} for n in numbers]

    return {
        'q_type': 'mix_match',
        'prompt_fr': 'Associe chaque nombre à sa représentation en base 10.',
        'prompt_en': 'Match each number to its base-10 representation.',
        'hint_fr': f'Compte les {_places_text(max(numbers))[0]} de chaque nombre.',
        'hint_en': f'Count the {_places_text(max(numbers))[1]} of each number.',
        'shape_data': [],
        'choices': [],
        'pairs': pairs,
        'correct_answers': [p['right'] for p in pairs],
        'time_limit': 45,
        'points': count,
        'explanation_fr': '\n'.join(f'{p["left"]} → {p["right"]}' for p in pairs),
        'explanation_en': '\n'.join(f'{p["left"]} → {p["right_en"]}' for p in pairs),
    }


# ─── 8. build_number_gen ──────────────────────────────────────────────────────
#
# Composing a number from its place-value parts (the review rejected the old
# « order the blocks » task: the order of the terms of a sum does not matter).
#   easy   → base-ten blocks (hundreds, tens, ones) drawn: type the number
#   medium → « Quels blocs forment 4 372 ? »: pick the right sum of place values
#   hard   → the same with an internal zero, or an unusual grouping
#            (« 2 centaines et 13 dizaines ») to type

_PLACE_VALUES = [1000, 100, 10, 1]
_PLACE_ONE_FR = ['millier', 'centaine', 'dizaine', 'unité']
_PLACE_ONE_EN = ['thousand', 'hundred', 'ten', 'one']


def _n_fr(n: int) -> str:
    """« 4 372 » with a no-break space (French), « 372 » unchanged."""
    return f'{n:,}'.replace(',', chr(160))


def _sum_labels(parts):
    """(fr, en) labels of a sum of place values: ('4 000 + 300 + 2', '4000 + 300 + 2')."""
    return ' + '.join(_n_fr(p) for p in parts), ' + '.join(str(p) for p in parts)


def _count_words(k, i):
    return (f'{k} {_PLACE_ONE_FR[i]}{"s" if k > 1 else ""}', f'{k} {_PLACE_ONE_EN[i]}{"s" if k > 1 else ""}')


def _digits4(n):
    return [n // 1000, (n // 100) % 10, (n // 10) % 10, n % 10]


def _build_from_blocks(n):
    c, d, u = _digits4(n)[1:]
    parts = [p for p in (c * 100, d * 10, u) if p]
    sum_fr, sum_en = _sum_labels(parts)
    lines_fr = [f'{_count_words(k, i + 1)[0]} = {k * v}' for i, (k, v) in enumerate(zip((c, d, u), (100, 10, 1))) if k]
    lines_en = [f'{_count_words(k, i + 1)[1]} = {k * v}' for i, (k, v) in enumerate(zip((c, d, u), (100, 10, 1))) if k]
    if d == 0:
        lines_fr.append('Il n’y a aucun bâtonnet : 0 dizaine.')
        lines_en.append('There are no rods: 0 tens.')
    return {
        'q_type': 'text_input',
        'prompt_fr': 'Quel nombre forment ces blocs ?',
        'prompt_en': 'What number do these blocks make?',
        'hint_fr': 'Une plaque vaut 100, un bâtonnet vaut 10 et un petit cube vaut 1. Compte chaque sorte de blocs.',
        'hint_en': 'A flat is 100, a rod is 10 and a small cube is 1. Count each kind of block.',
        'shape_data': [I.base_ten(c, d, u)],
        'show_illustration': True,
        'choices': [],
        'answer_type': 'integer',
        'correct_answers': [str(n)],
        'time_limit': 45,
        'points': 1,
        'explanation_fr': '\n'.join(lines_fr + [f'{sum_fr} = {n}']),
        'explanation_en': '\n'.join(lines_en + [f'{sum_en} = {n}']),
    }


def _build_choose_blocks(n):
    digits = _digits4(n)
    parts = [d * v for d, v in zip(digits, _PLACE_VALUES) if d]
    seen_sums = {n}
    wrong = []

    def add(values, err, fb_en, fb_fr):
        values = [v for v in values if v]
        if len(values) < 2 or sum(values) in seen_sums:
            return
        seen_sums.add(sum(values))
        wrong.append((_sum_labels(values), err, fb_en, fb_fr))

    nz = [i for i, d in enumerate(digits) if d]          # places that hold a non-zero digit
    # 1. a digit given one place too low (e.g. 7 tens written as 7)
    for i in reversed(nz):
        if i < 3:
            vals = [d * v for d, v in zip(digits, _PLACE_VALUES)]
            vals[i] = digits[i] * _PLACE_VALUES[i + 1]
            pf, pe = _PLACE_ONE_FR[i] + 's', _PLACE_ONE_EN[i] + 's'
            add(vals, 'place_too_low', f'The {digits[i]} is in the {pe} place: it is worth {digits[i] * _PLACE_VALUES[i]}, not {vals[i]}.',
                f'Le {digits[i]} est à la position des {pf} : il vaut {_n_fr(digits[i] * _PLACE_VALUES[i])}, pas {vals[i]}.')
    # 2. a zero that was skipped: the next digits slide one place up
    if 0 in digits[1:3]:
        z = digits.index(0, 1)
        shifted = digits[:z] + digits[z + 1:] + [0]
        add([d * v for d, v in zip(shifted, _PLACE_VALUES)], 'skipped_zero',
            'The 0 holds a place: the digits after it keep their places.', 'Le 0 garde une place : les chiffres après lui ne changent pas de position.')
    # 3. two digits swapped
    for a, b in [(1, 2), (2, 3), (0, 1)]:
        if digits[a] != digits[b]:
            sw = digits[:]
            sw[a], sw[b] = sw[b], sw[a]
            add([d * v for d, v in zip(sw, _PLACE_VALUES)], 'swapped_digits',
                'Two digits have changed places: check each digit’s position.', 'Deux chiffres ont changé de place : vérifie la position de chaque chiffre.')
    # 4. face value of the digits
    i = nz[0] if nz[0] < 3 else 3
    ex_fr = f'{digits[i]} {_PLACE_ONE_FR[i]}{"s" if digits[i] > 1 else ""}, c’est {_n_fr(digits[i] * _PLACE_VALUES[i])}, pas {digits[i]}'
    ex_en = f'{digits[i]} {_PLACE_ONE_EN[i]}{"s" if digits[i] > 1 else ""} is {digits[i] * _PLACE_VALUES[i]}, not {digits[i]}'
    add([d for d in digits if d], 'face_value', f'These are the digits, not their values: {ex_en}.',
        f'Ce sont les chiffres, pas leur valeur : {ex_fr}.')
    # 5. a digit one too many / few (counting slip)
    for i in nz:
        vals = [d * v for d, v in zip(digits, _PLACE_VALUES)]
        vals[i] = (digits[i] + (1 if digits[i] < 9 else -1)) * _PLACE_VALUES[i]
        add(vals, 'miscount', 'Check the digit in each place again.', 'Vérifie encore le chiffre de chaque position.')
    # most telling mistakes first: one place too low, the skipped zero, a swap
    rank = {'place_too_low': 0, 'skipped_zero': 1, 'swapped_digits': 2, 'face_value': 3, 'miscount': 4}
    first = sorted(wrong, key=lambda w: (rank[w[1]], wrong.index(w)))
    wrong = [first[0]] + sorted(first[1:], key=lambda w: (rank[w[1]] if w[1] != 'place_too_low' else 2.5, wrong.index(w)))
    sum_fr, sum_en = _sum_labels(parts)
    words_fr = [_count_words(d, i)[0] for i, d in enumerate(digits) if d]
    words_en = [_count_words(d, i)[1] for i, d in enumerate(digits) if d]
    zero_fr = [f'Le 0 veut dire : aucune {_PLACE_ONE_FR[i]}.' for i, d in enumerate(digits) if d == 0 and i < 3]
    zero_en = [f'The 0 means: no {_PLACE_ONE_EN[i]}s.' for i, d in enumerate(digits) if d == 0 and i < 3]
    choices = _tagged_shuffle_mc((sum_fr, sum_en), wrong)
    return {
        'q_type': 'multiple_choice',
        'prompt_fr': f'Quels blocs forment le nombre **{_n_fr(n)}** ?',
        'prompt_en': f'Which blocks make the number **{n}**?',
        'hint_fr': 'Lis le nombre chiffre par chiffre : quelle est la valeur de chaque chiffre selon sa position ?',
        'hint_en': 'Read the number digit by digit: what is each digit worth in its place?',
        'shape_data': [],
        'choices': choices,
        'correct_answers': [sum_fr, sum_en],
        'time_limit': 45,
        'points': 1,
        'explanation_fr': '\n'.join([f'{_n_fr(n)} = ' + _join(words_fr, 'et')] + zero_fr + [f'{sum_fr} = {_n_fr(n)}']),
        'explanation_en': '\n'.join([f'{n} = ' + _join(words_en, 'and')] + zero_en + [f'{sum_en} = {n}']),
    }


def _build_regroup(n):
    """« 2 centaines, 13 dizaines et 5 unités » → 335: one place holds 10 or more."""
    digits = _digits4(n)
    th, c, d, u = digits
    if c >= 1 and random.random() < 0.5:         # trade 1 hundred for 10 tens
        groups = [th, c - 1, d + 10, u]
    else:                                         # trade 1 thousand for 10 hundreds
        groups = [th - 1, c + 10, d, u]
    words_fr = [_count_words(k, i)[0] for i, k in enumerate(groups) if k]
    words_en = [_count_words(k, i)[1] for i, k in enumerate(groups) if k]
    vals = [k * v for k, v in zip(groups, _PLACE_VALUES) if k]
    sum_fr, sum_en = _sum_labels(vals)
    big = next(i for i, k in enumerate(groups) if k >= 10)
    k = groups[big]
    trade_fr = (f'{k} {_PLACE_ONE_FR[big]}s = {_n_fr(k * _PLACE_VALUES[big])} '
                f'({_count_words(1, big - 1)[0]} et {_count_words(k - 10, big)[0] if k > 10 else "0 " + _PLACE_ONE_FR[big]})')
    trade_en = (f'{k} {_PLACE_ONE_EN[big]}s = {k * _PLACE_VALUES[big]} '
                f'({_count_words(1, big - 1)[1]} and {_count_words(k - 10, big)[1] if k > 10 else "0 " + _PLACE_ONE_EN[big] + "s"})')
    return {
        'q_type': 'text_input',
        'prompt_fr': f'Quel nombre est formé de **{_join(words_fr, "et")}** ?',
        'prompt_en': f'What number is made of **{_join(words_en, "and")}**?',
        'hint_fr': 'Trouve la valeur de chaque groupe de blocs, puis additionne. 10 blocs d’une sorte en font 1 de la sorte suivante.',
        'hint_en': 'Find the value of each group of blocks, then add. 10 blocks of one kind make 1 of the next kind.',
        'shape_data': [],
        'choices': [],
        'answer_type': 'integer',
        'correct_answers': [str(n)],
        'time_limit': 60,
        'points': 1,
        'explanation_fr': '\n'.join([trade_fr, f'{sum_fr} = {_n_fr(n)}']),
        'explanation_en': '\n'.join([trade_en, f'{sum_en} = {n}']),
    }


def build_number_gen(level: str = 'medium') -> dict:
    """Compose a number from place-value blocks (see the three forms above)."""
    if level == 'easy':
        c, d, u = random.randint(1, 5), random.randint(1, 9), random.randint(1, 9)
        if random.random() < 0.2:
            d = 0                                     # « 305 »: the empty tens place matters
        return _build_from_blocks(100 * c + 10 * d + u)
    if level == 'medium':
        n = _pick_n('medium')
        while n % 10 == 0:
            n = _pick_n('medium')
        return _build_choose_blocks(n)
    if random.random() < 0.5:
        # an internal zero (4 035, 6 207): the skipped-zero mistake becomes possible
        n = random.randint(1000, 9999)
        while 0 not in _digits4(n)[1:3] or n % 10 == 0 or _digits4(n)[1:3] == [0, 0]:
            n = random.randint(1000, 9999)
        return _build_choose_blocks(n)
    n = random.randint(1100, 9999)
    while 0 in _digits4(n):
        n = random.randint(1100, 9999)
    return _build_regroup(n)


# ─── 9. order_numbers_gen ─────────────────────────────────────────────────────

def order_numbers_gen(level: str = 'medium') -> dict:
    """
    Ordering — drag 4-5 numbers into ascending order.
    Difficulty controls how "close" the numbers are.
    """
    count = 4 if level == 'easy' else 5

    if level == 'easy':
        # Hundreds, spaced 10-150 apart
        base = random.randint(100, 800)
        gaps = sorted(random.sample(range(10, 200), count - 1))
        nums = [base] + [base + g for g in gaps]
    elif level == 'medium':
        # Mix of 3- and 4-digit numbers
        nums = sorted(random.sample(range(500, 5000), count))
    else:
        # 4-digit numbers, potentially close
        base = random.randint(1000, 8000)
        gaps = sorted(random.sample(range(1, 500), count - 1))
        nums = [base] + [base + g for g in gaps]

    # Ensure uniqueness and sort
    nums = sorted(list(set(nums)))[:count]
    items = [{'label': str(n), 'order': i + 1} for i, n in enumerate(nums)]
    fr_places, en_places = _places(max(nums))
    if len({len(str(n)) for n in nums}) > 1:
        hint_fr = ('Le nombre qui a le plus de chiffres est le plus grand. '
                   f'À nombre de chiffres égal, compare les {fr_places[0]}, puis les {fr_places[1]}…')
        hint_en = ('The number with more digits is larger. '
                   f'With the same number of digits, compare the {en_places[0]}, then the {en_places[1]}…')
    else:
        hint_fr = f"Compare d'abord les {fr_places[0]}, puis les {fr_places[1]}, et ainsi de suite."
        hint_en = f'Compare the {en_places[0]} first, then the {en_places[1]}, and so on.'

    return {
        'q_type': 'ordering',
        'prompt_fr': 'Range ces nombres du plus petit au plus grand.',
        'prompt_en': 'Sort these numbers from smallest to largest.',
        'hint_fr': hint_fr,
        'hint_en': hint_en,
        'shape_data': [],
        'choices': [],
        'items': items,
        'correct_answers': [str(n) for n in nums],
        'time_limit': 35,
        'points': 1,
        'explanation_fr': f'Ordre croissant : {" < ".join(str(n) for n in nums)}',
        'explanation_en': f'Ascending order: {" < ".join(str(n) for n in nums)}',
    }
