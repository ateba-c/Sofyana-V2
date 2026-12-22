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


def _time_problem(kind, v):
    """A clock time must be whole minutes within the day (no midnight crossing); a duration, positive whole minutes."""
    if kind == 'clock_time' and (v.denominator != 1 or not 0 <= v < 24 * 60):
        return f'time {v} min is not a time of the same day'
    if kind == 'duration' and (v.denominator != 1 or v <= 0):
        return f'duration {v} min is not a positive whole number of minutes'
    return ''


def static_check(t):
    if t.is_mission:
        return mission_static_check(t)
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
        if t.answer.get('type') not in ('money',) + engine.TIME_TYPES and not (t.answer.get('unit') or {}).get(lang):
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
            if bad := _time_problem(kind, a):
                found.append(_f('error', 'answer-type', f'answer {bad}')); break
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
        found += (mission_sample_check(t, n) if t.is_mission else sample_check(t, n))
    return found


# ── missions ──────────────────────────────────────────────────────────────────

def checkpoint_exprs(c):
    """The expressions that decide a checkpoint's answer (what the child must compute)."""
    kind = c.get('type', 'number')
    if kind == 'number':
        return [c.get('value', '')]
    if kind == 'choice':
        return [o['correct'] for o in c.get('options') or [] if isinstance(o.get('correct'), str)]
    return []


def leaves(t, src, shown):
    """Walk an expression from the child's side: a shown quantity (or a known fact) is a leaf the child
    has; a hidden intermediate is expanded; a hidden drawn number is data the child cannot know.
    Returns (shown quantities used, hidden numbers needed)."""
    used, hidden, seen = set(), set(), set()
    todo = list(expr.names(src)) if src else []
    facts = set(t.facts)
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        if n in shown:
            used.add(n)
        elif n in facts:
            continue
        elif n in t.let:
            todo.extend(expr.names(t.let[n]))
        else:
            hidden.add(n)
    return used, hidden


def _known_skills():
    from quiz.generators import SKILL_MAP
    return set(SKILL_MAP)


