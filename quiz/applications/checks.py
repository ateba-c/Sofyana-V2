"""
checks.py — automatic vetting of application templates (before any human sees them).

Two layers:

static_check(t)      reads the template itself:
    • every expression parses and only uses quantities defined before it
    • every number the story shows is used by the answer (unless declared ``unused``,
      i.e. extra information on purpose) and every number the answer needs is shown
    • French and English show the same numbers, people and words
    • the question asks exactly one thing (one « ? », at the end) and states its unit
    • hints are questions (house style) and the last worked step reaches the answer
    • known mistakes exist, so a wrong typed answer gets real feedback

sample_check(t, n)   draws ``n`` problems across the parameter ranges:
    • the answer has the declared type (whole number when counting, 2 decimals for money…)
    • no negative answer or intermediate result (primary rule) unless ``signed``
    • the generator does not collapse to a handful of problems
    • known mistakes rarely coincide with the right answer
    • the existing QA linter finds no error in either language

Both return a list of findings ``{level: error|warn, rule, message}``. A template
with any error is never served (see ``registry.servable``).
"""
import random
import re
from collections import Counter
from fractions import Fraction

from . import engine, expr

ID_RE = re.compile(r'^[a-z0-9][a-z0-9-]{2,19}$')         # fits ProblemInteraction.item (20)
PERSON_FORMS = set(engine._PERSON_FR) | set(engine._PERSON_EN)


def _f(level, rule, message):
    return {'level': level, 'rule': rule, 'message': message}


def _slot_heads(text):
    """Quantity / person / word-set names a text refers to, e.g. {a#item} → {a, item}."""
    out = []
    for body in engine._SLOT.findall(text or ''):
        if '#' in body:
            name, noun = body.split('#', 1)
            out += [name.partition(':')[0], noun]
        elif '|' in body:
            out.append(body.split('|', 1)[0])
        elif '.' in body:
            out.append(body.split('.', 1)[0])
        else:
            out.append(body.partition(':')[0])
    return out


def _numeric_slots(t, text):
    """Numbers shown in a text (quantities, not people / words / agreement-only slots)."""
    known = set(t.params) | set(t.let) | {'answer'} | {f'{k}_{f}' for k, v in t.pick.items()
                                                      for opt in v for f in (opt.get('values') or {})}
    shown = []
    for body in engine._SLOT.findall(text or ''):
        if '|' in body or ('.' in body and '#' not in body):
            continue
        name = body.split('#', 1)[0].partition(':')[0]
        if name in known:
            shown.append(name)
    return shown


def closure(t, names):
    """Every quantity a set of names depends on, through ``let``."""
    seen, todo = set(), list(names)
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        if n in t.let:
            todo.extend(expr.names(t.let[n]))
    return seen


def solution_leaves(t, shown):
    """Walk the answer's expression: a shown quantity is a leaf the student reads; a hidden
    intermediate is expanded; a hidden drawn number is data the student cannot know.
    Returns (shown quantities the answer uses, hidden numbers it needs)."""
    used, hidden, seen = set(), set(), set()
    todo = list(expr.names(t.answer.get('value', '')))
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        if n in shown:
            used.add(n)
        elif n in t.let:
            todo.extend(expr.names(t.let[n]))
        else:
            hidden.add(n)
    return used, hidden


