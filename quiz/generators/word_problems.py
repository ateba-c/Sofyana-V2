"""
word_problems.py — Grade-3 contextual / operation-sense generators.

Topics:
  word_problem_gen          QCM    – a + b − c in monster/candy context (T1_S6)
  multiply_context_gen      QCM    – identify multiplication in grouping context (T2_S12)
  repeated_addition_gen     mix_match – repeated addition ↔ multiplication (T2_S12)
  division_sharing_gen      QCM    – equal-sharing division context (T2_S12)
  choose_operation_gen      QCM    – which operation to use first (JR)
  read_decimal_gen          typed  – write a decimal in digits from French words (T2_S14)

Difficulty for numeric exercises:
  easy   → small numbers, one-step
  medium → medium numbers, two-step
  hard   → larger numbers, multi-step
"""

import random
from .base import _tagged_shuffle_mc
from .numeration import _to_en

# ─── helper: decimal to French words ─────────────────────────────────────────

_INT_FR_ONES = [
    'zéro', 'un', 'deux', 'trois', 'quatre', 'cinq', 'six', 'sept',
    'huit', 'neuf', 'dix', 'onze', 'douze', 'treize', 'quatorze',
    'quinze', 'seize', 'dix-sept', 'dix-huit', 'dix-neuf',
]
_INT_FR_TENS = {2: 'vingt', 3: 'trente', 4: 'quarante',
                5: 'cinquante', 6: 'soixante'}


def _int_to_fr(n: int) -> str:
    if n < 20:
        return _INT_FR_ONES[n]
    if n < 70:
        t, u = divmod(n, 10)
        tw = _INT_FR_TENS[t]
        if u == 0:
            return tw
        if u == 1:
            return f'{tw} et un'
        return f'{tw}-{_INT_FR_ONES[u]}'
    if n < 80:
        rem = n - 60
        return 'soixante et onze' if rem == 11 else f'soixante-{_INT_FR_ONES[rem]}'
    if n < 100:
        rem = n - 80
        return 'quatre-vingts' if rem == 0 else f'quatre-vingt-{_INT_FR_ONES[rem]}'
    if n < 200:
        rest = n - 100
        return 'cent' if rest == 0 else f'cent {_int_to_fr(rest)}'
    if n < 1000:
        c, rest = divmod(n, 100)
        return f'{_INT_FR_ONES[c]} cent{"s" if rest == 0 else ""}{" " + _int_to_fr(rest) if rest else ""}'
    if n < 2000:
        rest = n - 1000
        return 'mille' if rest == 0 else f'mille {_int_to_fr(rest)}'
    m, rest = divmod(n, 1000)
    m_word = _INT_FR_ONES[m] if m < len(_INT_FR_ONES) else str(m)
    return f'{m_word} mille' if rest == 0 else f'{m_word} mille {_int_to_fr(rest)}'


_DEC_PLACE_NAMES_FR = {1: 'dixième', 2: 'centième', 3: 'millième', 4: 'dix-millième'}
_DEC_PLACE_NAMES_EN = {1: 'tenth', 2: 'hundredth', 3: 'thousandth', 4: 'ten-thousandth'}


def _decimal_to_words(integer_part: int, decimal_str: str, place_value_fr: bool = False):
    """Return (fr_words, en_words) for integer_part.decimal_str.

    French: « douze virgule zéro cinq » (every zero after the comma is read), or with
    ``place_value_fr`` the place-value reading « douze et cinq centièmes »."""
    places = len(decimal_str)
    dec_val = int(decimal_str)
    int_fr = _int_to_fr(integer_part)
    int_en = _to_en(integer_part) if integer_part else 'zero'
    dec_fr = _int_to_fr(dec_val)
    place_fr = _DEC_PLACE_NAMES_FR.get(places, f'{places} décimales')
    place_en = _DEC_PLACE_NAMES_EN.get(places, f'{places} decimal places')
    # Pluralise French place name
    if dec_val > 1:
        place_fr += 's'
        place_en += 's'
    zeros = len(decimal_str) - len(decimal_str.lstrip('0'))
    if not dec_val:
        words_fr = f'{int_fr}'
    elif place_value_fr:
        words_fr = f'{int_fr} et {dec_fr} {place_fr}' if integer_part else f'{dec_fr} {place_fr}'
    else:
        words_fr = f'{int_fr} virgule {"zéro " * zeros}{dec_fr}'
    # School reading: "twenty-five and eighty-four hundredths"
    if not dec_val:
        words_en = f'{int_en}'
    elif integer_part:
        words_en = f'{int_en} and {_to_en(dec_val)} {place_en}'
    else:
        words_en = f'{_to_en(dec_val)} {place_en}'
    return words_fr, words_en


# ─── 1. word_problem_gen ─────────────────────────────────────────────────────