def mission_static_check(t):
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
    known = _known_skills()
    if not t.skills:
        found.append(_f('error', 'skills', 'list the concepts (skills) this mission is offered on'))
    for sk in t.skills:
        if sk not in known:
            found.append(_f('error', 'skills', f'unknown skill « {sk} »'))
    for f in t.facts:
        if f not in engine.FACTS:
            found.append(_f('error', 'facts', f'unknown fact « {f} » (known: {", ".join(sorted(engine.FACTS))})'))

    defined = set(t.params) | {f'{k}_{f}' for k, v in t.pick.items() for opt in v for f in (opt.get('values') or {})} \
        | set(t.facts)
    for name, src in t.let.items():
        missing = expr.names(src) - defined
        if missing:
            found.append(_f('error', 'let', f'{name} = {src}: uses {sorted(missing)} before they exist'))
        defined.add(name)
    srcs = list(t.require)
    for c in t.checkpoints:
        srcs += checkpoint_exprs(c) + [m.get('value', '') for m in c.get('mistakes') or []]
        srcs += [g.get('value', '') for g in c.get('guide') or []]
        if c.get('when'):
            srcs.append(c['when'])
    for src in srcs:
        missing = expr.names(src) - defined
        if missing:
            found.append(_f('error', 'expr', f'« {src} » uses unknown {sorted(missing)}'))

    for key in ('goal', 'story'):
        block = d.get(key) or {}
        if not block.get('fr') or not block.get('en'):
            found.append(_f('error', 'language', f'{key}: needs both fr and en'))
    for lang in ('fr', 'en'):
        if '?' in (t.text('story').get(lang) or ''):
            found.append(_f('error', 'one-question', f'{lang}: the story asks a question (questions belong to checkpoints)'))
    fr = set(_numeric_slots(t, t.text('story').get('fr')))
    en = set(_numeric_slots(t, t.text('story').get('en')))
    if fr != en:
        found.append(_f('error', 'parity', f'story: fr shows {sorted(fr)}, en shows {sorted(en)}'))

    # every slot resolves
    names_ok = defined | set(t.people) | set(t.pick) | {'answer'}
    blocks = [t.text('story'), d.get('goal') or {}, d.get('method') or {}] + list(d.get('looking_for') or [])
    for c in t.checkpoints:
        blocks += [c.get(k) or {} for k in ('ask', 'hint', 'hint2', 'explain', 'unit', 'a', 'b')]
        blocks += [g.get(k) or {} for g in c.get('guide') or [] for k in ('ask', 'explain', 'unit')]
        blocks += list(c.get('mistakes') or []) + list(c.get('options') or [])
        blocks += [{'fr': o.get('why_fr', ''), 'en': o.get('why_en', '')} for o in c.get('options') or []]
    for block in blocks:
        for lang in ('fr', 'en'):
            for body in engine._SLOT.findall(block.get(lang) or ''):
                for h in _slot_heads('{' + body + '}'):
                    if h not in names_ok:
                        found.append(_f('error', 'slot', f'{lang}: {{{body}}} refers to unknown « {h} »'))
                if '.' in body and '#' not in body:
                    h, field = body.split('.', 1)
                    if h in t.people and field not in PERSON_FORMS:
                        found.append(_f('error', 'slot', f'{lang}: {{{body}}}: unknown person form'))

    from .missions import TRACKS
    if d.get('track') and d['track'] not in TRACKS:
        found.append(_f('error', 'track', f'unknown track « {d["track"]} » (known: {", ".join(TRACKS)})'))
    if d.get('method') and (not d['method'].get('fr') or not d['method'].get('en')):
        found.append(_f('error', 'language', 'method: needs both fr and en'))
    lf = d.get('looking_for') or []
    if lf and (len(lf) < 2 or sum(1 for o in lf if o.get('correct')) != 1):
        found.append(_f('error', 'looking-for', 'looking_for: at least 2 options, exactly one "correct": true'))

    cps = t.checkpoints
    if len(cps) < 3:           # 3–5 *shown* per draw is checked on the samples ("when" picks a branch)
        found.append(_f('error', 'checkpoints', f'{len(cps)} checkpoints: a mission has 3 to 5'))
    if not any(c.get('type', 'number') == 'number' for c in cps):
        found.append(_f('error', 'checkpoints', 'at least one checkpoint asks for a number'))
    shown = set(fr)
    all_shown = set(fr)
    exempt = set()              # numbers of a sufficiency fact (shown to be judged, not computed with)
    values = set()              # earlier checkpoints' answers: the child has them
    used_all = set()
    ids = [c.get('id') for c in cps]
    if len(set(ids)) != len(ids) or not all(ids):
        found.append(_f('error', 'checkpoints', 'every checkpoint needs a unique "id"'))
    for i, c in enumerate(cps):
        where = f'checkpoints[{i}] ({c.get("id", "?")})'
        kind = c.get('type', 'number')
        if kind not in engine.CHECKPOINT_TYPES:
            found.append(_f('error', 'checkpoints', f'{where}: type must be one of {engine.CHECKPOINT_TYPES}'))
            continue
        if c.get('skill') not in t.skills and c.get('skill') not in known:
            found.append(_f('error', 'skills', f'{where}: skill « {c.get("skill")} » unknown'))
        elif not c.get('skill'):
            found.append(_f('error', 'skills', f'{where}: tag the concept this step exercises ("skill")'))
        for key in ('ask', 'explain'):
            if not (c.get(key) or {}).get('fr') or not (c.get(key) or {}).get('en'):
                found.append(_f('error', 'language', f'{where}: {key} needs both fr and en'))
        for lang in ('fr', 'en'):
            q = ((c.get('ask') or {}).get(lang) or '').strip()
            if q.count('?') != 1 or not q.endswith('?'):
                found.append(_f('error', 'one-question', f'{where}.{lang}: the ask must be one question ending in « ? »'))
            h = ((c.get('hint') or {}).get(lang) or '').strip()
            if not h:
                found.append(_f('warn', 'hints', f'{where}.{lang}: no hint'))
            elif not h.endswith('?'):
                found.append(_f('warn', 'hints', f'{where}.{lang}: write hints as questions'))
        ask_fr = set(_numeric_slots(t, (c.get('ask') or {}).get('fr')))
        ask_en = set(_numeric_slots(t, (c.get('ask') or {}).get('en')))
        if ask_fr != ask_en:
            found.append(_f('error', 'parity', f'{where}: ask fr shows {sorted(ask_fr)}, en shows {sorted(ask_en)}'))
        shown |= ask_fr
        all_shown |= ask_fr
        if kind == 'enough':
            for key in ('a', 'b'):
                blk = c.get(key) or {}
                if not blk.get('fr') or not blk.get('en'):
                    found.append(_f('error', 'language', f'{where}: fact {key} needs both fr and en'))
                exempt |= set(_numeric_slots(t, blk.get('fr'))) | set(_numeric_slots(t, blk.get('en')))
            if c.get('answer') not in engine.ENOUGH_ANSWERS:
                found.append(_f('error', 'enough', f'{where}: answer must be one of {engine.ENOUGH_ANSWERS}'))
        if kind == 'choice':
            opts = c.get('options') or []
            if len(opts) < 2:
                found.append(_f('error', 'choice', f'{where}: at least 2 options'))
            for j, o in enumerate(opts):
                if not o.get('fr') or not o.get('en'):
                    found.append(_f('error', 'language', f'{where}: option {j} needs both fr and en'))
                if 'correct' not in o:
                    o.setdefault('correct', False)
        if kind == 'number':
            if c.get('answer_type', 'integer') not in engine.ANSWER_TYPES:
                found.append(_f('error', 'answer', f'{where}: answer_type must be one of {engine.ANSWER_TYPES}'))
            if c.get('answer_type') not in ('money',) + engine.TIME_TYPES:
                for lang in ('fr', 'en'):
                    if not (c.get('unit') or {}).get(lang):
                        found.append(_f('error', 'unit', f'{where}.{lang}: say what the answer counts ("unit")'))
            if not c.get('mistakes'):
                found.append(_f('warn', 'mistakes', f'{where}: no classic mistake listed'))
            v = c.get('value', '')
            if v in shown:
                found.append(_f('error', 'leak', f'{where}: its answer « {v} » is already shown to the child'))
        guide = c.get('guide') or []
        if guide and kind != 'number':
            found.append(_f('error', 'guide', f'{where}: step-by-step "guide" is for number checkpoints'))
        sub_values = set()
        for k, g in enumerate(guide):
            gw = f'{where}.guide[{k}]'
            for key in ('ask', 'explain'):
                if not (g.get(key) or {}).get('fr') or not (g.get(key) or {}).get('en'):
                    found.append(_f('error', 'language', f'{gw}: {key} needs both fr and en'))
            for lang in ('fr', 'en'):
                q = ((g.get('ask') or {}).get(lang) or '').strip()
                if q.count('?') != 1 or not q.endswith('?'):
                    found.append(_f('error', 'one-question', f'{gw}.{lang}: the ask must be one question ending in « ? »'))
            if g.get('answer_type', 'integer') not in engine.ANSWER_TYPES:
                found.append(_f('error', 'answer', f'{gw}: answer_type must be one of {engine.ANSWER_TYPES}'))
            if g.get('answer_type') not in ('money',) + engine.TIME_TYPES:
                for lang in ('fr', 'en'):
                    if not (g.get('unit') or {}).get(lang):
                        found.append(_f('error', 'unit', f'{gw}.{lang}: say what the answer counts ("unit")'))
            for lang in ('fr', 'en'):
                if ((g.get('ask') or {}).get(lang) or '').strip() == ((c.get('ask') or {}).get(lang) or '').strip():
                    found.append(_f('error', 'guide', f'{gw}.{lang}: repeats its checkpoint word for word (a sub-step is a smaller question)'))
            g_fr = set(_numeric_slots(t, (g.get('ask') or {}).get('fr')))
            if g_fr != set(_numeric_slots(t, (g.get('ask') or {}).get('en'))):
                found.append(_f('error', 'parity', f'{gw}: ask fr and en show different numbers'))
            _, hidden = leaves(t, g.get('value', ''), shown | values | sub_values | g_fr)
            for n in sorted(hidden):
                found.append(_f('error', 'hidden-data', f'{gw}: needs « {n} » but the child has not seen it'))
            if g.get('value') in (set(t.let) | set(t.params)):
                sub_values.add(g['value'])
        for src in checkpoint_exprs(c):
            u, hidden = leaves(t, src, shown | values)
            used_all |= u
            for n in sorted(hidden):
                found.append(_f('error', 'hidden-data', f'{where}: needs « {n} » but the child has not seen it '
                                                         f'(show it, or declare a known fact)'))
        if kind == 'number' and c.get('value') in (set(t.let) | set(t.params)):
            values.add(c['value'])
    for n in sorted(all_shown - used_all - t.unused - exempt - {'answer'}):
        found.append(_f('error', 'unused-data', f'« {n} » is shown but no checkpoint uses it '
                                                f'(declare it in "unused" if it is extra information on purpose)'))
    if t.unused and t.level == 'easy':
        found.append(_f('warn', 'unused-data', 'extra information at the easy level'))
    return found