def static_check(t):
    found = []
    d = t.data
    if not ID_RE.match(t.id or ''):
        found.append(_f('error', 'id', f'id « {t.id} »: 3–20 chars, a-z 0-9 -'))
    if t.schema not in engine.SCHEMAS:
        found.append(_f('error', 'schema', f'unknown schema « {t.schema} »'))
    if t.level not in engine.LEVELS:
        found.append(_f('error', 'level', f'level must be one of {engine.LEVELS}'))
    if not t.grades or any(g not in range(1, 7) for g in t.grades):
        found.append(_f('error', 'grades', 'grades must be a non-empty list within 1–6'))
    if not t.skills:
        found.append(_f('error', 'skills', 'list the skills this story applies'))
    if t.answer.get('type', 'integer') not in engine.ANSWER_TYPES:
        found.append(_f('error', 'answer', f"answer type must be one of {engine.ANSWER_TYPES}"))

    # quantities defined before use
    defined = set(t.params) | {f'{k}_{f}' for k, v in t.pick.items() for opt in v for f in (opt.get('values') or {})}
    for name, src in t.let.items():
        missing = expr.names(src) - defined
        if missing:
            found.append(_f('error', 'let', f'{name} = {src}: uses {sorted(missing)} before they exist'))
        defined.add(name)
    for src in t.require + [t.answer.get('value', '')] + [m.get('value', '') for m in d.get('mistakes') or []]:
        missing = expr.names(src) - defined
        if missing:
            found.append(_f('error', 'expr', f'« {src} » uses unknown {sorted(missing)}'))

    # both languages present, same numbers and people
    for key in ('story', 'question'):
        block = t.text(key)
        if not block.get('fr') or not block.get('en'):
            found.append(_f('error', 'language', f'{key}: needs both fr and en'))
    for key in ('hints', 'steps', 'mistakes'):
        for i, item in enumerate(t.text_list(key)):
            if not item.get('fr') or not item.get('en'):
                found.append(_f('error', 'language', f'{key}[{i}]: needs both fr and en'))
    for key in ['story', 'question']:
        fr, en = set(_slot_heads(t.text(key).get('fr'))), set(_slot_heads(t.text(key).get('en')))
        people = set(t.people)
        if fr - people != en - people:            # numbers and word sets must match exactly
            found.append(_f('error', 'parity', f'{key}: fr shows {sorted(fr - people)}, en shows {sorted(en - people)}'))
        elif fr != en and key == 'story':         # « lui » vs the name is fine in a question, not in the story
            found.append(_f('warn', 'parity', f'{key}: people differ (fr {sorted(fr & people)}, en {sorted(en & people)})'))

    # every slot resolves to something that exists
    names_ok = defined | set(t.people) | set(t.pick) | {'answer'}
    texts = [t.text('story'), t.text('question'), t.answer.get('unit') or {}] + t.text_list('hints') \
        + t.text_list('steps') + t.text_list('mistakes')
    for block in texts:
        for lang in ('fr', 'en'):
            for body in engine._SLOT.findall(block.get(lang) or ''):
                head = _slot_heads('{' + body + '}')
                for h in head:
                    if h not in names_ok:
                        found.append(_f('error', 'slot', f'{lang}: {{{body}}} refers to unknown « {h} »'))
                if '.' in body and '#' not in body:
                    h, field = body.split('.', 1)
                    if h in t.people and field not in PERSON_FORMS:
                        found.append(_f('error', 'slot', f'{lang}: {{{body}}}: unknown person form'))

    # numbers shown vs numbers used — seen from the student's side: the answer is solved
    # from what the text shows, so the walk stops at every shown quantity
    shown = set(_numeric_slots(t, t.text('story').get('fr')) + _numeric_slots(t, t.text('question').get('fr')))
    used, hidden = solution_leaves(t, shown)
    for n in sorted(hidden):
        found.append(_f('error', 'hidden-data', f'the answer needs « {n} » but the story never shows it'))
    for n in sorted(shown - used - t.unused - {'answer'}):
        found.append(_f('error', 'unused-data', f'the story shows « {n} » but the answer never uses it '
                                                f'(declare it in "unused" if it is extra information on purpose)'))
    if t.unused and t.level == 'easy':
        found.append(_f('warn', 'unused-data', 'extra information at the easy level'))
    if 'answer' in shown:
        found.append(_f('error', 'leak', 'the story or question shows the answer'))

    # one question, at the end; a unit
    for lang in ('fr', 'en'):
        q = (t.text('question').get(lang) or '').strip()
        s = t.text('story').get(lang) or ''
        if q.count('?') != 1 or not q.endswith('?'):
            found.append(_f('error', 'one-question', f'{lang}: the question must be one sentence ending in « ? »'))
        if '?' in s:
            found.append(_f('error', 'one-question', f'{lang}: the story itself asks a question'))
        if t.answer.get('type') != 'money' and not (t.answer.get('unit') or {}).get(lang):
            found.append(_f('error', 'unit', f'{lang}: say what the answer counts (answer.unit)'))

    # hints are questions; steps reach the answer; mistakes exist
    hints = t.text_list('hints')
    if not hints:
        found.append(_f('error', 'hints', 'at least one hint'))
    for i, h in enumerate(hints):
        for lang in ('fr', 'en'):
            if not (h.get(lang) or '').rstrip().endswith('?'):
                found.append(_f('warn', 'hints', f'hints[{i}].{lang}: write hints as questions'))
    steps = t.text_list('steps')
    if not steps:
        found.append(_f('error', 'steps', 'at least one worked step'))
    else:
        last = _slot_heads(steps[-1].get('fr'))
        if t.answer.get('value') not in last and 'answer' not in last:
            found.append(_f('error', 'steps', 'the last step must show the answer ({answer} or the answer quantity)'))
    if not t.text_list('mistakes'):
        found.append(_f('error', 'mistakes', 'list at least one classic mistake with its feedback'))
    return found


