"""
Generators for: square numbers, prime numbers, even/odd numbers — all ≤ 200.
"""
import random
from .base import _shuffle_mc, _tagged_shuffle_mc

# ── precomputed sets (all values ≤ 200) ──────────────────────────────────────

def _sieve(limit):
    is_p = [True] * (limit + 1)
    is_p[0] = is_p[1] = False
    for i in range(2, int(limit ** 0.5) + 1):
        if is_p[i]:
            for j in range(i * i, limit + 1, i):
                is_p[j] = False
    return [n for n in range(2, limit + 1) if is_p[n]]


LIMIT       = 200
PRIMES      = _sieve(LIMIT)                                          # [2,3,5,…,199]
PRIMES_SET  = set(PRIMES)
SQUARES     = [n * n for n in range(1, 15) if n * n <= LIMIT]       # [1,4,9,…,196]
SQUARES_SET = set(SQUARES)
COMPOSITES  = [n for n in range(4, LIMIT + 1) if n not in PRIMES_SET]
NON_SQUARES = [n for n in range(2, LIMIT + 1) if n not in SQUARES_SET]
EVENS       = list(range(2, LIMIT + 1, 2))
ODDS        = list(range(1, LIMIT,     2))
EVEN_SQUARES = [n for n in SQUARES if n % 2 == 0]   # 4,16,36,64,100,144,196
ODD_PRIMES   = [p for p in PRIMES if p % 2 != 0]    # all primes except 2


# ── helpers ───────────────────────────────────────────────────────────────────

def _binary_mc(correct_label, wrong_label, wrong_error_type='', wrong_fb_en='', wrong_fb_fr=''):
    """Return shuffled 2-choice MC list with misconception metadata on the wrong choice."""
    choices = [
        {'label': correct_label, 'correct': True,  'error_type': '',              'feedback_en': '',          'feedback_fr': ''},
        {'label': wrong_label,   'correct': False, 'error_type': wrong_error_type, 'feedback_en': wrong_fb_en, 'feedback_fr': wrong_fb_fr},
    ]
    random.shuffle(choices)
    return choices


def _yesno(is_yes, wrong_error_type='', wrong_fb_en='', wrong_fb_fr=''):
    if is_yes:
        return _binary_mc('Yes', 'No', wrong_error_type, wrong_fb_en, wrong_fb_fr)
    else:
        return _binary_mc('No', 'Yes', wrong_error_type, wrong_fb_en, wrong_fb_fr)


def _smallest_factor(n):
    for p in range(2, n):
        if n % p == 0:
            return p
    return n


def _near_non_squares(sq, n=4):
    """Return n numbers close to sq that are NOT perfect squares."""
    out, seen = [], set()
    for d in range(1, 40):
        for x in (sq + d, sq - d):
            if x > 1 and x <= LIMIT and x not in SQUARES_SET and x not in seen:
                seen.add(x)
                out.append(str(x))
                if len(out) == n:
                    return out
    return out


def _near_composites(p, n=4):
    """Return n composites close to prime p."""
    out, seen = [], set()
    for d in range(1, 60):
        for x in (p + d, p - d):
            if x > 1 and x <= LIMIT and x not in PRIMES_SET and x not in seen:
                seen.add(x)
                out.append(str(x))
                if len(out) == n:
                    return out
    return out


def _near_odds(e, n=4):
    return [str(e + d) for d in (-3, -1, 1, 3) if (e + d) > 0 and (e + d) % 2 == 1][:n]


def _near_evens(o, n=4):
    """n even numbers close to the odd number o (o ± 1, o ± 3: an odd ± an odd is even)."""
    return [str(o + d) for d in (-1, 1, -3, 3, 5) if (o + d) > 0 and (o + d) % 2 == 0][:n]


def _factor_line(n):
    """« 81 = 3 × 27 » — the smallest divisor shows that a number is composite."""
    sf = _smallest_factor(n)
    return f'{n} = {sf} × {n // sf}'


def _prime_tests(n):
    """The primes to try before saying n is prime (p × p ≤ n)."""
    return [p for p in PRIMES if p * p <= n]


def _prime_why(n):
    """(fr, en) one-line reason why the prime n is prime."""
    tried = _prime_tests(n)
    if not tried:
        return (f'{n} n’a que 2 diviseurs : 1 et {n}.', f'{n} has only 2 factors: 1 and {n}.')
    t = ', '.join(map(str, tried))
    fr = f'pas par {t}' if len(tried) == 1 else 'ni par ' + t.replace(', ', ' ni par ')
    return (f'{n} ne se divise {fr} : ses seuls diviseurs sont 1 et {n}.',
            f'{n} cannot be divided evenly by {t.replace(", ", " or ")}: its only factors are 1 and {n}.')