def word_problem_gen(level: str = 'medium') -> dict:
    """
    QCM — monster / candy 2-3 step problem: a + b − c.
    Result must be non-negative.
    """
    if level == 'easy':
        a = random.randint(10, 50)
        b = random.randint(5, 30)
        c = random.randint(1, a + b)
    elif level == 'medium':
        a = random.randint(50, 300)
        b = random.randint(20, 200)
        c = random.randint(10, a + b)
    else:
        # Grade 3: every number, including the intermediate a + b, stays below 1000.
        a = random.randint(200, 600)
        b = random.randint(100, 999 - a)
        c = random.randint(50, a + b)

    result = a + b - c

    # Every distractor is a computed student error (no random filler).
    tagged = [
        (str(a + b),
         'forgot_subtraction',
         'You stopped after the first step: the last number must be subtracted.',
         'Tu t\'es arrêté après la première étape : il faut encore soustraire.'),
        (str(a + b + c),
         'wrong_operation',
         'You added all three — the last number should be subtracted.',
         'Tu as tout additionné — le dernier nombre doit être soustrait.'),
    ]
    if a >= c:
        tagged.append((str(a - c), 'ignored_b',
                       'Did you forget the amount gained in the middle step?',
                       'As-tu oublié la quantité gagnée au milieu ?'))
    if a >= b:
        tagged.append((str(a - b + c), 'swapped_operations',
                       'Re-read the problem: first add, then subtract.',
                       'Relis le problème : d\'abord additionne, puis soustrais.'))
    tagged += [
        (str(result + 10), 'calculation_error', 'Check your subtraction.', 'Vérifie ta soustraction.'),
        (str(result - 10), 'calculation_error', 'Check your subtraction.', 'Vérifie ta soustraction.'),
        (str(result + 1), 'calculation_error', 'Check your subtraction.', 'Vérifie ta soustraction.'),
        (str(result + 100), 'calculation_error', 'Check your subtraction.', 'Vérifie ta soustraction.'),
    ]
    tagged = [t for t in tagged if int(t[0]) < 1000]
    choices = _tagged_shuffle_mc(str(result), tagged)

    themes_fr = [
        (f'Un monstre a **{a}** bonbons. Il en gagne **{b}** puis en donne **{c}**. '
         f'Combien lui en reste-t-il ?'),
        (f'Une fée a **{a}** étoiles. Elle en trouve **{b}** de plus, puis en perd **{c}**. '
         f'Combien en a-t-elle maintenant ?'),
    ]
    themes_en = [
        (f'A monster has **{a}** candies. It wins **{b}** more, then gives away **{c}**. '
         f'How many does it have left?'),
        (f'A fairy has **{a}** stars. She finds **{b}** more, then loses **{c}**. '
         f'How many does she have now?'),
    ]
    idx = random.randint(0, len(themes_fr) - 1)

    return {
        'q_type': 'multiple_choice',
        'prompt_fr': themes_fr[idx],
        'prompt_en': themes_en[idx],
        'hint_fr': 'Lis chaque étape : d\'abord additionne, puis soustrais.',
        'hint_en': 'Read each step: first add, then subtract.',
        'shape_data': [],
        'choices': choices,
        'correct_answers': [str(result)],
        'time_limit': 40,
        'points': 2,
        'explanation_fr': f'Étape 1 : {a} + {b} = {a + b}\nÉtape 2 : {a + b} − {c} = **{result}**',
        'explanation_en': f'Step 1: {a} + {b} = {a + b}\nStep 2: {a + b} − {c} = **{result}**',
    }


# ─── 2. multiply_context_gen ──────────────────────────────────────────────────

def multiply_context_gen(level: str = 'medium') -> dict:
    """
    QCM — g equal groups of k items: which operation represents the situation?
    Students pick the multiplication expression.
    """
    if level == 'easy':
        g = random.randint(2, 5)
        k = random.randint(2, 6)
    elif level == 'medium':
        g = random.randint(3, 10)
        k = random.randint(3, 10)
    else:
        g = random.randint(6, 12)
        k = random.randint(6, 12)
    if g == k == 2:              # 2 + 2 = 2 × 2: the addition would be right too
        k = 3

    correct = f'{g} × {k}'
    total = g * k

    choices = _tagged_shuffle_mc(correct, [
        (f'{g} + {k}',
         'add_instead_of_multiply',
         'Equal groups call for multiplication, not addition.',
         'Des groupes égaux s\'expriment par une multiplication, pas une addition.'),
        (f'{total} ÷ {g}',
         'wrong_operation',
         'Division undoes multiplication — here you multiply to find the total.',
         'La division défait la multiplication — ici tu cherches le total.'),
        (f'{max(g, k)} − {min(g, k)}',               # never a negative result
         'wrong_operation',
         'There is no subtraction here: all groups are combined.',
         'Il n\'y a pas de soustraction : tous les groupes s\'accumulent.'),
        (f'{k} × {g + 1}',
         'off_by_one_group',
         'Count the number of groups again.',
         'Recompte le nombre de groupes.'),
    ])

    scenarios_fr = [
        f'Un pirate a **{g}** sacs. Chaque sac contient **{k}** pièces. '
        f'Quelle opération représente cette situation ?',
        f'Il y a **{g}** rangées de **{k}** coffres. '
        f'Quelle opération donne le nombre total de coffres ?',
    ]
    scenarios_en = [
        f'A pirate has **{g}** bags. Each bag contains **{k}** coins. '
        f'Which operation represents this situation?',
        f'There are **{g}** rows of **{k}** chests. '
        f'Which operation gives the total number of chests?',
    ]
    idx = random.randint(0, len(scenarios_fr) - 1)

    return {
        'q_type': 'multiple_choice',
        'prompt_fr': scenarios_fr[idx],
        'prompt_en': scenarios_en[idx],
        'hint_fr': 'Quand on a plusieurs groupes identiques, on multiplie.',
        'hint_en': 'When you have several equal groups, you multiply.',
        'shape_data': [],
        'choices': choices,
        'correct_answers': [correct] + ([f'{k} × {g}'] if g != k else []),   # commutative
        'time_limit': 30,
        'points': 1,
        'explanation_fr': (
            f'{g} groupes de {k} → {g} × {k} = {total}.\n'
            f'La multiplication représente des groupes égaux.'
        ),
        'explanation_en': (
            f'{g} groups of {k} → {g} × {k} = {total}.\n'
            f'Multiplication represents equal groups.'
        ),
    }


# ─── 3. repeated_addition_gen ─────────────────────────────────────────────────

