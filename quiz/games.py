"""
games.py — questions for the arcade games (quiz/game_views.py).

The games reuse the fact-fluency generators (quiz/facts.py): one basic fact per question, three answers to pick
from. Wrong answers are the classic slips for that fact (a neighbouring table, ±1, adding instead of multiplying),
so a wrong pick still says something about the child, and every answer is recorded like a practice answer.
"""
import random
import re

from . import facts
from .generators import generator_for, GENERATORS

# Skills a game can be played on, in menu order: (slug, emoji, label_fr, label_en, grade)
#   facts  — one basic fact (quiz/facts.py tracks each one);  mental — multi-digit mental maths (MENTAL below)
GAME_SKILLS = [
    ('g1-add-facts',    '➕', 'Additions (faits)',        'Addition facts',        1),
    ('g1-sub-facts',    '➖', 'Soustractions (faits)',    'Subtraction facts',     1),
    ('add',             '🧠', 'Calcul mental : additions', 'Mental maths: addition', 2),
    ('subtract',        '🧠', 'Calcul mental : soustractions', 'Mental maths: subtraction', 2),
    ('g4-times-tables', '✖️', 'Tables de multiplication', 'Times tables',          3),
    ('multiply',        '🧠', 'Calcul mental : multiplications', 'Mental maths: multiplication', 4),
    ('decimal-add',     '🔟', 'Calcul mental : décimaux',  'Mental maths: decimals', 5),
]
GAME_SKILL_SLUGS = {s[0] for s in GAME_SKILLS}
GAME_SKILL_GRADE = {s[0]: s[4] for s in GAME_SKILLS}
LEVELS = ('easy', 'medium', 'hard')
BATCH = 8

# Seconds before the island sinks. Facts are recall (speed is the skill); mental maths needs time to compute.
SINK_SECONDS = {
    'facts':  {'easy': 12, 'medium': 9, 'hard': 7},
    'mental': {'easy': 15, 'medium': 20, 'hard': 25},
}
# Mastered the hardest level → what to play next
NEXT_SKILL = {'g1-add-facts': 'add', 'g1-sub-facts': 'subtract', 'g4-times-tables': 'multiply', 'add': 'decimal-add'}


def kind(topic):
    return 'mental' if topic in MENTAL else 'facts'


def sink_seconds(topic, level):
    return SINK_SECONDS[kind(topic)].get(level, 12)


def levels_for_grade(grade):
    """Game skills that fit a grade: its own and the ones below (a grade 6 child still gets everything)."""
    if not grade:
        return [s[0] for s in GAME_SKILLS]
    return [s[0] for s in GAME_SKILLS if s[4] <= grade]


_PROMPT_RE = re.compile(r'^\*\*\s*(\d+)\s*([×÷+−-])\s*(\d+)\s*=\s*\?\s*\*\*$')


def parse(prompt):
    """'**7 × 8 = ?**' → (7, '×', 8), or None."""
    m = _PROMPT_RE.match((prompt or '').strip())
    if not m:
        return None
    return int(m.group(1)), m.group(2).replace('-', '−'), int(m.group(3))


def distractors(a, op, b, answer):
    """Two plausible wrong answers, the likeliest slips first."""
    if op == '×':
        slips = [(a + 1) * b, (a - 1) * b, a * (b + 1), a * (b - 1), a + b, answer + 1, answer - 1, answer + 10]
    elif op == '÷':
        slips = [answer + 1, answer - 1, answer + 2, answer - 2, a - b]
    elif op == '+':
        slips = [answer + 1, answer - 1, answer + 10, answer - 10, answer + 2, answer - 2, abs(a - b)]
    else:                                                   # −
        slips = [answer + 1, answer - 1, a + b, answer + 2, answer - 2, answer + 10]
    seen, out = {answer}, []
    for s in slips:
        if s >= 0 and s not in seen:
            seen.add(s)
            out.append(s)
    picks = out[:4]
    random.shuffle(picks)                                   # two of the four likeliest slips
    picks = picks[:2]
    n = 1
    while len(picks) < 2:                                   # tiny facts (0 + 1) run out of slips
        if answer + n not in seen:
            picks.append(answer + n)
            seen.add(answer + n)
        n += 1
    return picks