def _composite_lines(values):
    """One factorisation per composite distractor: « 81 = 3 × 27 »."""
    return [_factor_line(int(v)) for v in values]


# ── SQUARE NUMBERS ─────────────────────────────────────────────────────────────

def squares_gen(level='medium'):
    if level == 'easy':
        # "Is N a perfect square?"  Yes / No
        pool = SQUARES[:7] + [n for n in NON_SQUARES if n < 50]
        n    = random.choice(pool)
        is_sq = n in SQUARES_SET
        r = int(n ** 0.5)
        while (r + 1) * (r + 1) <= n:
            r += 1
        if is_sq:
            why_fr = f'{r} × {r} = {n} : oui, {n} est un carré parfait.'
            why_en = f'{r} × {r} = {n}: yes, {n} is a perfect square.'
            fb_fr, fb_en = f'{r} × {r} = {n} : c’est un carré parfait.', f'{r} × {r} = {n}: it is a perfect square.'
        else:
            between_fr = f'{r} × {r} = {r * r} et {r + 1} × {r + 1} = {(r + 1) ** 2}'
            between_en = f'{r} × {r} = {r * r} and {r + 1} × {r + 1} = {(r + 1) ** 2}'
            why_fr = f'{between_fr} ; {n} est entre les deux, donc ce n’est pas un carré parfait.'
            why_en = f'{between_en}; {n} is in between, so it is not a perfect square.'
            fb_fr = f'{between_fr} : aucun entier multiplié par lui-même ne donne {n}.'
            fb_en = f'{between_en}: no whole number times itself gives {n}.'
        return {
            'q_type':          'multiple_choice',
            'prompt_en':       f'Is {n} a perfect square?',
            'prompt_fr':       f'{n} est-il un carré parfait ?',
            'hint_en':         f'Look for a whole number that, multiplied by itself, gives {n}.',
            'hint_fr':         f'Cherche un nombre entier qui, multiplié par lui-même, donne {n}.',
            'shape_data':      [],
            'choices':         _yesno(is_sq, wrong_error_type='square_check', wrong_fb_en=fb_en, wrong_fb_fr=fb_fr),
            'correct_answers': ['Yes' if is_sq else 'No'],
            'time_limit':      15,
            'points':          1,
            'explanation_en':  why_en + f'\nAnswer: {"yes" if is_sq else "no"}.',
            'explanation_fr':  why_fr + f'\nRéponse : {"oui" if is_sq else "non"}.',
        }

    elif level == 'medium':
        # 25% chance: mix_match — match N² to its value
        if random.random() < 0.25:
            bases  = random.sample(range(2, 13), 4)
            pairs  = [{'left': f'{b}²', 'right': str(b * b)} for b in bases]
            explanation_en = 'Correct pairs:\n' + '\n'.join(
                f'{p["left"]} = {p["right"]}' for p in pairs
            )
            explanation_fr = 'Paires correctes :\n' + '\n'.join(
                f'{p["left"]} = {p["right"]}' for p in pairs
            )
            return {
                'q_type':          'mix_match',
                'prompt_en':       'Match each expression to its value.',
                'prompt_fr':       'Associe chaque expression à sa valeur.',
                'hint_en':         'N² means N × N.',
                'hint_fr':         'N² signifie N × N.',
                'shape_data':      [],
                'pairs':           pairs,
                'correct_answers': [],
                'time_limit':      30,
                'points':          3,
                'explanation_en':  explanation_en,
                'explanation_fr':  explanation_fr,
            }

        # "Which of these is a perfect square?"
        sq          = random.choice(SQUARES[1:])           # skip 1 (too obvious)
        distractors = _near_non_squares(sq, 4)
        tagged_candidates = [
            (
                d,
                'not_square',
                "That number is not a perfect square — try multiplying a whole number by itself.",
                "Ce nombre n'est pas un carré parfait — essaie de multiplier un entier par lui-même.",
            )
            for d in distractors
        ]
        choices     = _tagged_shuffle_mc(str(sq), tagged_candidates)
        root        = int(sq ** 0.5)
        return {
            'q_type':          'multiple_choice',
            'prompt_en':       'Which of these is a perfect square?',
            'prompt_fr':       'Lequel de ces nombres est un carré parfait ?',
            'hint_en':         'A perfect square is the product of a whole number with itself.',
            'hint_fr':         'Un carré parfait est le produit d\'un entier par lui-même.',
            'shape_data':      [],
            'choices':         choices,
            'correct_answers': [str(sq)],
            'time_limit':      20,
            'points':          2,
            'explanation_en':  (f'Step 1: Look for a whole number that, multiplied by itself, gives {sq}.\n'
                                f'Step 2: Check: {root} × {root} = {sq}.\n'
                                f'Answer: {sq} = {root}²'),
            'explanation_fr':  (f'Étape 1 : Cherche un entier qui, multiplié par lui-même, donne {sq}.\n'
                                f'Étape 2 : Vérifie : {root} × {root} = {sq}.\n'
                                f'Réponse : {sq} = {root}²'),
        }

    else:  # hard — squares only (no square roots in primary school)
        # 25% chance: mix_match — match n² to its value
        if random.random() < 0.25:
            roots = random.sample(range(3, 13), 4)
            pairs = [{'left': f'{r}²', 'right': str(r * r)} for r in roots]
            return {
                'q_type':          'mix_match',
                'prompt_en':       'Match each square to its value.',
                'prompt_fr':       'Associe chaque carré à sa valeur.',
                'hint_en':         'n² means n × n.',
                'hint_fr':         'n² veut dire n × n.',
                'show_illustration': False,
                'shape_data':      [],
                'choices':         [],
                'pairs':           pairs,
                'correct_answers': [p['right'] for p in pairs],
                'time_limit':      35,
                'points':          3,
                'explanation_en':  '\n'.join(f'{r}² = {r} × {r} = {r * r}' for r in roots),
                'explanation_fr':  '\n'.join(f'{r}² = {r} × {r} = {r * r}' for r in roots),
            }

        if random.random() < 0.5:
            # "What is 13²?" — beyond the times tables, so there is a real product to work out;
            # the hint recalls the notation on ANOTHER number and suggests splitting.
            root = random.randint(11, 15)
            sq = root * root
            u = root - 10
            tagged_candidates = [
                (str(root * 2), 'doubled', f'{root}² means {root} × {root}, not {root} × 2.',
                 f'{root}² veut dire {root} × {root}, pas {root} × 2.'),
                (str(100 + u * u), 'split_square', f'{root} × {root} is not 10 × 10 + {u} × {u}: multiply ALL of {root} by 10 and by {u}.',
                 f'{root} × {root}, ce n’est pas 10 × 10 + {u} × {u} : multiplie TOUT {root} par 10 et par {u}.'),
                (str(root * 10 + u), 'partial_product', f'You forgot part of the product: {root} × {u} = {root * u}, not {u}.',
                 f'Tu as oublié une partie du produit : {root} × {u} = {root * u}, pas {u}.'),
                (str((root + 1) ** 2), 'off_by_one', f'That is {root + 1} × {root + 1}.', f'C’est {root + 1} × {root + 1}.'),
                (str((root - 1) ** 2), 'off_by_one', f'That is {root - 1} × {root - 1}.', f'C’est {root - 1} × {root - 1}.'),
            ]
            return {
                'q_type':          'multiple_choice',
                'prompt_en':       f'What is {root}²?',
                'prompt_fr':       f'Combien vaut {root}² ?',
                'hint_en':         f'What does the small 2 mean? (For example, 3² = 3 × 3 = 9.) To multiply, split {root} into 10 + {u}.',
                'hint_fr':         f'Que veut dire le petit 2 en haut ? (Par exemple, 3² = 3 × 3 = 9.) Pour multiplier, décompose {root} en 10 + {u}.',
                'show_illustration': False,
                'shape_data':      [],
                'choices':         _tagged_shuffle_mc(str(sq), tagged_candidates),
                'pairs':           [],
                'correct_answers': [str(sq)],
                'time_limit':      20,
                'points':          2,
                'explanation_en':  '\n'.join([f'{root}² means {root} × {root}.',
                                              f'{root} × 10 = {root * 10} and {root} × {u} = {root * u}.',
                                              f'{root * 10} + {root * u} = {sq}.',
                                              f'Answer: {root}² = {sq}']),
                'explanation_fr':  '\n'.join([f'{root}², c’est {root} × {root}.',
                                              f'{root} × 10 = {root * 10} et {root} × {u} = {root * u}.',
                                              f'{root * 10} + {root * u} = {sq}.',
                                              f'Réponse : {root}² = {sq}']),
            }

        # "Which number, multiplied by itself, gives N?" — within the times tables (≤ 10 × 10)
        root = random.randint(4, 10)
        sq = root * root
        a = 5 if root >= 7 else 9          # a starting guess that is not the answer
        return {
            'q_type':          'text_input',
            'answer_type':     'integer',
            'prompt_en':       f'Which number, multiplied by itself, gives {sq}?',
            'prompt_fr':       f'Quel nombre, multiplié par lui-même, donne {sq} ?',
            'hint_en':         f'Use your times tables: start with {a} × {a} = {a * a}, then try a bigger or smaller number.',
            'hint_fr':         f'Pense à tes tables : essaie {a} × {a} = {a * a}, puis un nombre plus grand ou plus petit.',
            'show_illustration': False,
            'shape_data':      [],
            'choices':         [],
            'pairs':           [],
            'correct_answers': [str(root)],
            'time_limit':      25,
            'points':          2,
            'explanation_en':  f'{root} × {root} = {sq}, so the number is {root}.',
            'explanation_fr':  f'{root} × {root} = {sq}, donc le nombre est {root}.',
        }


