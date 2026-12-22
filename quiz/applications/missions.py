"""
missions.py — a Mission: one real-life goal reached through 3–5 graded checkpoints.

A mission template is an application template (same params / let / require / slots, see engine.py)
with ``"kind": "mission"``, a ``goal``, a ``story`` without a question, and ``checkpoints``:

    number   the child types a number (answer_type integer / decimal / money / fraction, a unit, mistakes)
    choice   the child picks one option; each option's ``correct`` is true/false or an expression
    enough   data sufficiency: facts A and B; "a" alone, "b" alone, "both" together, or "none" is enough

Every checkpoint carries the skill (concept) it exercises, its hint (a question) and its worked step.
``build(t)`` returns the payload served to the child, stored on QA samples and replayed in reports.

Help for a child who is stuck, from light to strong (2026-12, « Unit bridges »):
    hint     a question that points the way (button « Un indice »)
    hint2    a second, more precise hint (button « Un autre indice »)
    guide    sub-steps for a number checkpoint, each a small number question with its own key, answered
             one by one (button « Guide-moi pas à pas »); the checkpoint is then answered as usual
    method   the whole mission's method, a few lines (« La méthode »), shown on demand and in the summary
Texts may hold line breaks and stacked fractions ``[[12 $ // 4 gâteaux]]`` (``plain()`` flattens them).
A mission may belong to a ``track`` (a key skill such as ``rule3``), offered as its own card on the hub.
"""
import random
import re

from . import engine, expr

ENOUGH_LABELS = {
    'a':    ('L’information A suffit', 'Fact A alone is enough'),
    'b':    ('L’information B suffit', 'Fact B alone is enough'),
    'both': ('Il faut A et B ensemble', 'A and B are needed together'),
    'none': ('Même avec A et B, on ne peut pas savoir', 'Even with A and B, we cannot know'),
}
MAX_TRIES = 2                   # per checkpoint; then the value is shown and the mission goes on


def story_parts(marked):
    """'Léa a \x01n\x0212\x03 billes.' → [{'t': 'Léa a '}, {'n': 'n', 't': '12'}, {'t': ' billes.'}]"""
    out, pos = [], 0
    for m in engine._MARK.finditer(marked):
        if m.start() > pos:
            out.append({'t': marked[pos:m.start()]})
        out.append({'n': m.group(1), 't': m.group(2)})
        pos = m.end()
    if pos < len(marked):
        out.append({'t': marked[pos:]})
    return out


TRACKS = {
    'rule3': {'fr': 'Compétence clé : la règle de trois', 'en': 'Key skill: the rule of three',
              'sub_fr': 'Trouve l’unité, écris ce que tu sais, puis ce que tu cherches.',
              'sub_en': 'Find the unit, write what you know, then what you are looking for.'},
}
FRAC = re.compile(r'\[\[\s*(.+?)\s*//\s*(.+?)\s*\]\]')


def plain(text):
    """Text for surfaces that do not draw fractions (reports, blind solvers): [[a // b]] -> a / b."""
    return FRAC.sub(r'\1 / \2', text or '')


def _fmt_value(kind, v):
    return engine.value_key(kind, v)


def _number_key(t, c, d, rs):
    """Answer key of a number question (a checkpoint or one of its guide sub-steps)."""
    v = expr.evaluate(c.get('value', ''), d.env)
    atype = c.get('answer_type', 'integer')
    out = {}
    out['answer_type'], out['correct_answers'] = engine.answer_strings(t, v, atype)
    for lang, r in rs.items():
        out[f'unit_{lang}'] = r.render((c.get('unit') or {}).get(lang, ''))
        out[f'value_{lang}'] = (engine.fmt_money(v, lang, whole_short=False) if atype == 'money'
                                else engine.fmt_fraction(v) if atype == 'fraction'
                                else engine.fmt_clock(v, lang) if atype == 'clock_time'
                                else engine.fmt_duration(v) if atype == 'duration'
                                else engine.fmt_number(v, lang))
    return v, out


def needed_numbers(t):
    """(names of story numbers the solution uses, names shown but not needed) — for guided mode."""
    from . import checks
    shown = set(checks._numeric_slots(t, (t.text('story') or {}).get('fr')))
    used = set()
    for c in t.checkpoints:
        for src in checks.checkpoint_exprs(c):
            u, _ = checks.leaves(t, src, shown)
            used |= u
    return sorted(shown & used), sorted(shown - used)