def repeated_addition_gen(level: str = 'medium') -> dict:
    """
    Mix & match — match each repeated addition to its multiplication.
    3-4 pairs.
    """
    count = 3 if level == 'easy' else 4

    f_rng, r_rng = ((range(2, 7), range(2, 6)) if level == 'easy' else
                    (range(2, 10), range(2, 9)) if level == 'medium' else
                    (range(3, 12), range(3, 11)))
    # Every pair must have its own product: with 9+9+9+9+9 and 5+5+…+5 (9 times)
    # both equal to 45, "5 × 9" and "9 × 5" would each fit either addition.
    for _ in range(200):
        factors = random.sample(f_rng, count)
        repeats = random.sample(r_rng, count)
        if len({f * r for f, r in zip(factors, repeats)}) == count:
            break

    pairs = []
    seen = set()
    for i in range(count):
        f, r = factors[i], repeats[i]
        key = (f, r)
        if key in seen:
            continue
        seen.add(key)
        addition_str = ' + '.join([str(f)] * r)
        mult_str = f'{r} × {f}'
        pairs.append({'left': addition_str, 'right': mult_str})

    pairs = pairs[:count]

    return {
        'q_type': 'mix_match',
        'prompt_fr': 'Associe chaque addition répétée à la multiplication correspondante.',
        'prompt_en': 'Match each repeated addition to its multiplication.',
        'hint_fr': 'Compte combien de fois le même nombre se répète.',
        'hint_en': 'Count how many times the same number is repeated.',
        'shape_data': [],
        'choices': [],
        'pairs': pairs,
        'correct_answers': [p['right'] for p in pairs],
        'time_limit': 40,
        'points': len(pairs),
        'explanation_fr': '\n'.join(f'{p["left"]} = {p["right"]}' for p in pairs),
        'explanation_en': '\n'.join(f'{p["left"]} = {p["right"]}' for p in pairs),
    }


# ─── 4. division_sharing_gen ──────────────────────────────────────────────────

def division_sharing_gen(level: str = 'medium') -> dict:
    """
    QCM — total objects shared equally among groups: how many each?
    """
    if level == 'easy':
        groups  = random.randint(2, 5)
        per_grp = random.randint(2, 6)
    elif level == 'medium':
        groups  = random.randint(3, 8)
        per_grp = random.randint(2, 10)
    else:
        groups  = random.randint(5, 12)
        per_grp = random.randint(5, 12)

    total = groups * per_grp

    # Computed errors only (no random filler).
    choices = _tagged_shuffle_mc(str(per_grp), [
        (str(groups),
         'answer_confusion',
         'You gave the number of groups, not the share per group.',
         'Tu as donné le nombre de groupes, pas la part de chacun.'),
        (str(per_grp + 1),
         'off_by_one',
         'Close! Check your division: multiply back to verify.',
         'Presque ! Vérifie ta division en remultipliant.'),
        (str(per_grp - 1),
         'off_by_one',
         'Close! Check your division: multiply back to verify.',
         'Presque ! Vérifie ta division en remultipliant.'),
        (str(total - groups),
         'wrong_operation',
         'You subtracted instead of dividing — share equally!',
         'Tu as soustrait au lieu de partager — divise en parts égales !'),
        (str(total + groups),
         'wrong_operation',
         'You added instead of dividing.',
         'Tu as additionné au lieu de diviser.'),
        (str(total),
         'no_operation',
         'That is the whole amount, not one share.',
         'C\'est la quantité totale, pas la part de chacun.'),
        (str(per_grp + 2),
         'off_by_one',
         'Check your division: multiply back to verify.',
         'Vérifie ta division en remultipliant.'),
        (str(per_grp + 3),
         'off_by_one',
         'Check your division: multiply back to verify.',
         'Vérifie ta division en remultipliant.'),
    ])

    themes_fr = [
        f'**{total}** pièces sont partagées entre **{groups}** pirates. '
        f'Combien chaque pirate reçoit-il ?',
        f'**{total}** bonbons sont distribués équitablement dans **{groups}** sacs. '
        f'Combien y a-t-il de bonbons dans chaque sac ?',
    ]
    themes_en = [
        f'**{total}** coins are shared equally among **{groups}** pirates. '
        f'How many does each pirate receive?',
        f'**{total}** candies are placed equally into **{groups}** bags. '
        f'How many candies are in each bag?',
    ]
    idx = random.randint(0, len(themes_fr) - 1)

    return {
        'q_type': 'multiple_choice',
        'prompt_fr': themes_fr[idx],
        'prompt_en': themes_en[idx],
        'hint_fr': f'Divise {total} par {groups}.',
        'hint_en': f'Divide {total} by {groups}.',
        'shape_data': [],
        'choices': choices,
        'correct_answers': [str(per_grp)],
        'time_limit': 30,
        'points': 1,
        'explanation_fr': (
            f'Partager {total} en {groups} parts égales : '
            f'{total} ÷ {groups} = **{per_grp}**'
        ),
        'explanation_en': (
            f'Share {total} into {groups} equal parts: '
            f'{total} ÷ {groups} = **{per_grp}**'
        ),
    }


# ─── 5. choose_operation_gen ─────────────────────────────────────────────────

