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
GAME_SKILLS = [
    ('g1-add-facts',    '➕', 'Additions',        'Additions',        1),
    ('g1-sub-facts',    '➖', 'Soustractions',    'Subtractions',     1),
    ('g4-times-tables', '✖️', 'Tables de multiplication', 'Times tables', 4),
]
GAME_SKILL_SLUGS = {s[0] for s in GAME_SKILLS}
LEVELS = ('easy', 'medium', 'hard')
BATCH = 8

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


def question(topic, level, weak=()):
    """One game question: the practice problem (for recording) plus the text and three choices shown."""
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