def mission_sample_check(t, n=300, seed=1):
    from qastudio.lint import lint_mission
    from . import missions

    found = []
    state = random.getstate()
    random.seed(seed)
    try:
        stories, collide, lint_errors = set(), Counter(), Counter()
        for i in range(n):
            try:
                d = engine.draw(t)
                p = missions.build(t, d)
            except (engine.TemplateError, expr.ExprError) as exc:
                found.append(_f('error', 'draw', str(exc)))
                break
            stories.add(p['prompt_fr'])
            visible = [c for c in t.checkpoints if not c.get('when') or expr.evaluate(c['when'], d.env)]
            if not t.signed:
                # only what the child computes in this draw (a "left" step may be hidden when money is missing)
                needed = closure(t, {n for c in visible for src in checkpoint_exprs(c) for n in expr.names(src)})
                neg = [k for k in t.let if k in needed and d.env[k] < 0]
                if neg:
                    found.append(_f('error', 'negative', f'negative value for {neg[0]} ({d.env[neg[0]]})')); break
            stop = False
            if not 3 <= len(visible) <= 5:
                found.append(_f('error', 'checkpoints', f'{len(visible)} checkpoints shown in a draw: a mission has 3 to 5'))
                break
            for c, cp in zip(visible, p['checkpoints']):
                for g in c.get('guide') or []:
                    gv = expr.evaluate(g.get('value', ''), d.env)
                    gk = g.get('answer_type', 'integer')
                    if (gk == 'integer' and gv.denominator != 1) or (gk == 'money' and _decimals(gv) > 2) \
                            or (gk == 'decimal' and _decimals(gv) > 3) or (gv < 0 and not t.signed):
                        found.append(_f('error', 'answer-type', f"{cp['id']} guide: {float(gv)} does not fit {gk}")); stop = True
                if cp['type'] == 'number':
                    v = expr.evaluate(c.get('value', ''), d.env)
                    kind = cp['answer_type']
                    if kind == 'integer' and v.denominator != 1:
                        found.append(_f('error', 'answer-type', f"{cp['id']}: {v} is not a whole number")); stop = True
                    elif kind == 'money' and _decimals(v) > 2:
                        found.append(_f('error', 'answer-type', f"{cp['id']}: money {float(v)} has more than 2 decimals")); stop = True
                    elif kind == 'decimal' and _decimals(v) > 3:
                        found.append(_f('error', 'answer-type', f"{cp['id']}: {float(v)} has more than 3 decimals")); stop = True
                    elif bad := _time_problem(kind, v):
                        found.append(_f('error', 'answer-type', f"{cp['id']}: {bad}")); stop = True
                    elif v < 0 and not t.signed:
                        found.append(_f('error', 'negative', f"{cp['id']}: negative answer {v}")); stop = True
                    kept = {m['error_type'] for m in cp['misconceptions']}
                    for m in c.get('mistakes') or []:
                        if m.get('error_type', 'mission') not in kept:
                            collide[f"{cp['id']}/{m.get('error_type', 'mission')}"] += 1
                else:
                    right = sum(1 for o in cp['choices'] if o['correct'])
                    if right != 1:
                        found.append(_f('error', 'choice', f"{cp['id']}: {right} correct options in a draw (needs exactly 1)")); stop = True
            if stop:
                break
            if i < 40:
                for f in lint_mission(p, signed=t.signed):
                    if f['severity'] == 'error':
                        lint_errors[f"{f['rule']}: {f['message'][:90]}"] += 1
        if len(stories) < min(30, n // 3):
            found.append(_f('warn', 'variety', f'only {len(stories)} different missions in {n} draws'))
        for err, c in collide.items():
            if c > n * 0.5:
                found.append(_f('warn', 'mistakes', f'mistake « {err} » is skipped in {c}/{n} draws'))
        for msg, c in lint_errors.most_common(5):
            found.append(_f('error', 'lint', f'{msg} ({c}×)'))
    finally:
        random.setstate(state)
    out, seen = [], set()
    for f in found:
        key = (f['level'], f['rule'], f['message'])
        if key not in seen:
            seen.add(key)
            out.append(f)
    return out