def choose_operation_gen(level: str = 'medium') -> dict:
    """
    QCM — read a one-step word problem and choose the operation that solves it.
    Scenarios cycle through all four operations; a division always shares exactly.
    """
    if level == 'easy':
        a, b = random.randint(5, 20), random.randint(2, 10)
        q = random.randint(2, 5)
    elif level == 'medium':
        a, b = random.randint(20, 100), random.randint(3, 15)
        q = random.randint(3, 9)
    else:
        a, b = random.randint(100, 500), random.randint(5, 20)
        q = random.randint(6, 25)

    kind = random.choice(['add', 'sub', 'mul', 'div'])
    rows = random.randint(2, 9 if level != 'hard' else 12)
    big, small = max(a, b + 1), b
    total = b * q                           # a division always shares exactly
    # Each scenario: (prompt_fr, prompt_en, meaning_fr, meaning_en, calc). The meaning
    # explains the situation AFTER the child answers (explanation, feedback); the hint
    # stays neutral, otherwise it would name the operation.
    # Easy/medium use the plain situations; hard adds the ones that need thinking
    # (start unknown, comparison, missing part, grouping).
    S = {
        'add': [
            (f'Léa a **{a}** billes. Elle en reçoit **{b}** de plus. Quelle opération permet de trouver combien de billes elle a maintenant ?',
             f'Léa has **{a}** marbles. She gets **{b}** more. Which operation finds how many marbles she has now?',
             'On réunit deux quantités : on cherche le total.', 'Two amounts are put together: we look for the total.',
             f'{a} + {b} = {a + b}', False),
            (f'La bibliothèque a **{a}** livres en français et **{b}** livres en anglais. Quelle opération permet de trouver combien de livres elle a en tout ?',
             f'The library has **{a}** books in French and **{b}** books in English. Which operation finds how many books it has in all?',
             'On réunit deux quantités : on cherche le total.', 'Two amounts are put together: we look for the total.',
             f'{a} + {b} = {a + b}', False),
            (f'Après avoir donné **{b}** autocollants, Zoé en a encore **{a}**. Quelle opération permet de trouver combien d’autocollants elle avait au début ?',
             f'After giving away **{b}** stickers, Zoé still has **{a}**. Which operation finds how many stickers she had at the start?',
             'On cherche la quantité du début : on remet ce qui a été donné.', 'We look for the starting amount: put back what was given away.',
             f'{a} + {b} = {a + b}', True),
        ],
        'sub': [
            (f'Il y a **{big}** élèves. **{small}** partent. Quelle opération permet de trouver combien il en reste ?',
             f'There are **{big}** students. **{small}** leave. Which operation finds how many remain?',
             'Une partie s’en va : on cherche ce qui reste.', 'Part of the amount goes away: we look for what is left.',
             f'{big} − {small} = {big - small}', False),
            (f'Un livre a **{big}** pages. Tom en a déjà lu **{small}**. Quelle opération permet de trouver combien de pages il lui reste à lire ?',
             f'A book has **{big}** pages. Tom has already read **{small}**. Which operation finds how many pages he still has to read?',
             'Une partie est déjà faite : on cherche ce qui reste.', 'Part is already done: we look for what is left.',
             f'{big} − {small} = {big - small}', False),
            (f'Mia a **{big}** points et Noah a **{small}** points. Quelle opération permet de trouver combien de points Mia a de plus que Noah ?',
             f'Mia has **{big}** points and Noah has **{small}** points. Which operation finds how many more points Mia has than Noah?',
             'On compare deux quantités : on cherche l’écart entre elles.', 'Two amounts are compared: we look for the difference.',
             f'{big} − {small} = {big - small}', True),
            (f'Un vélo coûte **{big}** $. Sam a déjà **{small}** $. Quelle opération permet de trouver combien d’argent il lui manque ?',
             f'A bike costs **${big}**. Sam already has **${small}**. Which operation finds how much money he is missing?',
             'On cherche ce qui manque pour aller de ce qu’on a jusqu’au total.', 'We look for what is missing to get from what we have to the total.',
             f'{big} − {small} = {big - small}', True),
        ],
        'mul': [
            (f'Il y a **{rows}** rangées de **{b}** arbres. Quelle opération donne le plus rapidement le nombre total d’arbres ?',
             f'There are **{rows}** rows of **{b}** trees. Which operation gives the total number of trees the fastest?',
             'Il y a plusieurs groupes égaux : on cherche combien en tout.', 'There are several equal groups: we look for how many in all.',
             f'{rows} × {b} = {rows * b}', False),
            (f'Il y a **{rows}** boîtes de **{b}** crayons chacune. Quelle opération donne le plus rapidement le nombre total de crayons ?',
             f'There are **{rows}** boxes with **{b}** pencils each. Which operation gives the total number of pencils the fastest?',
             'Il y a plusieurs groupes égaux : on cherche combien en tout.', 'There are several equal groups: we look for how many in all.',
             f'{rows} × {b} = {rows * b}', False),
            (f'Un billet de cinéma coûte **{b}** $. Quelle opération donne le plus rapidement le prix de **{rows}** billets ?',
             f'A movie ticket costs **${b}**. Which operation gives the price of **{rows}** tickets the fastest?',
             'Le même prix revient plusieurs fois : on cherche le total.', 'The same price comes up several times: we look for the total.',
             f'{rows} × {b} = {rows * b}', True),
        ],
        'div': [
            (f'**{total}** images sont réparties également dans **{b}** albums. Quelle opération permet de trouver le nombre d’images par album ?',
             f'**{total}** pictures are shared equally among **{b}** albums. Which operation finds how many pictures go in each album?',
             'On partage un tout en parts égales : on cherche la taille d’une part.', 'A whole is shared into equal parts: we look for the size of one part.',
             f'{total} ÷ {b} = {q}', False),
            (f'On range **{total}** œufs dans des boîtes de **{b}**. Quelle opération permet de trouver combien de boîtes on remplit ?',
             f'**{total}** eggs are packed in boxes of **{b}**. Which operation finds how many boxes are filled?',
             'On fait des groupes égaux : on cherche combien de groupes.', 'Equal groups are made: we look for how many groups.',
             f'{total} ÷ {b} = {q}', True),
            (f'**{total}** élèves forment des équipes de **{b}**. Quelle opération permet de trouver le nombre d’équipes ?',
             f'**{total}** students make teams of **{b}**. Which operation finds the number of teams?',
             'On fait des groupes égaux : on cherche combien de groupes.', 'Equal groups are made: we look for how many groups.',
             f'{total} ÷ {b} = {q}', True),
        ],
    }
    options = [s for s in S[kind] if not s[5]] if level != 'hard' else ([s for s in S[kind] if s[5]] or S[kind])
    prompt_fr, prompt_en, meaning_fr, meaning_en, calc, _ = random.choice(options)
    ans = {'add': ('addition', 'addition'), 'sub': ('soustraction', 'subtraction'),
           'mul': ('multiplication', 'multiplication'), 'div': ('division', 'division')}[kind]

    ops = [('addition', 'addition'), ('soustraction', 'subtraction'),
           ('multiplication', 'multiplication'), ('division', 'division')]
    wrong = [o for o in ops if o[0] != ans[0]]
    random.shuffle(wrong)
    pool = [{'label': fr, 'label_en': en, 'correct': False, 'error_type': 'wrong_operation',
             'feedback_en': f'Here: {meaning_en[0].lower()}{meaning_en[1:]}', 'feedback_fr': f'Ici : {meaning_fr[0].lower()}{meaning_fr[1:]}'}
            for fr, en in wrong]
    pool.insert(random.randint(0, len(pool)),
                {'label': ans[0], 'label_en': ans[1], 'correct': True,
                 'error_type': '', 'feedback_en': '', 'feedback_fr': ''})

    return {
        'q_type': 'multiple_choice',
        'prompt_fr': prompt_fr,
        'prompt_en': prompt_en,
        'hint_fr': 'Imagine la situation : la quantité augmente-t-elle ou diminue-t-elle ? Y a-t-il des groupes égaux ? Que cherche-t-on ?',
        'hint_en': 'Picture the situation: does the amount grow or shrink? Are there equal groups? What are we looking for?',
        'shape_data': [],
        'choices': pool,
        'correct_answers': [ans[0], ans[1]],
        'time_limit': 35,
        'points': 1,
        'explanation_fr': f'{meaning_fr}\n{calc}, donc une **{ans[0]}**.',
        'explanation_en': f'{meaning_en}\n{calc}, so the operation is **{ans[1]}**.',
    }


