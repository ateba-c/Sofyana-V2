"""
money.py — Grade-3 money generators.

Topics (content.md Thème 2, section 14):
  money_change_gen        QCM       – calculate change after a purchase
  money_composition_gen   mix_match – match amount to coin/bill combination

All amounts use at most 2 decimal places (cents).
Amounts stay ≤ 20 $ to remain grade-3 appropriate.

Difficulty:
  easy   → whole-dollar amounts, small prices
  medium → amounts with cents, moderate prices
  hard   → cent-heavy amounts, multiple steps
"""

import random
from .base import _tagged_shuffle_mc


def _fmt_money(amount_cents: int) -> str:
    """Return amount in '3,50 $' format (French convention)."""
    dollars = amount_cents // 100
    cents   = amount_cents % 100
    if cents:
        return f'{dollars},{cents:02d} $'
    return f'{dollars} $'


def _fmt_money_en(amount_cents: int) -> str:
    """Return amount in '$3.50' format."""
    dollars = amount_cents // 100
    cents   = amount_cents % 100
    if cents:
        return f'${dollars}.{cents:02d}'
    return f'${dollars}'


# ─── Coin/bill combinations ────────────────────────────────────────────────────

# Canadian coins and bills in circulation (no 1 ¢ coin since 2013), as a child
# would name them: « 2 pièces de 25 ¢ », « 1 billet de 5 $ ».
_NBSP = '\u00a0'
_CIRCULATING = [1000, 500, 200, 100, 25, 10, 5]      # ≤ 10 $: grade 3 amounts


def _denom_fr(denom: int) -> str:
    return f'{denom // 100}{_NBSP}$' if denom >= 100 else f'{denom}{_NBSP}¢'


def _denom_en(denom: int) -> str:
    return f'${denom // 100}' if denom >= 100 else f'{denom}¢'


def _greedy(amount_cents: int) -> list:
    """[(denomination, count)] using the fewest coins and bills."""
    parts, remaining = [], amount_cents
    for denom in _CIRCULATING:
        count, remaining = remaining // denom, remaining % denom
        if count:
            parts.append((denom, count))
    assert remaining == 0, amount_cents
    return parts


_NAMES_EN = {1000: ('ten-dollar bill', 'ten-dollar bills'), 500: ('five-dollar bill', 'five-dollar bills'),
             200: ('toonie', 'toonies'), 100: ('loonie', 'loonies'), 25: ('quarter', 'quarters'),
             10: ('dime', 'dimes'), 5: ('nickel', 'nickels')}


def _combo_label(amount_cents: int) -> tuple:
    """(« 1 billet de 5 $ + 2 pièces de 25 ¢ », '1 five-dollar bill ($5) + 2 quarters (25¢)')."""
    fr, en = [], []
    for denom, count in _greedy(amount_cents):
        word_fr = ('billet' if denom >= 500 else 'pièce') + ('s' if count > 1 else '')
        fr.append(f'{count} {word_fr} de {_denom_fr(denom)}')
        en.append(f'{count} {_NAMES_EN[denom][count > 1]} ({_denom_en(denom)})')
    return ' + '.join(fr), ' + '.join(en)


def _combo_work(amount_cents: int) -> tuple:
    """« 7,60 $ : 5 $ + 2 $ = 7 $ et 25 ¢ + 25 ¢ + 10 ¢ = 60 ¢ » — adds up the combination."""
    def part(values, total, fmt):
        terms = [fmt(v) for v in values]
        return terms[0] if len(terms) == 1 else f'{" + ".join(terms)} = {fmt(total)}'
    parts = _greedy(amount_cents)
    dollars = [d for d, n in parts if d >= 100 for _ in range(n)]
    cents = [d for d, n in parts if d < 100 for _ in range(n)]
    out = []
    for fmt, sep, left in ((_denom_fr, ' et ', _fmt_money(amount_cents)), (_denom_en, ' and ', _fmt_money_en(amount_cents))):
        bits = []
        if dollars:
            bits.append(part(dollars, sum(dollars), fmt))
        if cents:
            bits.append(part(cents, sum(cents), fmt))
        out.append(f'{left} : {sep.join(bits)}' if fmt is _denom_fr else f'{left}: {sep.join(bits)}')
    return out[0], out[1]