def primes_gen(level='medium'):
    if level == 'easy':
        # "Is N prime?"  Yes / No — small numbers
        pool_p = PRIMES[:12]            # 2 … 37
        pool_c = COMPOSITES[:12]        # 4, 6, 8, 9, 10 …
        n      = random.choice(pool_p + pool_c)
        is_p   = n in PRIMES_SET
        sf     = _smallest_factor(n) if not is_p else None
        return {
            'q_type':          'multiple_choice',
            'prompt_en':       f'Is {n} a prime number?',
            'prompt_fr':       f'{n} est-il un nombre premier ?',
            'hint_en':         'A prime has exactly two factors: 1 and itself.',
            'hint_fr':         'Un premier a exactement deux diviseurs : 1 et lui-même.',
            'shape_data':      [],
            'choices':         _yesno(
                is_p,
                wrong_error_type='missed_prime' if is_p else 'not_prime',
                wrong_fb_en=_prime_why(n)[1] if is_p else f'{n} = {sf} × {n // sf}: it is not prime.',
                wrong_fb_fr=_prime_why(n)[0] if is_p else f'{n} = {sf} × {n // sf} : il n’est pas premier.',
            ),
            'correct_answers': ['Yes' if is_p else 'No'],
            'time_limit':      15,
            'points':          1,
            'explanation_en':  (f'{_prime_why(n)[1]}\nYes, {n} is prime.'
                                if is_p else f'{n} = {sf} × {n // sf}: {n} can be divided by {sf}.\nNo, {n} is not prime.'),
            'explanation_fr':  (f'{_prime_why(n)[0]}\nOui, {n} est premier.'
                                if is_p else f'{n} = {sf} × {n // sf} : {n} se divise par {sf}.\nNon, {n} n\'est pas premier.'),
        }

    elif level == 'medium':
        # 25% chance: mix_match — match number → Prime or Composite
        if random.random() < 0.25:
            primes_pool     = [p for p in PRIMES if p < 100]
            composites_pool = [c for c in COMPOSITES if c < 100]
            chosen_primes   = random.sample(primes_pool, 2)
            chosen_comps    = random.sample(composites_pool, 2)
            pairs = (
                [{'left': str(p), 'right': 'Prime'} for p in chosen_primes] +
                [{'left': str(c), 'right': 'Composite'} for c in chosen_comps]
            )
            random.shuffle(pairs)
            explanation_en = 'Correct pairs:\n' + '\n'.join(
                f'{p["left"]} → {p["right"]}' for p in pairs
            )
            explanation_en = '\n'.join(_prime_or_composite_line(int(p['left']), 'en') for p in pairs)
            explanation_fr = '\n'.join(_prime_or_composite_line(int(p['left']), 'fr') for p in pairs)
            return {
                'q_type':          'mix_match',
                'prompt_en':       'Match each number to its type: Prime or Composite.',
                'prompt_fr':       'Associe chaque nombre à son type : Premier ou Composé.',
                'hint_en':         'A prime has exactly two factors: 1 and itself.',
                'hint_fr':         'Un nombre premier a exactement deux diviseurs : 1 et lui-même.',
                'shape_data':      [],
                'pairs':           pairs,
                'correct_answers': [],
                'time_limit':      30,
                'points':          3,
                'explanation_en':  explanation_en,
                'explanation_fr':  explanation_fr,
            }

        # "Which of these is prime?"  (numbers < 100)
        pool        = [p for p in PRIMES if p < 100]
        correct     = random.choice(pool)
        distractors = _near_composites(correct, 4)
        tagged_candidates = [_composite_choice(d) for d in distractors]
        choices     = _tagged_shuffle_mc(str(correct), tagged_candidates)
        shown = [c['label'] for c in choices if not c['correct']]
        return {
            'q_type':          'multiple_choice',
            'prompt_en':       'Which of these is a prime number?',
            'prompt_fr':       'Lequel de ces nombres est un nombre premier ?',
            'hint_en':         'Try dividing each number by 2, 3, 5, 7…',
            'hint_fr':         'Essaie de diviser chaque nombre par 2, 3, 5, 7…',
            'shape_data':      [],
            'choices':         choices,
            'correct_answers': [str(correct)],
            'time_limit':      25,
            'points':          2,
            'explanation_en':  '\n'.join(_composite_lines(shown) + [_prime_why(correct)[1], f'{correct} is prime.']),
            'explanation_fr':  '\n'.join(_composite_lines(shown) + [_prime_why(correct)[0], f'{correct} est premier.']),
        }

    else:  # hard
        # 25% chance: mix_match — match larger numbers → Prime or Composite
        if random.random() < 0.25:
            primes_pool     = [p for p in PRIMES if 50 <= p <= LIMIT]
            composites_pool = [c for c in COMPOSITES if 50 <= c <= LIMIT]
            chosen_primes   = random.sample(primes_pool, 2)
            chosen_comps    = random.sample(composites_pool, 2)
            pairs = (
                [{'left': str(p), 'right': 'Prime'} for p in chosen_primes] +
                [{'left': str(c), 'right': 'Composite'} for c in chosen_comps]
            )
            random.shuffle(pairs)
            explanation_en = 'Correct pairs:\n' + '\n'.join(
                f'{p["left"]} → {p["right"]}' for p in pairs
            )
            explanation_en = '\n'.join(_prime_or_composite_line(int(p['left']), 'en') for p in pairs)
            explanation_fr = '\n'.join(_prime_or_composite_line(int(p['left']), 'fr') for p in pairs)
            return {
                'q_type':          'mix_match',
                'prompt_en':       'Match each number to its type: Prime or Composite.',
                'prompt_fr':       'Associe chaque nombre à son type : Premier ou Composé.',
                'hint_en':         'Test divisibility by 2, 3, 5, 7, 11, 13.',
                'hint_fr':         'Teste la divisibilité par 2, 3, 5, 7, 11, 13.',
                'shape_data':      [],
                'pairs':           pairs,
                'correct_answers': [],
                'time_limit':      40,
                'points':          4,
                'explanation_en':  explanation_en,
                'explanation_fr':  explanation_fr,
            }

        if random.random() < 0.5:
            # "Which of these (100–200) is prime?"
            pool        = [p for p in PRIMES if 100 <= p <= LIMIT]
            correct     = random.choice(pool)
            distractors = _near_composites(correct, 4)
            tagged_candidates = [_composite_choice(d) for d in distractors]
            choices     = _tagged_shuffle_mc(str(correct), tagged_candidates)
            shown = [c['label'] for c in choices if not c['correct']]
            return {
                'q_type':          'multiple_choice',
                'prompt_en':       'Which of these numbers (100 – 200) is prime?',
                'prompt_fr':       'Lequel de ces nombres (100 – 200) est premier ?',
                'hint_en':         'Test divisibility by 2, 3, 5, 7, 11 and 13.',
                'hint_fr':         'Teste la divisibilité par 2, 3, 5, 7, 11 et 13.',
                'shape_data':      [],
                'choices':         choices,
                'correct_answers': [str(correct)],
                'time_limit':      35,
                'points':          3,
                'explanation_en':  '\n'.join(_composite_lines(shown) + [_prime_why(correct)[1], f'{correct} is prime.']),
                'explanation_fr':  '\n'.join(_composite_lines(shown) + [_prime_why(correct)[0], f'{correct} est premier.']),
            }
        else:
            # "Which of these is NOT prime?"  (4 primes + 1 composite)
            pool       = [p for p in PRIMES if p < 100]
            four_p     = random.sample(pool, 4)
            composite  = None
            for p in four_p:
                cands = [x for x in (p+1, p-1, p+2, p-2)
                         if x > 1 and x not in PRIMES_SET and x <= LIMIT]
                if cands:
                    composite = random.choice(cands)
                    break
            if not composite:
                composite = random.choice(COMPOSITES)
            sf       = _smallest_factor(composite)
            pos      = random.randint(0, 4)
            all_ch   = [
                {
                    'label': str(p),
                    'correct': False,
                    'error_type': 'is_prime',
                    'feedback_en': f'{_prime_why(p)[1]} So {p} is prime.',
                    'feedback_fr': f'{_prime_why(p)[0]} Donc {p} est premier.',
                }
                for p in four_p
            ]
            all_ch.insert(pos, {'label': str(composite), 'correct': True, 'error_type': '', 'feedback_en': '', 'feedback_fr': ''})
            return {
                'q_type':          'multiple_choice',
                'prompt_en':       'Which of these is NOT a prime number?',
                'prompt_fr':       'Lequel de ces nombres n\'est PAS un nombre premier ?',
                'hint_en':         'The composite number has more than two factors.',
                'hint_fr':         'Le nombre composé a plus de deux diviseurs.',
                'shape_data':      [],
                'choices':         all_ch[:5],
                'correct_answers': [str(composite)],
                'time_limit':      30,
                'points':          3,
                'explanation_en':  (f'The other numbers ({", ".join(map(str, four_p))}) are divisible only by 1 and themselves.\n'
                                    f'{composite} = {sf} × {composite // sf}: {composite} is not prime.'),
                'explanation_fr':  (f'Les autres nombres ({", ".join(map(str, four_p))}) ne se divisent que par 1 et par eux-mêmes.\n'
                                    f'{composite} = {sf} × {composite // sf} : {composite} n\'est pas premier.'),
            }