def build(t, d=None):
    d = d or engine.draw(t)
    rs = {lang: engine.Renderer(d, lang) for lang in ('fr', 'en')}
    out = {'q_type': 'mission', 'template': t.id, 'schema': t.schema, 'skills': t.skills, 'level': t.level,
           'theme': t.data.get('theme', ''), 'show_illustration': False, 'shape_data': [], 'choices': [],
           'pairs': [], 'points': 3, 'time_limit': 900}
    # the help-ladder fields exist only when a mission uses them: older missions' payloads (and so the
    # fingerprints their blind solves were recorded at) stay exactly as they were
    if t.data.get('track'):
        out['track'] = t.data['track']
    for lang, r in rs.items():
        if t.data.get('method'):
            out[f'method_{lang}'] = r.render((t.data.get('method') or {}).get(lang, ''))
        out[f'goal_{lang}'] = r.render((t.data.get('goal') or {}).get(lang))
        out[f'prompt_{lang}'] = r.render(t.text('story').get(lang), bold=True)
        out[f'story_parts_{lang}'] = story_parts(engine.Renderer(d, lang, mark=True).render(t.text('story').get(lang), bold=True))
    cps = []
    for c in t.checkpoints:
        if not rs['fr'].visible(c):
            continue
        kind = c.get('type', 'number')
        cp = {'id': c.get('id', ''), 'type': kind, 'skill': c.get('skill', '')}
        for lang, r in rs.items():
            cp[f'ask_{lang}'] = r.render((c.get('ask') or {}).get(lang), bold=True)
            cp[f'hint_{lang}'] = r.render((c.get('hint') or {}).get(lang))
            if c.get('hint2'):
                cp[f'hint2_{lang}'] = r.render((c.get('hint2') or {}).get(lang, ''))
            cp[f'explain_{lang}'] = r.render((c.get('explain') or {}).get(lang))
        if kind == 'number':
            v, key = _number_key(t, c, d, rs)
            atype = key['answer_type']
            cp.update(key)
            subs = []
            for k, g in enumerate(c.get('guide') or []):
                _, sk = _number_key(t, g, d, rs)
                sub = dict(sk, k=k, type='number')
                for lang, r in rs.items():
                    sub[f'ask_{lang}'] = r.render((g.get('ask') or {}).get(lang), bold=True)
                    sub[f'explain_{lang}'] = r.render((g.get('explain') or {}).get(lang))
                subs.append(sub)
            if subs:
                cp['guide'] = subs
            seen, mistakes = {v}, []
            for m in c.get('mistakes') or []:
                try:
                    mv = expr.evaluate(m.get('value', ''), d.env)
                except expr.ExprError:
                    continue
                if mv in seen or (mv < 0 and not t.signed):
                    continue                          # never "diagnose" the right answer
                seen.add(mv)
                mistakes.append({'value': _fmt_value(atype, mv), 'error_type': m.get('error_type', 'mission'),
                                 'feedback_fr': rs['fr'].render(m.get('fr')), 'feedback_en': rs['en'].render(m.get('en'))})
            cp['misconceptions'] = mistakes
        elif kind == 'choice':
            opts = []
            for o in c.get('options') or []:
                ok = o.get('correct', False)
                ok = bool(expr.evaluate(ok, d.env)) if isinstance(ok, str) else bool(ok)
                opts.append({'label_fr': rs['fr'].render(o.get('fr')), 'label_en': rs['en'].render(o.get('en')),
                             'correct': ok, 'why_fr': rs['fr'].render(o.get('why_fr', '')),
                             'why_en': rs['en'].render(o.get('why_en', ''))})
            if c.get('shuffle'):
                random.shuffle(opts)
            cp['choices'] = opts
        elif kind == 'enough':
            for lang, r in rs.items():
                cp[f'a_{lang}'] = r.render((c.get('a') or {}).get(lang), bold=True)
                cp[f'b_{lang}'] = r.render((c.get('b') or {}).get(lang), bold=True)
            cp['choices'] = [{'label_fr': fr, 'label_en': en, 'correct': key == c.get('answer'), 'key': key}
                             for key, (fr, en) in ENOUGH_LABELS.items()]
        cps.append(cp)
    out['checkpoints'] = cps
    lf = []
    for o in t.data.get('looking_for') or []:
        lf.append({'label_fr': rs['fr'].render(o.get('fr')), 'label_en': rs['en'].render(o.get('en')),
                   'correct': bool(o.get('correct'))})
    random.shuffle(lf)
    out['looking_for'] = lf
    out['needed'], out['extra'] = needed_numbers(t)
    # the key of the whole mission = its goal (last number checkpoint); what lists and the Studio show
    last = next((c for c in reversed(cps) if c['type'] == 'number'), None)
    out['answer_type'] = last['answer_type'] if last else 'integer'
    out['correct_answers'] = last['correct_answers'] if last else []
    for lang in ('fr', 'en'):
        out[f'unit_{lang}'] = last[f'unit_{lang}'] if last else ''
        out[f'hint_{lang}'] = cps[0][f'hint_{lang}'] if cps else ''
        word, sep = ('Étape', ' : ') if lang == 'fr' else ('Step', ': ')
        out[f'explanation_{lang}'] = '\n'.join(f'{word} {i + 1}{sep}{plain(c[f"explain_{lang}"])}' for i, c in enumerate(cps))
    return out


