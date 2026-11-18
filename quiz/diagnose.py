"""
Diagnose a wrong numeric answer: tell the child WHICH mistake they most likely made.

Used for typed answers (which have no tagged distractors) and for multiple-choice
distractors that a generator left without feedback.  Each rule fires only on an
exact match, so we never pretend to know a mistake we cannot see; when nothing
matches, ``diagnose`` returns None and the page falls back to the worked solution.

Nothing here is stored except the short ``error_type`` code, which already exists
on ProblemInteraction.  The typed answer itself is not kept.
"""
import re
from fractions import Fraction

from .answers import parse_number

_NUM_RE = re.compile(r'(?<![\w/])-?\d+(?:[.,]\d+)?(?:/\d+)?(?![\w/])')


def _fmt(x):
    """Fraction → short French/English-neutral string (3, 2.5, 3/4)."""
    if x.denominator == 1:
        return str(x.numerator)
    as_float = x.numerator / x.denominator
    if Fraction(as_float).limit_denominator(1000) == x and len(f'{as_float:.6g}') <= 8:
        return f'{as_float:.6g}'
    return f'{x.numerator}/{x.denominator}'


def prompt_numbers(text, limit=6):
    """Distinct numbers written in a prompt, in order (markdown ignored)."""
    out = []
    for tok in _NUM_RE.findall((text or '').replace('**', '')):
        v = parse_number(tok)
        if v is not None and v not in out:
            out.append(v)
        if len(out) == limit:
            break
    return out


def _msg(code, en, fr):
    return {'error_type': code, 'feedback_en': en, 'feedback_fr': fr}


def diagnose(student, correct, given=()):
    """
    student, correct: strings as typed / as stored.  given: numbers from the prompt.
    Returns {'error_type', 'feedback_en', 'feedback_fr'} or None.
    """
    s, c = parse_number(student or ''), parse_number(correct or '')
    if s is None or c is None or s == c:
        return None

    if c != 0 and s == -c:
        return _msg('sign_error',
                    'You have the right size but the wrong sign. Check whether the result is above or below zero.',
                    'Tu as la bonne grandeur mais pas le bon signe. Vérifie si le résultat est au-dessus ou au-dessous de zéro.')

    if c != 0:
        for k, word_en, word_fr in ((10, '10', '10'), (100, '100', '100'), (1000, '1000', '1000')):
            if s == c * k or s == c / k:
                big = s == c * k
                return _msg('place_value_shift',
                            f'Your answer is {word_en} times too {"big" if big else "small"}. '
                            'Check the place value of each digit (or the unit conversion).',
                            f'Ta réponse est {word_fr} fois trop {"grande" if big else "petite"}. '
                            'Vérifie la valeur de position de chaque chiffre (ou la conversion d’unités).')

    if s.denominator == c.denominator == 1 and s > 0 and c > 0:
        ss, cs = str(s.numerator), str(c.numerator)
        if len(cs) >= 2 and ss == cs[::-1]:
            return _msg('digits_swapped',
                        f'You have the right digits in the wrong order: {ss} instead of {cs}. Check each digit’s place.',
                        f'Tu as les bons chiffres dans le mauvais ordre : {ss} au lieu de {cs}. Vérifie la place de chaque chiffre.')

    # Operation confusion: the answer is a different operation on two given numbers.
    nums = [g for g in given if g not in (s,)][:4] if given else []
    pairs = [(a, b) for i, a in enumerate(nums) for b in nums[i + 1:]]
    for a, b in pairs:
        ops = [
            (a + b, 'used_addition', 'an addition', 'une addition', f'{_fmt(a)} + {_fmt(b)}'),
            (abs(a - b), 'used_subtraction', 'a subtraction', 'une soustraction',
             f'{_fmt(max(a, b))} − {_fmt(min(a, b))}'),
            (a * b, 'used_multiplication', 'a multiplication', 'une multiplication', f'{_fmt(a)} × {_fmt(b)}'),
        ]
        for value, code, en, fr, expr in ops:
            if s == value and c != value:
                return _msg(code,
                            f'You calculated {expr} = {_fmt(s)}. Read the question again: is {en} what it asks for?',
                            f'Tu as calculé {expr} = {_fmt(s)}. Relis la question : est-ce bien {fr} qu’elle demande ?')

    if given and s in given and c not in given:
        return _msg('copied_given',
                    f'{_fmt(s)} is a number from the question, not the result. What must you do with it?',
                    f'{_fmt(s)} est un nombre de l’énoncé, pas le résultat. Que dois-tu faire avec ce nombre ?')

    diff = abs(s - c)
    if diff == 1 and c.denominator == 1:
        return _msg('off_by_one',
                    'So close — you are off by exactly 1. Count again carefully, especially the first and last step.',
                    'Presque ! Tu es à 1 de la bonne réponse. Recompte avec soin, surtout au début et à la fin.')
    if diff in (10, 100) and c.denominator == 1 and abs(c) >= 10:
        return _msg('regrouping',
                    f'You are off by exactly {diff}. Check your carrying or borrowing in that column.',
                    f'Tu es décalé(e) d’exactement {diff}. Vérifie les retenues ou les emprunts dans cette colonne.')
    return None