# ─── 6. read_decimal_gen ──────────────────────────────────────────────────────

def read_decimal_gen(level: str = 'medium') -> dict:
    """
    Typed — given French words for a decimal, write the digits.
    Max 2 decimal places (money-safe), 3 (thousandths) for hard level.
    """
    if level == 'easy':
        int_part  = random.randint(0, 9)
        dec_places = 1
        dec_digit  = random.randint(1, 9)
        dec_str    = str(dec_digit)
    elif level == 'medium':
        int_part  = random.randint(0, 99)
        dec_places = 2
        dec_digit  = random.randint(10, 99)
        dec_str    = str(dec_digit)
    else:
        # 2nd cycle stops at hundredths: the hard case is the zero in the tenths (12,05)
        int_part  = random.randint(1, 99)
        dec_places = 2
        dec_digit  = random.randint(1, 9)
        dec_str    = f'0{dec_digit}'

    # Two French readings: « douze virgule zéro cinq » and the place-value reading
    # « douze et cinq centièmes » (PFEQ).
    place_value_reading = random.random() < 0.5
    words_fr, words_en = _decimal_to_words(int_part, dec_str, place_value_fr=place_value_reading)
    correct_str = f'{int_part}.{dec_str}'
    # Accept both comma and dot notation
    correct_comma = f'{int_part},{dec_str}'
    place_fr = _DEC_PLACE_NAMES_FR[dec_places] + ('s' if dec_digit > 1 else '')
    place_en = _DEC_PLACE_NAMES_EN[dec_places] + ('s' if dec_digit > 1 else '')
    if place_value_reading:
        work_fr = (f'{int(dec_str)} {place_fr} = 0,{dec_str}, et {int_part} + 0,{dec_str} = {correct_comma}.' if int_part
                   else f'{int(dec_str)} {place_fr} = 0,{dec_str} : il n’y a pas d’unités.')
    else:
        work_fr = (f'Avant la virgule : {int_part} ; après la virgule : {dec_str} '
                   f'({dec_places} chiffre{"s" if dec_places > 1 else ""}, jusqu’aux {_DEC_PLACE_NAMES_FR[dec_places]}s).')
    work_en = (f'{int(dec_str)} {place_en} = 0.{dec_str}, and {int_part} + 0.{dec_str} = {correct_str}.' if int_part
               else f'{int(dec_str)} {place_en} = 0.{dec_str}: there are no ones.')

    return {
        'q_type': 'text_input',
        'prompt_fr': f'Écris en chiffres : **{words_fr}**',
        'prompt_en': f'Write in digits: **{words_en}**',
        'hint_fr': (f'La virgule sépare la partie entière de la partie décimale. '
                    f'Ici, il y a {dec_places} chiffre{"s" if dec_places > 1 else ""} après la virgule '
                    f'({_DEC_PLACE_NAMES_FR[dec_places]}s).'),
        'hint_en': (f'The decimal point separates the whole part from the decimal part. '
                    f'Here there {"are" if dec_places > 1 else "is"} {dec_places} digit{"s" if dec_places > 1 else ""} '
                    f'after the point ({_DEC_PLACE_NAMES_EN[dec_places]}s).'),
        'shape_data': [],
        'choices': [],
        'correct_answers': [correct_str, correct_comma],
        'time_limit': 30,
        'points': 1,
        'explanation_fr': (f'{work_fr}\n'
                           f'« {words_fr} » s\'écrit **{correct_comma}** en chiffres.'),
        'explanation_en': (f'{work_en}\n'
                           f'"{words_en}" is written **{correct_str}** in digits.'),
    }