def flat_steps(q):
    """Every question a mission asks, in order: each checkpoint preceded by its guide sub-steps
    (what a blind solver answers, so a sub-step's key is vetted like a checkpoint's)."""
    out = []
    for c in q.get('checkpoints') or []:
        for g in c.get('guide') or []:
            out.append(dict(g, type='number', id=f"{c.get('id', '')}.{g['k'] + 1}", sub=True))
        out.append(c)
    return out


# ── grading one checkpoint ────────────────────────────────────────────────────

def grade(cp, answer):
    """(correct, feedback {error_type, feedback_fr, feedback_en} or None) for one checkpoint answer.
    ``answer``: the typed text (number) or the option index (choice / enough)."""
    from quiz.answers import check_answer
    if cp['type'] == 'number':
        if check_answer(str(answer), cp.get('correct_answers') or [], cp.get('answer_type')):
            return True, None
        if cp.get('answer_type') == 'clock_time' and _afternoon(str(answer), cp.get('correct_answers') or []):
            return True, None
        from . import match_mistake
        return False, match_mistake(cp, str(answer))
    try:
        opt = cp['choices'][int(answer)]
    except (ValueError, TypeError, IndexError, KeyError):
        return False, None
    if opt.get('correct'):
        return True, None
    if opt.get('why_fr') or opt.get('why_en'):
        return False, {'error_type': f"choice_{cp.get('id', '')}"[:60], 'feedback_fr': opt.get('why_fr', ''),
                       'feedback_en': opt.get('why_en', '')}
    return False, None


def _afternoon(answer, correct):
    """« 1:45 » / « 1 h 45 » typed without a.m./p.m. for 13 h 45: the 12-hour reading of an afternoon time."""
    import re
    from quiz.answers import parse_clock_time
    if re.search(r'[ap]\.?\s*m', answer, re.I):
        return False
    got = parse_clock_time(answer)
    if got is None or not 60 <= got < 13 * 60:
        return False
    return any(parse_clock_time(c) == got + 12 * 60 for c in correct)


def public(q, lang):
    """What the browser receives: never the answers, never which option is right."""
    cps = []
    for i, c in enumerate(q['checkpoints']):
        p = {'n': i, 'type': c['type'], 'ask': c[f'ask_{lang}'], 'hint': c[f'hint_{lang}'],
             'hint2': c.get(f'hint2_{lang}', '')}
        if c.get('guide'):
            p['guide'] = [{'k': g['k'], 'ask': g[f'ask_{lang}'], 'unit': g.get(f'unit_{lang}', ''),
                           'answer_type': g.get('answer_type')} for g in c['guide']]
        if c['type'] == 'number':
            p['unit'] = c.get(f'unit_{lang}', '')
            p['answer_type'] = c.get('answer_type')
            if c.get('answer_type') in engine.TIME_TYPES:   # how to type a time: « 13 h 45 » / "1 h 25 min"
                from quiz.answers import input_spec
                p['placeholder'] = input_spec(c['answer_type'], lang)['placeholder']
        else:
            p['choices'] = [o[f'label_{lang}'] for o in c['choices']]
        if c['type'] == 'enough':
            p['a'], p['b'] = c[f'a_{lang}'], c[f'b_{lang}']
        cps.append(p)
    return {'goal': q[f'goal_{lang}'], 'story': q[f'story_parts_{lang}'], 'checkpoints': cps,
            'method': q.get(f'method_{lang}', ''), 'track': q.get('track', ''),
            'looking_for': [o[f'label_{lang}'] for o in q.get('looking_for') or []],
            'has_extraction': bool(q.get('needed'))}


def revealed(c, lang):
    """The right answer of a checkpoint as the child reads it after solving (or after the last try)."""
    if c['type'] == 'number':
        unit = '' if c.get('answer_type') in ('money',) + engine.TIME_TYPES else c.get(f'unit_{lang}', '')
        return f"{c[f'value_{lang}']} {unit}".strip()
    right = next((o for o in c['choices'] if o.get('correct')), None)
    return right[f'label_{lang}'] if right else ''