# ─── 1. money_change_gen ──────────────────────────────────────────────────────

def money_change_gen(level: str = 'medium') -> dict:
    """
    QCM — item costs {price}, student pays {paid}, what is the change?
    All amounts in cents internally.
    """
    if level == 'easy':
        # Whole dollars only
        price_cents = random.choice([100, 200, 300, 500]) * random.randint(1, 4)
        paid_cents  = random.choice([500, 1000, 2000])
        while paid_cents < price_cents:
            paid_cents = random.choice([500, 1000, 2000])
    elif level == 'medium':
        # Prices with 25¢ increments
        price_cents = random.randint(1, 19) * 100 + random.choice([0, 25, 50, 75])
        paid_cents  = random.choice([500, 1000, 2000])
        while paid_cents < price_cents:
            paid_cents = random.choice([1000, 2000])
    else:
        # Cents to count, but in multiples of 5 ¢: a cash price is rounded to
        # the nearest 0,05 $ in Canada (no 1 ¢ coin).
        price_cents = random.randint(10, 399) * 5
        while price_cents % 25 == 0:
            price_cents = random.randint(10, 399) * 5
        paid_cents  = random.choice([500, 1000, 2000])
        while paid_cents < price_cents:
            paid_cents = random.choice([1000, 2000])

    change_cents = paid_cents - price_cents
    price_str    = _fmt_money(price_cents)
    paid_str     = _fmt_money(paid_cents)
    change_str   = _fmt_money(change_cents)
    price_en     = _fmt_money_en(price_cents)
    paid_en      = _fmt_money_en(paid_cents)
    change_en    = _fmt_money_en(change_cents)

    def _m(cents):
        """A money label in both languages: ('7,25 $', '$7.25')."""
        return (_fmt_money(cents), _fmt_money_en(cents))

    off = 25 if change_cents + 25 <= paid_cents else -25
    dollar = 100 if change_cents + 100 < paid_cents else -100
    tagged = [
        (_m(paid_cents + price_cents),
         'wrong_operation',
         'To find change, subtract the price from what was paid.',
         'Pour la monnaie, soustrais le prix de la somme payée.'),
        (_m(change_cents + off),
         'off_by_cents',
         'Close! Check your cents carefully.',
         'Presque ! Vérifie bien les centimes.'),
        (_m(price_cents),
         'gave_back_price',
         'You gave the price, not the change.',
         'Tu as donné le prix, pas la monnaie.'),
        (_m(change_cents + dollar),
         'off_by_dollar',
         'Check the dollars: did you regroup correctly?',
         'Vérifie les dollars : as-tu bien fait l\'emprunt ?'),
        (_m(change_cents - off),
         'off_by_cents',
         'Close! Check your cents carefully.',
         'Presque ! Vérifie bien les centimes.'),
    ]
    if price_cents % 100:
        # 10 $ − 7,45 $ → 3,45 $: dollars subtracted, the price's cents copied (no exchange of 1 $)
        tagged.insert(1, (_m((paid_cents // 100 - price_cents // 100) * 100 + price_cents % 100),
                          'forgot_borrow',
                          'You copied the cents of the price: count up from the price to the next dollar instead.',
                          'Tu as recopié les cents du prix : compte plutôt à partir du prix jusqu’au dollar suivant.'))
    # Amounts are never zero or negative.
    tagged = [t for t in tagged if t[0][0] != '0 $' and not t[0][0].startswith('-')]
    # Worked solution: count up from the price to the amount paid (how a cashier gives change).
    stops, cur = [], price_cents
    big = 500 if paid_cents == 500 else 1000
    for unit in (10, 100, big):
        nxt = -(-cur // unit) * unit
        if cur < nxt < paid_cents:
            stops.append(nxt)
            cur = nxt
    stops.append(paid_cents)
    steps_fr = [f'Compte à partir du prix jusqu’à {paid_str} :']
    steps_en = [f'Count up from the price to {paid_en}:']
    jumps, cur = [], price_cents
    for nxt in stops:
        jumps.append(nxt - cur)
        steps_fr.append(f'{_fmt_money(cur)} → {_fmt_money(nxt)} : {_fmt_money(nxt - cur)}')
        steps_en.append(f'{_fmt_money_en(cur)} → {_fmt_money_en(nxt)}: {_fmt_money_en(nxt - cur)}')
        cur = nxt
    if len(jumps) > 1:
        steps_fr.append(f'Monnaie : {" + ".join(_fmt_money(j) for j in jumps)} = {change_str}')
        steps_en.append(f'Change: {" + ".join(_fmt_money_en(j) for j in jumps)} = {change_en}')
    steps_fr.append(f'Réponse : {paid_str} − {price_str} = {change_str}')
    steps_en.append(f'Answer: {paid_en} − {price_en} = {change_en}')
    choices = _tagged_shuffle_mc((change_str, change_en), tagged)

    return {
        'q_type': 'multiple_choice',
        'prompt_fr': (
            f'Un objet coûte **{price_str}**. '
            f'Tu paies avec **{paid_str}**. '
            f'Quelle monnaie reçois-tu ?'
        ),
        'prompt_en': (
            f'An item costs **{price_en}**. '
            f'You pay with **{paid_en}**. '
            f'What change do you receive?'
        ),
        'hint_fr': ('Monnaie = somme payée − prix. Tu peux compter à partir du prix : '
                    'jusqu’au dollar suivant, puis jusqu’à la somme payée.' if price_cents % 100 else
                    'Monnaie = somme payée − prix de l’objet.'),
        'hint_en': ('Change = amount paid − price. You can count up from the price: '
                    'to the next dollar, then to the amount paid.' if price_cents % 100 else
                    'Change = amount paid − item price.'),
        'shape_data': [],
        'choices': choices,
        'correct_answers': [change_str, change_en],
        'time_limit': 35,
        'points': 1,
        'explanation_fr': '\n'.join(steps_fr),
        'explanation_en': '\n'.join(steps_en),
    }


# ─── 2. money_composition_gen ─────────────────────────────────────────────────

def money_composition_gen(level: str = 'medium') -> dict:
    """
    Mix & match — match each amount to its coin/bill combination.
    3-4 pairs.
    """
    count = 3 if level == 'easy' else 4

    if level == 'easy':
        # Whole dollars, simple denominations
        pool_cents = [c * 100 for c in random.sample(range(1, 11), count)]
    elif level == 'medium':
        pool_cents = [random.randint(1, 10) * 100 + random.choice([0, 25, 50])
                      for _ in range(count + 5)]
        # Deduplicate
        seen = set()
        pool_cents = [x for x in pool_cents if x not in seen and not seen.add(x)][:count]
    else:
        # Multiples of 5 ¢ up to 10 $ (no 1 ¢ coin in Canada), with real cents to count
        # and at most 5 kinds of coins/bills so each label stays readable.
        pool_cents = []
        while len(pool_cents) < count:
            cents = random.randint(21, 200) * 5
            if cents % 25 and len(_greedy(cents)) <= 5 and cents not in pool_cents:
                pool_cents.append(cents)

    pairs = []
    for cents in pool_cents[:count]:
        right_fr, right_en = _combo_label(cents)
        pairs.append({'left': _fmt_money(cents), 'right': right_fr,
                      'left_en': _fmt_money_en(cents), 'right_en': right_en})
    work = [_combo_work(c) for c in pool_cents[:count]]

    return {
        'q_type': 'mix_match',
        'prompt_fr': 'Associe chaque montant à la bonne combinaison de pièces ou de billets.',
        'prompt_en': 'Match each amount to the correct coins and bills.',
        'hint_fr': 'Additionne d’abord les billets et les pièces en dollars, puis les pièces en cents.',
        'hint_en': 'Add the bills and dollar coins first, then the cent coins.',
        'shape_data': [],
        'choices': [],
        'pairs': pairs,
        'correct_answers': [p['right'] for p in pairs],
        'time_limit': 60 if level == 'hard' else 45,
        'points': count,
        'explanation_fr': '\n'.join(w[0] for w in work),
        'explanation_en': '\n'.join(w[1] for w in work),
    }