def question(topic, level, weak=(), lang='fr'):
    """One game question: the practice problem (for recording) plus the text and three choices shown."""
    if topic in MENTAL:
        return mental_question(topic, level, lang)
    gen = generator_for(topic, level) or GENERATORS[topic]
    for _ in range(20):
        raw = facts.serve(gen, level, list(weak))
        parsed = parse(raw.get('prompt_fr'))
        if parsed and raw.get('correct_answers'):
            break
    else:
        raise ValueError(f'{topic} gave no fact question')
    a, op, b = parsed
    answer = int(raw['correct_answers'][0])
    choices = distractors(a, op, b, answer) + [answer]
    random.shuffle(choices)
    raw['fact'] = facts.fact_key(raw)
    raw['q_type'] = 'multiple_choice'                       # the day review shows the three answers offered
    raw['choices'] = [{'label': str(c), 'correct': c == answer} for c in choices]
    return raw, {'text': f'{a} {op} {b}', 'choices': choices, 'answer_text': f'{a} {op} {b} = {answer}'}


# ── Mental maths (multi-digit) ──────────────────────────────────────────────────────────────────────────────
# The practice generators go up to 4-digit column sums: too big to do in your head. These draw numbers sized for
# mental maths and offer the wrong answers a child really gets (forgot the carry, borrowed wrong, a group too
# many), mostly with the same last digit, so a wrong island cannot be ruled out by the units alone.
R = random.randint


def _carry(a, b):
    return (a % 10) + (b % 10) >= 10


def _no_carry_sum(a, b):
    """Column by column, without carrying: 47 + 38 → 75."""
    out, place = 0, 1
    while a or b:
        out += ((a % 10 + b % 10) % 10) * place
        a, b, place = a // 10, b // 10, place * 10
    return out


def _small_from_large(a, b):
    """Each column takes the smaller digit from the larger: 72 − 38 → 46."""
    out, place = 0, 1
    while a or b:
        out += abs(a % 10 - b % 10) * place
        a, b, place = a // 10, b // 10, place * 10
    return out


def _add(level):
    while True:
        if level == 'easy':
            a, b = R(21, 89), R(3, 9)
        elif level == 'medium':
            a, b = R(15, 89), R(12, 89)
        else:
            a, b = R(120, 899), R(45, 499)
        if _carry(a, b) and a + b < 1000:
            break
    ans = a + b
    slips = [(_no_carry_sum(a, b), 'forgot_carry'), (ans + 10, 'extra_carry'), (ans - 10, 'forgot_carry'),
             (ans + 100, 'place_value') if level == 'hard' else (ans + 20, 'extra_carry'), (ans - 1, 'off_by_one')]
    return a, '+', b, ans, slips


def _sub(level):
    while True:
        if level == 'easy':
            a, b = R(21, 99), R(3, 9)
        elif level == 'medium':
            a, b = R(31, 99), R(12, 79)
        else:
            a, b = R(301, 999), R(105, 699)
        if a % 10 < b % 10 and a - b >= 5:
            break
    ans = a - b
    slips = [(_small_from_large(a, b), 'smaller_from_larger'), (ans + 10, 'forgot_borrow'), (ans - 10, 'forgot_borrow'),
             (ans + 100, 'place_value') if level == 'hard' else (ans + 20, 'forgot_borrow'), (ans + 1, 'off_by_one')]
    return a, '−', b, ans, slips