# ─────────────────────────────────────────────────────────────────────────────
# fraction_to_decimal_gen  (content2.md Thème 4, section 21)
# ─────────────────────────────────────────────────────────────────────────────

def fraction_to_decimal_gen(level='easy'):
    """
    QCM — recognise that x/10 = 0,x  (dixièmes / tenths).
    easy   → 1/10 to 9/10
    medium → 1/10 to 9/10, some with leading zero context
    hard   → also includes x/100 = 0,0x and improper (12/10 = 1,2)
    """
    import random as _r
    from .base import _tagged_shuffle_mc as _mc

    if level in ('easy', 'medium'):
        numerator   = _r.randint(1, 9)
        denominator = 10
        correct     = f'0,{numerator}'
        tagged_candidates = [
            (f'{numerator},0',   'digit_swap',    "The numerator goes after the decimal comma.", "Le numérateur se place après la virgule décimale."),
            (f'0,0{numerator}',  'extra_zero',    "With tenths there is only one decimal place.", "Les dixièmes ont une seule décimale."),
            (str(numerator),      'missing_comma', "Don't forget the decimal comma.", "N'oublie pas la virgule décimale."),
            (f'10,{numerator}',  'reversed',      "The denominator tells you the place value, not the units digit.", "Le dénominateur indique la valeur de position."),
        ]
    else:
        # Hard: mix of /10 and /100, or improper tenths
        kind = _r.choice(['tenths', 'hundredths', 'improper'])
        if kind == 'tenths':
            numerator   = _r.randint(1, 9)
            denominator = 10
            correct     = f'0,{numerator}'
            tagged_candidates = [
                (f'{numerator},0',  'digit_swap', "Numerator goes after the decimal.", "Le numérateur se place après la virgule."),
                (f'0,0{numerator}', 'extra_zero', "Tenths have one decimal place.", "Les dixièmes ont une seule décimale."),
                (str(numerator),     'missing_comma', "Add the decimal comma.", "Ajoute la virgule."),
                (f'{numerator}/{denominator}', 'fraction_kept', "Write it as a decimal, not a fraction.", "Écris-le en décimal, pas en fraction."),
            ]
        elif kind == 'hundredths':
            numerator   = _r.randint(1, 9)
            denominator = 100
            correct     = f'0,0{numerator}'
            tagged_candidates = [
                (f'0,{numerator}',  'wrong_place', "Hundredths have TWO decimal places.", "Les centièmes ont DEUX décimales."),
                (f'{numerator},0',  'digit_swap',  "The numerator goes after the decimal.", "Le numérateur se place après la virgule."),
                (str(numerator),      'missing_comma', "Don't forget the decimal comma.", "N'oublie pas la virgule."),
                (f'100,{numerator}','reversed',    "The denominator gives the place value.", "Le dénominateur indique la valeur de position."),
            ]
        else:  # improper tenths: 12/10 = 1,2
            numerator   = _r.randint(11, 19)
            denominator = 10
            whole       = numerator // 10
            dec         = numerator % 10
            correct     = f'{whole},{dec}'
            tagged_candidates = [
                (f'0,{numerator}',  'too_small',  "The numerator is greater than 10 — the result is more than 1.", "Le numérateur dépasse 10 — le résultat est plus grand que 1."),
                (str(whole),         'missing_dec', "There is a remainder after dividing by 10.", "Il y a un reste après la division par 10."),
                (f'1,{numerator}',  'digit_swap',  "Only the remainder goes after the decimal comma.", "Seul le reste se place après la virgule."),
                (f'{numerator},0',  'reversed',   "Divide the numerator by the denominator.", "Divise le numérateur par le dénominateur."),
            ]

    return {
        'q_type':          'multiple_choice',
        'prompt_fr':       f'Le nombre {numerator}/{denominator} s\'écrit aussi :',
        'prompt_en':       f'The number {numerator}/{denominator} can also be written as:',
        'hint_fr':         'Les dixièmes correspondent à la première décimale (après la virgule).',
        'hint_en':         'Tenths are the first decimal place (after the decimal point).',
        'show_illustration': False,
        'shape_data':      [],
        'choices':         _mc(correct, tagged_candidates),
        'pairs':           [],
        'explanation_en': (
            f'Step 1: {numerator}/{denominator} means {numerator} part(s) out of {denominator}.\n'
            f'Step 2: Divide numerator by denominator: {numerator} ÷ {denominator} = {correct.replace(",", ".")}.\n'
            f'Answer: {numerator}/{denominator} = {correct}'
        ),
        'explanation_fr': (
            f'Étape 1 : {numerator}/{denominator} signifie {numerator} partie(s) sur {denominator}.\n'
            f'Étape 2 : Divise le numérateur par le dénominateur : {numerator} ÷ {denominator} = {correct}.\n'
            f'Réponse : {numerator}/{denominator} = {correct}'
        ),
        'correct_answers': [correct],
    }


# ─────────────────────────────────────────────────────────────────────────────
# number_classify_gen  (content2.md Thème 4, section 24)
# ─────────────────────────────────────────────────────────────────────────────

def _is_prime(n):
    if n < 2:
        return False
    for i in range(2, int(n**0.5) + 1):
        if n % i == 0:
            return False
    return True


