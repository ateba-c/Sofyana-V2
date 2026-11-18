"""
Automatic consistency checks run on every sample before any reviewer (human or AI)
looks at it.  They complement lint.py (wording, typography, primary-school rules)
with checks on the answer key itself.

Each check returns findings shaped like lint findings:
    {'rule': 'AUTO-xx', 'criterion': ..., 'severity': 'error'|'warn', 'lang': '', 'message': ...}
"""
import copy
import re
from fractions import Fraction

from quiz.answers import check_answer, parse_number as _parse
from quiz.labels import localize_problem


def parse_number(s):
    return _parse(str(s).replace('−', '-'))

_NUM = re.compile(r'(?<![\w/])-?\d+(?:[.,]\d+)?(?:/\d+)?(?![\w/])')


def _f(rule, criterion, severity, message, lang=''):
    return {'rule': rule, 'criterion': criterion, 'severity': severity, 'lang': lang, 'message': message}


def _numbers(text):
    out = []
    text = (text or '').replace('**', '').replace('−', '-')
    text = re.sub(r'(?<=\d),(?=\d{3}(?!\d))', '', text) if re.search(r'\d,\d{3}(?!\d)', text) and lang_en(text) else text
    text = re.sub(r'(?<=\d)[   ](?=\d{3}(?!\d))', '', text)   # 94 766 -> 94766
    for tok in _NUM.findall(text):
        v = parse_number(tok)
        if v is not None:
            out.append(v)
    return out


def lang_en(text):
    return bool(re.search(r'(Answer|Step|the|is)', text))


def _last_line(text):
    lines = [l for l in (text or '').strip().splitlines() if l.strip()]
    return lines[-1] if lines else ''


def check_payload(raw):
    findings = []
    q = localize_problem(copy.deepcopy(raw), 'fr')   # labels exactly as a French-speaking child sees them
    qt = q.get('q_type')
    keys = [k for k in (q.get('correct_answers') or []) if str(k).strip()]

    if qt == 'multiple_choice':
        choices = q.get('choices') or []
        right = [c for c in choices if c.get('correct')]
        if len(right) != 1:
            findings.append(_f('AUTO-01', 'accuracy', 'error', f'{len(right)} choices marked correct (expected 1)'))
        labels = [str(c.get('label', '')).strip() for c in choices]
        if len(set(labels)) != len(labels):
            findings.append(_f('AUTO-02', 'accuracy', 'error', f'duplicate choice labels: {labels}'))
        nums = [parse_number(l) for l in labels]
        unitless = all(not re.search(r'[A-Za-zµ°%]', l) for l in labels)
        if unitless and all(n is not None for n in nums) and len(set(nums)) != len(nums):
            findings.append(_f('AUTO-02', 'accuracy', 'error', f'choices with equal values: {labels}'))
        raw_right = [c for c in raw.get('choices') or [] if c.get('correct')]
        forms = [str(x).replace('−', '-') for c in raw_right[:1] for x in (c.get('label'), c.get('label_fr'), c.get('label_en')) if x]
        if right and keys and not any(check_answer(f, [k.replace('−', '-') for k in keys]) for f in forms):
            findings.append(_f('AUTO-03', 'accuracy', 'error',
                               f'correct choice "{right[0].get("label")}" does not match the key {keys}'))
        wrong = [c for c in choices if not c.get('correct')]
        if wrong and not any((c.get('feedback_fr') or c.get('feedback_en')) for c in wrong):
            findings.append(_f('AUTO-06', 'hint_quality', 'warn', 'no wrong choice explains the mistake (no feedback)'))

    # The worked solution must end on the keyed answer (same value), in both languages.
    for lang in ('fr', 'en'):
        last = _last_line(q.get(f'explanation_{lang}'))
        if not last:
            findings.append(_f('AUTO-04', 'clarity', 'error', 'no explanation', lang))
            continue
        if keys and qt in ('multiple_choice', 'text_input'):
            kv = parse_number(keys[0])
            if kv is not None and _numbers(last) and kv not in _numbers(last):
                findings.append(_f('AUTO-04', 'accuracy', 'warn',
                                   f'explanation ends on {_last_line(q.get(f"explanation_{lang}"))[:80]!r}, key is {keys[0]}', lang))

    # French and English must state the same numbers.
    fr, en = sorted(_numbers(q.get('prompt_fr'))), sorted(_numbers(q.get('prompt_en')))
    if fr and en and fr != en:
        findings.append(_f('AUTO-05', 'accuracy', 'warn',
                           f'numbers differ between FR {[str(x) for x in fr][:8]} and EN {[str(x) for x in en][:8]}'))
    return findings