def _decimals(x):
    x = Fraction(x)
    for p in range(0, 7):
        if (x * 10 ** p).denominator == 1:
            return p
    return 99


def sample_check(t, n=300, seed=1):
    from qastudio.lint import lint_question     # the same linter the QA Studio runs

    found = []
    state = random.getstate()
    random.seed(seed)
    try:
        answers, prompts, collide, lint_errors = Counter(), set(), Counter(), Counter()
        kind = t.answer.get('type', 'integer')
        for i in range(n):
            try:
                d = engine.draw(t)
                p = engine.build(t, d)
            except (engine.TemplateError, expr.ExprError) as exc:
                found.append(_f('error', 'draw', str(exc)))
                break
            a = d.answer
            answers[a] += 1
            prompts.add(p['prompt_fr'])
            if kind == 'integer' and a.denominator != 1:
                found.append(_f('error', 'answer-type', f'answer {a} is not a whole number')); break
            if kind == 'money' and _decimals(a) > 2:
                found.append(_f('error', 'answer-type', f'money answer {float(a)} has more than 2 decimals')); break
            if kind == 'decimal' and _decimals(a) > 3:
                found.append(_f('error', 'answer-type', f'decimal answer {float(a)} has more than 3 decimals')); break
            if not t.signed:
                neg = [k for k in list(t.let) + ['__answer__'] if d.env[k] < 0]
                if neg:
                    found.append(_f('error', 'negative', f'negative value for {neg[0]} ({d.env[neg[0]]})')); break
            if a == 0:
                found.append(_f('warn', 'zero', 'an answer of 0 (is that a fair question?)'))
            kept = {m['error_type'] for m in p['misconceptions']}
            for m in t.text_list('mistakes'):
                if m.get('error_type', 'application') not in kept:
                    collide[m.get('error_type', 'application')] += 1
            if i < 60:                                 # the linter is slower: a good spread is enough
                for lang in ('fr', 'en'):
                    for f in lint_question(dict(p), lang, signed=t.signed):
                        if f['severity'] == 'error':
                            lint_errors[f"{f['rule']}: {f['message'][:90]}"] += 1
        if len(prompts) < min(30, n // 3):
            found.append(_f('warn', 'variety', f'only {len(prompts)} different problems in {n} draws'))
        for err, c in collide.items():
            if c > n * 0.5:
                found.append(_f('warn', 'mistakes', f'mistake « {err} » is skipped in {c}/{n} draws (same value as the answer or as an earlier mistake)'))
        for msg, c in lint_errors.most_common(5):
            found.append(_f('error', 'lint', f'{msg} ({c}×)'))
    finally:
        random.setstate(state)
    # identical warnings collapse to one line
    out, seen = [], set()
    for f in found:
        key = (f['level'], f['rule'], f['message'])
        if key not in seen:
            seen.add(key)
            out.append(f)
    return out


def check(t, n=300):
    found = static_check(t)
    if not any(f['level'] == 'error' for f in found):
        found += sample_check(t, n)
    return found