def _composite_choice(d):
    """A composite distractor with feedback that shows its factorisation."""
    n = int(d)
    sf = _smallest_factor(n)
    return (str(d), 'not_prime', f'{n} = {sf} × {n // sf}: it is not prime.', f'{n} = {sf} × {n // sf} : il n’est pas premier.')


def _prime_or_composite_line(n, lang):
    if n in PRIMES_SET:
        why = _prime_why(n)
        return f'{n} → Premier : {why[0]}' if lang == 'fr' else f'{n} → Prime: {why[1]}'
    sf = _smallest_factor(n)
    return f'{n} → Composé : {n} = {sf} × {n // sf}' if lang == 'fr' else f'{n} → Composite: {n} = {sf} × {n // sf}'


def _parity_line(n, lang):
    u = n % 10
    if lang == 'fr':
        return f'{n} → {"Pair" if n % 2 == 0 else "Impair"} : il finit par {u}.'
    return f'{n} → {"Even" if n % 2 == 0 else "Odd"}: it ends in {u}.'


# ── EVEN / ODD ─────────────────────────────────────────────────────────────────

def even_odd_gen(level='medium'):
    if level == 'easy':
        # "Is N even or odd?"
        n      = random.randint(1, 100)
        is_even = n % 2 == 0
        return {
            'q_type':          'multiple_choice',
            'prompt_en':       f'Is {n} even or odd?',
            'prompt_fr':       f'{n} est-il pair ou impair ?',
            'hint_en':         'Even numbers end in 0, 2, 4, 6 or 8.',
            'hint_fr':         'Les nombres pairs se terminent par 0, 2, 4, 6 ou 8.',
            'shape_data':      [],
            'choices':         (
                _binary_mc(
                    'Even', 'Odd',
                    wrong_error_type='parity_confusion',
                    wrong_fb_en="Check the last digit — even numbers end in 0,2,4,6,8.",
                    wrong_fb_fr="Vérifie le dernier chiffre — les nombres pairs se terminent par 0,2,4,6,8.",
                ) if is_even else
                _binary_mc(
                    'Odd', 'Even',
                    wrong_error_type='parity_confusion',
                    wrong_fb_en="Check the last digit — even numbers end in 0,2,4,6,8.",
                    wrong_fb_fr="Vérifie le dernier chiffre — les nombres pairs se terminent par 0,2,4,6,8.",
                )
            ),
            'correct_answers': ['Even' if is_even else 'Odd'],
            'time_limit':      10,
            'points':          1,
            'explanation_en':  (f'The last digit of {n} is {n % 10}, an {"even" if is_even else "odd"} digit.\n'
                                f'{n} is {"even" if is_even else "odd"}.'),
            'explanation_fr':  (f'Le dernier chiffre de {n} est {n % 10}, un chiffre {"pair" if is_even else "impair"}.\n'
                                f'{n} est {"pair" if is_even else "impair"}.'),
        }

    elif level == 'medium':
        # 25% chance: mix_match — match numbers → Even or Odd
        if random.random() < 0.25:
            chosen_evens = random.sample(EVENS[:50], 2)
            chosen_odds  = random.sample(ODDS[:50], 2)
            pairs = (
                [{'left': str(e), 'right': 'Even'} for e in chosen_evens] +
                [{'left': str(o), 'right': 'Odd'}  for o in chosen_odds]
            )
            random.shuffle(pairs)
            explanation_en = '\n'.join(_parity_line(int(p['left']), 'en') for p in pairs)
            explanation_fr = '\n'.join(_parity_line(int(p['left']), 'fr') for p in pairs)
            return {
                'q_type':          'mix_match',
                'prompt_en':       'Match each number to Even or Odd.',
                'prompt_fr':       'Associe chaque nombre à Pair ou Impair.',
                'hint_en':         'Even numbers end in 0, 2, 4, 6 or 8.',
                'hint_fr':         'Les nombres pairs se terminent par 0, 2, 4, 6 ou 8.',
                'shape_data':      [],
                'pairs':           pairs,
                'correct_answers': [],
                'time_limit':      20,
                'points':          2,
                'explanation_en':  explanation_en,
                'explanation_fr':  explanation_fr,
            }

        subtype = random.choice(['which_even', 'which_odd'])
        if subtype == 'which_even':
            correct     = random.choice(EVENS)
            distractors = _near_odds(correct, 4)
            tagged_candidates = [
                (d, 'parity_confusion', f'{d} ends in {int(d) % 10}: it is odd.', f'{d} finit par {int(d) % 10} : il est impair.')
                for d in distractors
            ]
            choices     = _tagged_shuffle_mc(str(correct), tagged_candidates)
            assert sum(int(c['label']) % 2 == 0 for c in choices) == 1, choices
            return {
                'q_type':          'multiple_choice',
                'prompt_en':       'Which of these is an even number?',
                'prompt_fr':       'Lequel de ces nombres est pair ?',
                'hint_en':         'Even numbers are exactly divisible by 2.',
                'hint_fr':         'Les nombres pairs sont divisibles par 2 sans reste.',
                'shape_data':      [],
                'choices':         choices,
                'correct_answers': [str(correct)],
                'time_limit':      15,
                'points':          1,
                'explanation_en':  (f'{correct} ends in {correct % 10}; the other numbers end in an odd digit.\n'
                                    f'{correct} is even ({correct} ÷ 2 = {correct // 2}).'),
                'explanation_fr':  (f'{correct} finit par {correct % 10} ; les autres nombres finissent par un chiffre impair.\n'
                                    f'{correct} est pair ({correct} ÷ 2 = {correct // 2}).'),
            }
        else:
            correct     = random.choice(ODDS)
            distractors = _near_evens(correct, 4)
            tagged_candidates = [
                (d, 'parity_confusion', f'{d} ends in {int(d) % 10}: it is even.', f'{d} finit par {int(d) % 10} : il est pair.')
                for d in distractors
            ]
            choices     = _tagged_shuffle_mc(str(correct), tagged_candidates)
            # exactly one odd number among the choices (no filler that is also odd)
            assert sum(int(c['label']) % 2 == 1 for c in choices) == 1, choices
            return {
                'q_type':          'multiple_choice',
                'prompt_en':       'Which of these is an odd number?',
                'prompt_fr':       'Lequel de ces nombres est impair ?',
                'hint_en':         'Odd numbers leave remainder 1 when divided by 2.',
                'hint_fr':         'Les nombres impairs donnent un reste de 1 quand divisés par 2.',
                'shape_data':      [],
                'choices':         choices,
                'correct_answers': [str(correct)],
                'time_limit':      15,
                'points':          1,
                'explanation_en':  (f'{correct} ends in {correct % 10}; the other numbers end in an even digit.\n'
                                    f'{correct} is odd ({correct} ÷ 2 = {correct // 2} remainder 1).'),
                'explanation_fr':  (f'{correct} finit par {correct % 10} ; les autres nombres finissent par un chiffre pair.\n'
                                    f'{correct} est impair ({correct} ÷ 2 = {correct // 2} reste 1).'),
            }

    else:  # hard — cross-property questions
        # 25% chance: mix_match — match numbers → Even or Odd (larger numbers)
        if random.random() < 0.25:
            chosen_evens = random.sample([e for e in EVENS if e > 100], 2)
            chosen_odds  = random.sample([o for o in ODDS  if o > 100], 2)
            pairs = (
                [{'left': str(e), 'right': 'Even'} for e in chosen_evens] +
                [{'left': str(o), 'right': 'Odd'}  for o in chosen_odds]
            )
            random.shuffle(pairs)
            explanation_en = '\n'.join(_parity_line(int(p['left']), 'en') for p in pairs)
            explanation_fr = '\n'.join(_parity_line(int(p['left']), 'fr') for p in pairs)
            return {
                'q_type':          'mix_match',
                'prompt_en':       'Match each number to Even or Odd.',
                'prompt_fr':       'Associe chaque nombre à Pair ou Impair.',
                'hint_en':         'Check the last digit to determine parity.',
                'hint_fr':         'Regarde le dernier chiffre pour déterminer la parité.',
                'shape_data':      [],
                'pairs':           pairs,
                'correct_answers': [],
                'time_limit':      25,
                'points':          3,
                'explanation_en':  explanation_en,
                'explanation_fr':  explanation_fr,
            }

        subtype = random.choice(['even_square', 'only_even_prime',
                                 'odd_and_prime', 'divisible_4'])

        if subtype == 'even_square':
            correct     = random.choice(EVEN_SQUARES)
            distractors = random.sample([str(n) for n in EVENS
                                         if n not in SQUARES_SET][:30], 4)
            tagged_candidates = [
                (
                    d,
                    'not_square',
                    "That number is not a perfect square: no whole number times itself gives it.",
                    "Ce nombre n'est pas un carré parfait : aucun entier multiplié par lui-même ne le donne.",
                )
                for d in distractors
            ]
            choices     = _tagged_shuffle_mc(str(correct), tagged_candidates)
            root        = int(correct ** 0.5)
            return {
                'q_type':          'multiple_choice',
                'prompt_en':       'Which of these is both EVEN and a perfect square?',
                'prompt_fr':       'Lequel est à la fois PAIR et un carré parfait ?',
                'hint_en':         'All the choices are even: look for the one that is a whole number multiplied by itself.',
                'hint_fr':         'Tous les choix sont pairs : cherche celui qui est un entier multiplié par lui-même.',
                'shape_data':      [],
                'choices':         choices,
                'correct_answers': [str(correct)],
                'time_limit':      25,
                'points':          3,
                'explanation_en':  f'{root} × {root} = {correct}, and {correct} ends in {correct % 10}: it is even.\n{correct} is even and a perfect square.',
                'explanation_fr':  f'{root} × {root} = {correct}, et {correct} finit par {correct % 10} : il est pair.\n{correct} est pair et c’est un carré parfait.',
            }

        elif subtype == 'only_even_prime':
            # 2 is the only even prime — a classic "gotcha"
            distractors = random.sample([str(n) for n in EVENS
                                         if n not in PRIMES_SET and n > 2][:20], 4)
            tagged_candidates = [_composite_choice(d) for d in distractors]
            choices     = _tagged_shuffle_mc('2', tagged_candidates)
            return {
                'q_type':          'multiple_choice',
                'prompt_en':       'Which of these is both EVEN and PRIME?',
                'prompt_fr':       'Lequel est à la fois PAIR et PREMIER ?',
                'hint_en':         'A prime number can only be divided by 1 and by itself. Test each choice.',
                'hint_fr':         'Un nombre premier ne se divise que par 1 et par lui-même. Teste chaque choix.',
                'shape_data':      [],
                'choices':         choices,
                'correct_answers': ['2'],
                'time_limit':      25,
                'points':          3,
                'explanation_en':  '2 is the only even prime — every other even number is divisible by 2, so composite.',
                'explanation_fr':  '2 est le seul premier pair — tout autre nombre pair est divisible par 2, donc composé.',
            }

        elif subtype == 'odd_and_prime':
            correct     = random.choice([p for p in ODD_PRIMES if p < 100])
            odd_compos  = [n for n in ODDS if n > 1 and n not in PRIMES_SET]
            distractors = random.sample([str(n) for n in odd_compos[:30]], 4)
            tagged_candidates = [_composite_choice(d) for d in distractors]
            choices     = _tagged_shuffle_mc(str(correct), tagged_candidates)
            return {
                'q_type':          'multiple_choice',
                'prompt_en':       'Which of these odd numbers is also PRIME?',
                'prompt_fr':       'Lequel de ces nombres impairs est aussi PREMIER ?',
                'hint_en':         'Not all odd numbers are prime (e.g. 9 = 3 × 3 is odd but composite).',
                'hint_fr':         'Tous les impairs ne sont pas premiers (par exemple, 9 = 3 × 3 est impair mais pas premier).',
                'shape_data':      [],
                'choices':         choices,
                'correct_answers': [str(correct)],
                'time_limit':      30,
                'points':          3,
                'explanation_en':  f'{_prime_why(correct)[1]}\n{correct} is an odd prime.',
                'explanation_fr':  f'{_prime_why(correct)[0]}\n{correct} est un nombre premier impair.',
            }

        else:  # divisible_4
            div4        = list(range(4, LIMIT + 1, 4))
            correct     = random.choice(div4)
            even_not4   = [n for n in EVENS if n % 4 != 0]
            distractors = random.sample([str(n) for n in even_not4[:30]], 4)
            tagged_candidates = [
                (d, 'even_not_4', f'{d} is even, but {d} ÷ 4 = {int(d) // 4} remainder 2.',
                 f'{d} est pair, mais {d} ÷ 4 = {int(d) // 4} reste 2.')
                for d in distractors
            ]
            choices     = _tagged_shuffle_mc(str(correct), tagged_candidates)
            return {
                'q_type':          'multiple_choice',
                'prompt_en':       'Which of these is divisible by 4?',
                'prompt_fr':       'Lequel de ces nombres est divisible par 4 ?',
                'hint_en':         'Check the last two digits — they must form a multiple of 4.',
                'hint_fr':         'Regarde les deux derniers chiffres — ils doivent former un multiple de 4.',
                'shape_data':      [],
                'choices':         choices,
                'correct_answers': [str(correct)],
                'time_limit':      20,
                'points':          2,
                'explanation_en':  f'{correct} ÷ 4 = {correct // 4} exactly.',
                'explanation_fr':  f'{correct} ÷ 4 = {correct // 4} exactement.',
            }