def number_classify_gen(level='easy'):
    """
    QCM — classify a number as Pair / Impair / Pair et Premier / Impair et Premier.
    The five choices are always the same; only the correct answer changes.
    easy   → numbers 2-20
    medium → numbers 2-50
    hard   → numbers 2-100
    """
    import random as _r

    max_n = 20 if level == 'easy' else (50 if level == 'medium' else 100)
    n = _r.randint(2, max_n)

    even    = (n % 2 == 0)
    prime   = _is_prime(n)
    d = next(k for k in range(2, n + 1) if n % k == 0)        # smallest divisor > 1
    tried = [p for p in (2, 3, 5, 7) if p * p <= n]            # enough to show a number ≤ 100 is prime
    if prime and len(tried) == 1:
        why_fr = f'2 ne divise pas {n} sans reste. Ses seuls diviseurs sont 1 et {n}, donc il est premier.'
        why_en = f'2 does not divide {n} evenly. Its only factors are 1 and {n}, so it is prime.'
    elif prime and tried:
        why_fr = (f'On essaie {", ".join(map(str, tried))} : aucun ne divise {n} sans reste. '
                  f'Ses seuls diviseurs sont 1 et {n}, donc il est premier.')
        why_en = (f'Try {", ".join(map(str, tried))}: none divides {n} evenly. '
                  f'Its only factors are 1 and {n}, so it is prime.')
    elif prime:
        why_fr = f'{n} n’a que 2 diviseurs : 1 et {n}. Il est premier.'
        why_en = f'{n} has only 2 factors: 1 and {n}. It is prime.'
    else:
        why_fr = f'{n} = {d} × {n // d} : il a d’autres diviseurs que 1 et {n}, donc il n’est pas premier.'
        why_en = f'{n} = {d} × {n // d}: it has factors other than 1 and {n}, so it is not prime.'

    # The four classes are mutually exclusive: a plain "Impair" would also be true
    # for an odd prime, so the non-prime classes say "pas premier" explicitly.
    if even and prime:                # only n=2 in range
        ans_fr, ans_en = "Pair et premier",       "Even and prime"
    elif even:
        ans_fr, ans_en = "Pair, pas premier",     "Even, not prime"
    elif prime:
        ans_fr, ans_en = "Impair et premier",     "Odd and prime"
    else:
        ans_fr, ans_en = "Impair, pas premier",   "Odd, not prime"

    fixed_fr = ["Pair, pas premier", "Impair, pas premier", "Pair et premier", "Impair et premier", "Ni pair ni impair"]
    fixed_en = ["Even, not prime",   "Odd, not prime",      "Even and prime",  "Odd and prime",     "Neither even nor odd"]

    # Shuffle the choices
    idxs = list(range(len(fixed_fr)))
    _r.shuffle(idxs)

    choices = []
    for i in idxs:
        fr_label = fixed_fr[i]
        en_label = fixed_en[i]
        correct  = (fr_label == ans_fr)
        says_even = fr_label.startswith('Pair')
        says_odd = fr_label.startswith('Impair')
        says_prime = fr_label.endswith('et premier')
        err = 'wrong_classification'
        if correct:
            fb_fr, fb_en = '', ''
        elif not (says_even or says_odd):
            err = 'neither'
            fb_fr = 'Tout nombre entier est soit pair, soit impair.'
            fb_en = 'Every whole number is either even or odd.'
        elif says_even != even:
            err = 'parity'
            if even:
                fb_fr = f'{n} est pair — il se divise par 2 sans reste.'
                fb_en = f'{n} is even — it divides evenly by 2.'
            else:
                fb_fr = f'{n} est impair — il ne se divise pas par 2 sans reste.'
                fb_en = f'{n} is odd — it does not divide evenly by 2.'
        elif says_prime and not prime:
            err = 'not_prime'
            fb_fr = f'{n} n\'est pas un nombre premier : {n} = {d} × {n // d}.'
            fb_en = f'{n} is not a prime number: {n} = {d} × {n // d}.'
        elif not says_prime and prime:
            err = 'missed_prime'
            fb_fr = f'{n} est un nombre premier : ses seuls diviseurs sont 1 et {n}.'
            fb_en = f'{n} is a prime number: its only factors are 1 and {n}.'
        else:
            fb_fr = 'Relis les définitions de pair, impair et premier.'
            fb_en = 'Review the definitions of even, odd, and prime.'

        choices.append({
            'value':      fr_label,
            'label_fr':  fr_label,
            'label_en':  en_label,
            'correct':   correct,
            'error_type':  '' if correct else err,
            'feedback_fr': fb_fr,
            'feedback_en': fb_en,
        })

    return {
        'q_type':          'multiple_choice',
        'prompt_fr':       f'Le nombre {n} est :',
        'prompt_en':       f'The number {n} is:',
        'hint_fr':         'Pair = divisible par 2. Premier = exactement 2 diviseurs (1 et lui-même).',
        'hint_en':         'Even = divisible by 2. Prime = exactly 2 factors (1 and itself).',
        'show_illustration': False,
        'shape_data':      [],
        'choices':         choices,
        'pairs':           [],
        'explanation_en': (
            f'Step 1: Is {n} divisible by 2? {"Yes — it is even." if even else "No — it is odd."}\n'
            f'Step 2: Does {n} have exactly 2 factors (1 and itself)? {why_en}\n'
            f'Answer: {n} is {ans_en.lower()}'
        ),
        'explanation_fr': (
            f'Étape 1 : {n} est-il divisible par 2 ? {"Oui — il est pair." if even else "Non — il est impair."}\n'
            f'Étape 2 : {n} a-t-il exactement 2 diviseurs (1 et lui-même) ? '
            + why_fr
            + f'\nRéponse : {n} est {ans_fr.lower()}'
        ),
        'correct_answers': [ans_fr],
    }