def _mul(level):
    while True:
        if level == 'easy':
            a, b = R(12, 49), R(2, 9)
        elif level == 'medium':
            a, b = R(51, 99), R(3, 9)
        else:
            a, b = (R(11, 19), R(11, 19)) if random.random() < 0.5 else (R(120, 499), R(3, 9))
        if (a % 10) * (b % 10) >= 10 or b > 9:          # a carry: no 21 × 3
            break
    ans = a * b
    tens, units = (a // 10) * 10, a % 10
    slips = [(tens * b + units * b % 10, 'forgot_carry'), (ans + 10, 'calculation'), (ans - 10, 'calculation'),
             (ans + (a if b <= 9 else b), 'factor_error'), (ans - (a if b <= 9 else b), 'factor_error')]
    if b > 9:                                            # 14 × 15: only one partial product
        slips.insert(0, (a * (b // 10 * 10) + (b % 10) * (a % 10), 'calculation'))
    return a, '×', b, ans, slips


def _dec(level):
    """Decimals in hundredths (integers), so there is no float rounding."""
    while True:
        if level == 'easy':
            a, b = R(11, 99) * 10, R(11, 99) * 10          # 3,4 + 2,8
        elif level == 'medium':
            a, b = R(101, 999), R(11, 99) * 10             # 4,75 + 2,6
        else:
            a, b = R(501, 2499), R(101, 999)               # 12,35 + 8,78
        if (a // 10 % 10) + (b // 10 % 10) >= 10 and a % 100 and b % 100:
            break
    ans = a + b
    # 3,7 + 2,5 = 5,12 (the decimal parts added as whole numbers)
    whole = a // 100 + b // 100
    def part(x):
        return x % 100 // 10 if x % 10 == 0 else x % 100
    sep = whole * 100 + part(a) + part(b) if part(a) + part(b) < 100 else None
    slips = [(ans - 100, 'forgot_carry'), (ans + 100, 'extra_carry'), (ans - 10, 'forgot_carry'), (ans + 10, 'extra_carry')]
    if sep is not None and level != 'hard':
        slips.insert(0, (sep, 'decimal_part_separate'))
    if level == 'medium':                                  # 4,75 + 2,6 read as 4,75 + 0,26
        slips.insert(0, (a + b // 10, 'decimal_shift'))
    return a, '+', b, ans, slips


MENTAL = {'add': _add, 'subtract': _sub, 'multiply': _mul, 'decimal-add': _dec}


def _fmt(n, topic, lang):
    if topic != 'decimal-add':
        return str(n)
    sep = ',' if lang == 'fr' else '.'
    whole, cents = divmod(n, 100)
    if cents == 0:
        return str(whole)
    return f'{whole}{sep}{cents // 10}' if cents % 10 == 0 else f'{whole}{sep}{cents:02d}'


def mental_question(topic, level, lang='fr'):
    a, op, b, ans, slips = MENTAL[topic](level)
    wrong, seen = [], {ans}
    for v, err in slips:
        if v is not None and v > 0 and v not in seen:
            seen.add(v)
            wrong.append((v, err))
    random.shuffle(wrong)
    wrong.sort(key=lambda w: (w[0] % 10 != ans % 10))     # same last digit first: no ruling out by the units
    picks = wrong[:2]
    choices = [{'label': _fmt(v, topic, lang), 'correct': False, 'error_type': err} for v, err in picks]
    choices.append({'label': _fmt(ans, topic, lang), 'correct': True, 'error_type': ''})
    random.shuffle(choices)
    sa, sb, sans = _fmt(a, topic, lang), _fmt(b, topic, lang), _fmt(ans, topic, lang)
    raw = {
        'q_type': 'multiple_choice',
        'prompt_fr': f'**{sa} {op} {sb} = ?**', 'prompt_en': f'**{sa} {op} {sb} = ?**',
        'correct_answers': [sans], 'choices': choices, 'fact': '', 'mental': True,
    }
    return raw, {'text': f'{sa} {op} {sb}', 'choices': [c['label'] for c in choices],
                 'answer_text': f'{sa} {op} {sb} = {sans}'}