# ─────────────────────────────────────────────────────────────────────────────
# fraction_collection_gen  (content3.md Bloc E, section E1)
# ─────────────────────────────────────────────────────────────────────────────

_COLLECTION_CONTEXTS = [
    # (category_fr, category_en, item_a_fr, item_b_fr, item_a_en, item_b_en)
    ("animaux", "animals", "chats", "oiseaux", "cats", "birds"),
    ("fruits",  "fruits",  "pommes", "oranges", "apples", "oranges"),
    ("jouets",  "toys",    "voitures", "balles", "cars",   "balls"),
    ("élèves",  "students","filles", "garçons", "girls",  "boys"),
    ("formes",  "shapes",  "carrés", "triangles", "squares", "triangles"),
    ("fleurs",  "flowers", "roses",  "tulipes",  "roses",  "tulips"),
]


def fraction_collection_gen(level='easy'):
    import random as _r
    from .base import _tagged_shuffle_mc as _mc

    if level == 'easy':
        total = _r.randint(3, 8)
    elif level == 'medium':
        total = _r.randint(6, 12)
    else:
        total = _r.randint(8, 20)

    # Pick a split: part_b is what the question asks about
    part_b = _r.randint(1, total - 1)
    part_a = total - part_b

    ctx = _r.choice(_COLLECTION_CONTEXTS)
    cat_fr, cat_en, item_a_fr, item_b_fr, item_a_en, item_b_en = ctx

    # Correct fraction: part_b / total
    from math import gcd as _gcd
    g = _gcd(part_b, total)
    num_r, den_r = part_b // g, total // g
    correct = f'{part_b}/{total}'
    correct_reduced = f'{num_r}/{den_r}'

    # Accept both forms
    correct_answers = [correct]
    if correct_reduced != correct:
        correct_answers.append(correct_reduced)

    # Distractors
    tagged_candidates = [
        (f'{part_a}/{total}', 'complement',
         f'That is the fraction of {item_a_en}, not {item_b_en}.',
         f"C'est la fraction des {item_a_fr}, pas des {item_b_fr}."),
        (f'{part_b}/{part_a}', 'ratio_not_fraction',
         'A fraction compares part to the TOTAL, not part to the other part.',
         'Une fraction compare la partie au TOTAL, pas aux autres éléments.'),
        (f'{total}/{part_b}', 'inverted',
         'The numerator is the part, the denominator is the total.',
         'Le numérateur est la partie, le dénominateur est le total.'),
        (f'{part_b + 1}/{total}', 'off_by_one',
         'Count carefully.',
         'Compte bien.'),
        # Back-ups for when the two parts are equal (7/14 apples = 7/14 oranges):
        # always a real fraction, never a padded whole number like "44".
        (f'{part_b - 1}/{total}', 'off_by_one',
         'Count carefully.',
         'Compte bien.'),
        (f'{part_b}/{total + 1}', 'total_miscount',
         f'Count the whole group again: there are {total} {cat_en}.',
         f'Recompte tout le groupe : il y a {total} {cat_fr}.'),
        (f'{part_b}/{total - 1}', 'total_miscount',
         f'Count the whole group again: there are {total} {cat_en}.',
         f'Recompte tout le groupe : il y a {total} {cat_fr}.'),
    ]
    # Drop distractors equal in value to the answer (the complement when both parts
    # are equal) and degenerate ones (0/n).
    from fractions import Fraction as _F
    _seen = {_F(part_b, total)}
    _kept = []
    for t in tagged_candidates:
        n_, d_ = map(int, t[0].split('/'))
        if n_ > 0 and _F(n_, d_) not in _seen:        # one value per choice (2/4 = 3/6)
            _seen.add(_F(n_, d_))
            _kept.append(t)
    tagged_candidates = _kept

    def _n(k, word):            # "1 tulip", "3 tulips" — every plural here ends in s / x
        return f'{k} {word[:-1]}' if k == 1 else f'{k} {word}'

    prompt_fr = (f"Dans un groupe de {total} {cat_fr}, il y a {_n(part_a, item_a_fr)} "
                 f"et {_n(part_b, item_b_fr)}. "
                 f"Quelle fraction des {cat_fr} sont des {item_b_fr} ?")
    prompt_en = (f"In a group of {total} {cat_en}, there {'is' if part_a == 1 else 'are'} {_n(part_a, item_a_en)} "
                 f"and {_n(part_b, item_b_en)}. "
                 f"What fraction of the {cat_en} are {item_b_en}?")

    return {
        'q_type':           'multiple_choice',
        'prompt_fr':        prompt_fr,
        'prompt_en':        prompt_en,
        'hint_fr':          'Fraction = (nombre de la partie visée) / (total du groupe)',
        'hint_en':          'Fraction = (count of the targeted part) / (total in the group)',
        'show_illustration': False,
        'shape_data':       [],
        'choices':          _mc(correct, tagged_candidates),
        'pairs':            [],
        'explanation_en': (
            f'Step 1: Count the {item_b_en}: {part_b} out of {total} total {cat_en}.\n'
            f'Step 2: Write as a fraction: {item_b_en} / total = {part_b}/{total}.\n'
            f'Answer: {correct}'
        ),
        'explanation_fr': (
            f'Étape 1 : Compte les {item_b_fr} : {part_b} sur {total} {cat_fr} au total.\n'
            f'Étape 2 : Écris en fraction : {item_b_fr} / total = {part_b}/{total}.\n'
            f'Réponse : {correct}'
        ),
        'correct_answers':  correct_answers,
    }
