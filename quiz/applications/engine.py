"""
engine.py — turn an application template (JSON) into a practice problem.

A template is the *model* of a word problem, not its text:

    params    the numbers the story gives (ranges, steps, lists)
    let       named intermediate results, computed in order ("left": "a - b")
    require   conditions every draw must meet (realism, no negative leftovers…)
    answer    the one quantity asked for: an expression, its type and its unit
    story / question / hints / steps / mistakes   FR + EN text with {slots}

Because the answer, the worked steps, the hints and the feedback for known
mistakes are all *computed* from the same quantities, they cannot disagree
with each other — the failure mode of hand-written story generators.

Slots in text
    {a}            a number, formatted for the language (bold in story/question)
    {a:$}          money: « 3,50 $ » / "$3.50"      {a:frac} 3/4    {a:d1} one decimal
    {a:time}       a time of day (minutes after midnight): « 13 h 45 » / "1:45 p.m."
    {a:dur}        a duration in minutes: « 1 h 25 min » / "1 h 25 min"
                   (params {"time": ["8:00", "15:30"], "step": 5} are times; "kinds" marks lets)
    {a#item}       number + the noun agreed with it: « 12 cartes » / "12 cards"
    {a|word|words} only the agreed word (no number)
    {item.s} {item.p} {item.x}   a field of a picked word set, in the text's language
    {p1}           a person's name;  {p1.il} {p1.Il} {p1.e} {p1.le} / {p1.he} {p1.He} {p1.him} {p1.his} {p1.His}
"""
import json
import random
import re
from fractions import Fraction
from pathlib import Path

from quiz.generators import scenarios as sc

from . import expr

TEMPLATE_DIR = Path(__file__).with_name('templates')
LEVELS = ('easy', 'medium', 'hard')
ANSWER_TYPES = ('integer', 'decimal', 'money', 'fraction', 'clock_time', 'duration')
TIME_TYPES = ('clock_time', 'duration')

# Problem structures (the classic word-problem classification). A template names one;
# it is what ties a story to the maths it practises.
SCHEMAS = {
    'join':              'Ajout : départ + ajout = résultat (inconnue à n’importe quelle place)',
    'separate':          'Retrait : départ − retrait = résultat (inconnue à n’importe quelle place)',
    'part-whole':        'Partie-tout : deux parties forment un tout',
    'compare':           'Comparaison : écart, plus grand ou plus petit inconnu',
    'equal-groups':      'Groupes égaux : produit, partage (taille des groupes) ou groupement (nombre de groupes)',
    'division-remainder': 'Division avec reste à interpréter (arrondir au-dessus, au-dessous, ce qui reste)',
    'times-as-many':     'Comparaison multiplicative : k fois plus',
    'rate':              'Taux ou prix unitaire : par objet, par heure, par km',
    'money-change':      'Payer et rendre la monnaie',
    'fraction-of':       'Fraction d’une quantité',
    'percent-of':        'Pourcentage d’une quantité',
    'measure':           'Mesures en contexte (longueurs, masses, capacités, durées, conversions)',
    'area-perimeter':    'Aire ou périmètre d’un objet réel',
    'multi-step':        'Plusieurs étapes enchaînées',
}

# Known rules a mission may leave out of its text (the "one inference" tier): the child is expected to
# know them. A template lists the ones it relies on in ``facts``; they join the quantities at every draw.
FACTS = {
    'sec_per_min': 60, 'min_per_hour': 60, 'hours_per_day': 24, 'days_per_week': 7, 'weeks_per_year': 52,
    'months_per_year': 12, 'days_per_year': 365, 'mm_per_cm': 10, 'cm_per_m': 100, 'm_per_km': 1000,
    'g_per_kg': 1000, 'ml_per_l': 1000, 'cents_per_dollar': 100, 'dozen': 12, 'sides_triangle': 3,
    'sides_square': 4, 'sides_rectangle': 4, 'sides_pentagon': 5, 'sides_hexagon': 6, 'sides_octagon': 8,
    'percent_whole': 100,
}
CHECKPOINT_TYPES = ('number', 'choice', 'enough')
ENOUGH_ANSWERS = ('a', 'b', 'both', 'none')

_SLOT = re.compile(r'\{([^{}]+)\}')
_MARK = re.compile('\x01([^\x02]*)\x02([^\x03]*)\x03')
_NBSP = '\u00a0'
_NNBSP = ' '


class TemplateError(ValueError):
    pass


# ── loading ───────────────────────────────────────────────────────────────────

class Template:
    def __init__(self, data, source=''):
        self.data = data
        self.source = source
        self.id = data.get('id', '')
        self.title = data.get('title', self.id)
        self.schema = data.get('schema', '')
        self.grades = list(data.get('grades') or [])
        self.level = data.get('level', 'medium')
        self.skills = list(data.get('skills') or [])
        self.people = list(data.get('people') or [])
        self.pick = dict(data.get('pick') or {})
        self.params = dict(data.get('params') or {})
        self.let = dict(data.get('let') or {})
        self.require = list(data.get('require') or [])
        self.answer = dict(data.get('answer') or {})
        self.unused = set(data.get('unused') or [])
        self.signed = bool(data.get('signed'))
        self.kind = data.get('kind', 'story')
        self.facts = list(data.get('facts') or [])
        self.checkpoints = list(data.get('checkpoints') or [])
        if self.kind == 'mission' and not self.answer:
            # the goal is the last checkpoint with a number (what the Studio and the reports show as the key)
            last = next((c for c in reversed(self.checkpoints) if c.get('type', 'number') == 'number'), None)
            if last:
                self.answer = {'value': last.get('value', ''), 'type': last.get('answer_type', 'integer'),
                               'unit': last.get('unit') or {}}
            else:
                self.answer = {'value': '0', 'type': 'integer'}
        # parse every expression once, up front: a bad template fails at load, never in front of a child
        self._let_ast = [(k, expr.parse(v)) for k, v in self.let.items()]
        self._req_ast = [expr.parse(r) for r in self.require]
        self._ans_ast = expr.parse(self.answer.get('value', ''))
        self._mistake_ast = [expr.parse(m.get('value', '')) for m in data.get('mistakes') or []]
        for c in self.checkpoints:            # same rule for missions: every expression parses at load
            if c.get('type', 'number') == 'number':
                expr.parse(c.get('value', ''))
                for m in c.get('mistakes') or []:
                    expr.parse(m.get('value', ''))
            for o in c.get('options') or []:
                if isinstance(o.get('correct'), str):
                    expr.parse(o['correct'])
            if c.get('when'):
                expr.parse(c['when'])

    @property
    def is_mission(self):
        return self.kind == 'mission'

    def __repr__(self):
        return f'<Template {self.id}>'

    # text blocks: {'fr': str, 'en': str}
    def text(self, key):
        return self.data.get(key) or {}

    def text_list(self, key):
        return list(self.data.get(key) or [])


def load_dir(path=TEMPLATE_DIR):
    out = {}
    for f in sorted(Path(path).glob('*.json')):
        raw = json.loads(f.read_text(encoding='utf-8'))
        for data in (raw if isinstance(raw, list) else [raw]):
            t = Template(data, source=f.name)
            if t.id in out:
                raise TemplateError(f'duplicate template id {t.id} ({f.name}, {out[t.id].source})')
            out[t.id] = t
    return out


# ── drawing numbers ───────────────────────────────────────────────────────────

def _frange(lo, hi, step):
    lo, hi, step = Fraction(str(lo)), Fraction(str(hi)), Fraction(str(step))
    n = int((hi - lo) / step)
    return lo + step * random.randint(0, n)


def draw_param(spec):
    if isinstance(spec, list):                        # [lo, hi] shorthand
        spec = {'int': spec}
    if 'int' in spec:
        lo, hi = spec['int']
        step = spec.get('step', 1)
        return Fraction(lo + step * random.randint(0, (hi - lo) // step))
    if 'money' in spec:
        lo, hi = spec['money']
        return _frange(lo, hi, spec.get('step', '0.05'))
    if 'decimal' in spec:
        lo, hi = spec['decimal']
        return _frange(lo, hi, spec.get('step', '0.1'))
    if 'time' in spec:                                # clock times are minutes after midnight
        lo, hi = (_minutes(v) for v in spec['time'])
        step = spec.get('step', 5)
        return Fraction(lo + step * random.randint(0, (hi - lo) // step))
    if 'from' in spec:
        return Fraction(str(random.choice(spec['from'])))
    raise TemplateError(f'unknown parameter spec {spec}')


def _minutes(hhmm):
    """'13:45' → 825"""
    h, _, m = str(hhmm).partition(':')
    return int(h) * 60 + int(m or 0)


def param_kind(spec):
    if isinstance(spec, dict):
        for k in ('money', 'decimal'):
            if k in spec:
                return k
        if 'time' in spec:
            return 'clock_time'
        if spec.get('kind'):
            return spec['kind']
    return 'number'


class Draw:
    """One instance of a template: the people, words and numbers of a single problem."""

    def __init__(self, t, env, people, picks):
        self.t, self.env, self.people, self.picks = t, env, people, picks

    @property
    def answer(self):
        return self.env['__answer__']


def draw(t, max_tries=2000):
    names = random.sample(sc.ACTORS, len(t.people)) if t.people else []
    people = dict(zip(t.people, names))
    picks = {k: random.choice(v) for k, v in t.pick.items()}
    for _ in range(max_tries):
        env = {k: draw_param(spec) for k, spec in t.params.items()}
        env.update({f: Fraction(FACTS[f]) for f in t.facts if f in FACTS})
        # numbers that live in a picked word set ({"n": 12}) join the quantities
        for k, opt in picks.items():
            for field, v in (opt.get('values') or {}).items():
                env[f'{k}_{field}'] = Fraction(str(v))
        try:
            for name, tree in t._let_ast:
                env[name] = expr.evaluate(tree, env)
            if not all(expr.evaluate(r, env) for r in t._req_ast):
                continue
            env['__answer__'] = expr.evaluate(t._ans_ast, env)
        except expr.ExprError:
            continue
        return Draw(t, env, people, picks)
    raise TemplateError(f'{t.id}: no draw met the requirements in {max_tries} tries')


# ── formatting ────────────────────────────────────────────────────────────────

def _group(int_str):
    """12345 → 12 345 (narrow no-break space) from 5 digits; 4 digits stay plain."""
    if len(int_str) <= 4:
        return int_str
    out = ''
    while len(int_str) > 3:
        out = _NNBSP + int_str[-3:] + out
        int_str = int_str[:-3]
    return int_str + out


def fmt_number(x, lang, places=None):
    x = Fraction(x)
    neg = x < 0
    x = abs(x)
    if places is None:
        if x.denominator == 1:
            s = _group(str(x.numerator))
        else:
            # exact decimal if it has one (≤ 4 places), else a fraction
            for p in range(1, 5):
                if (x * 10 ** p).denominator == 1:
                    whole, frac = divmod(int(x * 10 ** p), 10 ** p)
                    s = _group(str(whole)) + ('.' if lang == 'en' else ',') + str(frac).zfill(p)
                    break
            else:
                s = f'{x.numerator}/{x.denominator}'
    else:
        q = round(x * 10 ** places)
        whole, frac = divmod(q, 10 ** places)
        s = _group(str(whole)) + (('.' if lang == 'en' else ',') + str(frac).zfill(places) if places else '')
    return ('−' if neg else '') + s


def fmt_money(x, lang, whole_short=True):
    """« 7,25 $ » / "$7.25"; a whole amount reads « 10 $ » / "$10" unless whole_short=False (answers)."""
    x = Fraction(x)
    s = fmt_number(x, lang, places=0 if (whole_short and x.denominator == 1) else 2)
    return f'{s}{_NNBSP}$' if lang == 'fr' else f'${s}'


def fmt_clock(x, lang):
    """825 → « 13 h 45 » / "1:45 p.m."; 480 → « 8 h » / "8:00 a.m."; 720 → « 12 h » / "12:00 p.m." (noon)."""
    m = int(Fraction(x)) % (24 * 60)
    h, mm = divmod(m, 60)
    if lang == 'fr':
        return f'{h}{_NBSP}h' + (f'{_NBSP}{mm:02d}' if mm else '')
    return f'{(h - 1) % 12 + 1}:{mm:02d}{_NBSP}{"a.m." if h < 12 else "p.m."}'


def fmt_duration(x, lang=None):
    """85 → « 1 h 25 min », 45 → « 45 min », 120 → « 2 h » (same in both languages)."""
    h, mm = divmod(int(Fraction(x)), 60)
    parts = ([f'{h}{_NBSP}h'] if h else []) + ([f'{mm}{_NBSP}min'] if mm or not h else [])
    return ' '.join(parts)


def fmt_fraction(x):
    x = Fraction(x)
    return str(x.numerator) if x.denominator == 1 else f'{x.numerator}/{x.denominator}'


def fmt_mixed(x):
    """9/4 → « 2 1/4 », 3/4 → « 3/4 », 6/2 → « 3 »."""
    x = Fraction(x)
    whole, rest = divmod(x.numerator, x.denominator)
    if rest == 0:
        return str(whole)
    return f'{whole} {rest}/{x.denominator}' if whole else f'{rest}/{x.denominator}'


def plural(n, lang):
    """French: plural from 2 (« 1,5 litre », « 2 litres »). English: plural above 1 or at 0
    ("1/2 cup", "1 cup", "2 1/4 cups", "0 cups")."""
    n = abs(Fraction(n))
    return n >= 2 if lang == 'fr' else (n > 1 or n == 0)


_PERSON_FR = {'il': ('il', 'elle'), 'Il': ('Il', 'Elle'), 'e': ('', 'e'), 'le': ('le', 'la'),
              'lui': ('lui', 'lui'), 'un': ('un', 'une')}
_PERSON_EN = {'he': ('he', 'she'), 'He': ('He', 'She'), 'him': ('him', 'her'), 'his': ('his', 'her'),
              'His': ('His', 'Her')}


class Renderer:
    """``mark``: numbers shown in bold come out as \\x01name\\x02text\\x03 instead of **text**, so a mission's
    story can be cut into tappable number tokens (guided mode: "which numbers do you need?")."""

    def __init__(self, d, lang, mark=False):
        self.d, self.lang, self.mark = d, lang, mark

    def value_kind(self, name):
        t = self.d.t
        if name in t.params:
            return param_kind(t.params[name])
        if name == t.answer.get('value') or name == '__answer__':
            return {'money': 'money', 'decimal': 'decimal', 'clock_time': 'clock_time',
                    'duration': 'duration'}.get(t.answer.get('type'), 'number')
        return (t.data.get('kinds') or {}).get(name, 'number')

    def number(self, name, fmt=''):
        x = self.d.env[name]
        if fmt == '$' or (not fmt and self.value_kind(name) == 'money'):
            return fmt_money(x, self.lang)
        if fmt == 'time' or (not fmt and self.value_kind(name) == 'clock_time'):
            return fmt_clock(x, self.lang)
        if fmt == 'dur' or (not fmt and self.value_kind(name) == 'duration'):
            return fmt_duration(x, self.lang)
        if fmt == 'frac':
            return fmt_fraction(x)
        if fmt == 'mixed':
            return fmt_mixed(x)
        if fmt.startswith('d') and fmt[1:].isdigit():
            return fmt_number(x, self.lang, int(fmt[1:]))
        return fmt_number(x, self.lang)

    def word(self, pick_name, field):
        opt = self.d.picks[pick_name]
        block = opt.get(self.lang) or {}
        if field not in block:
            raise TemplateError(f'{self.d.t.id}: word set {pick_name} has no {self.lang}.{field}')
        return block[field]

    def slot(self, body, bold):
        def b(s, name=''):
            if not bold:
                return s
            return f'\x01{name}\x02{s}\x03' if self.mark and name else f'**{s}**'
        if '#' in body:                                   # {n#item} → « 12 cartes »
            name, noun = body.split('#', 1)
            name, _, fmt = name.partition(':')
            many = plural(self.d.env[name], self.lang)
            return f'{b(self.number(name, fmt), name)} {self.word(noun, "p" if many else "s")}'
        if '|' in body:                                   # {n|carte|cartes} or {n|item}
            parts = body.split('|')
            name = '__answer__' if parts[0] == 'answer' else parts[0]
            many = plural(self.d.env[name], self.lang)
            if len(parts) == 2:
                return self.word(parts[1], 'p' if many else 's')
            return parts[2] if many else parts[1]
        if '.' in body:
            head, field = body.split('.', 1)
            if head in self.d.people:
                gi = 1 if self.d.people[head][1] == 'f' else 0
                forms = _PERSON_FR if self.lang == 'fr' else _PERSON_EN
                if field not in forms:
                    raise TemplateError(f'{self.d.t.id}: unknown person form {{{body}}} in {self.lang}')
                return forms[field][gi]
            return self.word(head, field)
        name, _, fmt = body.partition(':')
        if name in self.d.people:
            return self.d.people[name][0]
        if name == 'answer':
            name = '__answer__'
        if name not in self.d.env:
            raise TemplateError(f'{self.d.t.id}: unknown slot {{{body}}}')
        return b(self.number(name, fmt), name)

    def render(self, text, bold=False):
        out = _SLOT.sub(lambda m: self.slot(m.group(1), bold), text or '')
        if self.lang == 'fr':
            out = elide(out, [p[0] for p in self.d.people.values()])
        else:                                             # "ends at 4:00 p.m." — not "p.m.."
            out = re.sub(r'([ap]\.m\.)(\*\*|\x03)?\.', r'\1\2', out)
        return out

    def visible(self, item):
        """A step / hint / mistake with ``"when": "num > 1"`` only shows when the condition holds."""
        cond = item.get('when')
        return not cond or bool(expr.evaluate(cond, self.d.env))


def elide(text, names):
    """« de Emma » → « d’Emma », « que Inès » → « qu’Inès » — only before a person's name, the one
    word a template author cannot elide by hand because it is drawn at random."""
    vowel_names = [n for n in names if n[:1].upper() in 'AEIOUÉÈÊÀÂÎÔÛ']     # « de Yara », not « d’Yara »
    if not vowel_names:
        return text
    alt = '|'.join(re.escape(n) for n in vowel_names)
    pat = re.compile(r"\b(de|que|lorsque|puisque|jusque|De|Que)\s+(?=(?:" + alt + r")\b)")
    return pat.sub(lambda m: m.group(1)[:-1] + '’', text)


# ── the problem dict ──────────────────────────────────────────────────────────

def answer_strings(t, x, kind=None):
    kind = kind or t.answer.get('type', 'integer')
    if kind == 'money':
        fr, en = fmt_number(x, 'fr', 2), fmt_number(x, 'en', 2)
        return 'money', [f'{fr}{_NNBSP}$', fr, en]
    if kind == 'fraction':
        return 'fraction', [fmt_fraction(x)]
    if kind == 'clock_time':
        # 24-hour and 12-hour readings (a bare afternoon « 1:45 » is read as p.m. by missions.grade)
        h, mm = divmod(int(x) % 1440, 60)
        return 'clock_time', [f'{h}:{mm:02d}', fmt_clock(x, 'fr'), fmt_clock(x, 'en')]
    if kind == 'duration':
        return 'duration', [fmt_duration(x), f'{int(x)} min']
    if kind == 'decimal':
        fr, en = fmt_number(x, 'fr'), fmt_number(x, 'en')
        return 'decimal', [fr] + ([en] if en != fr else [])
    return 'integer', [fmt_number(x, 'en').replace(_NNBSP, '')]


def value_key(kind, v):
    """A value as stored for matching mistakes (parsed back by quiz.answers for its type)."""
    if kind == 'fraction':
        return fmt_fraction(v)
    if kind == 'clock_time':
        h, mm = divmod(int(v) % 1440, 60)
        return f'{h}:{mm:02d}'
    if kind == 'duration':
        return f'{int(v)} min'
    return fmt_number(v, 'en').replace(_NNBSP, '')


def build(t, d=None):
    """The problem dict (same contract as every generator), in both languages."""
    d = d or draw(t)
    out = {}
    for lang in ('fr', 'en'):
        r = Renderer(d, lang)
        story = r.render(t.text('story').get(lang), bold=True)
        question = r.render(t.text('question').get(lang), bold=True)
        unit = r.render((t.answer.get('unit') or {}).get(lang, ''))
        ans = r.number('__answer__', 'frac' if t.answer.get('type') == 'fraction' else '')
        steps = [r.render(s.get(lang)) for s in t.text_list('steps') if r.visible(s)]
        word = 'Étape' if lang == 'fr' else 'Step'
        sep = ' : ' if lang == 'fr' else ': '
        lines = [f'{word} {i + 1}{sep}{s}' for i, s in enumerate(steps)]
        lines.append(('Réponse : ' if lang == 'fr' else 'Answer: ') + (f'{ans} {unit}'.strip() if t.answer.get('type') not in ('money',) + TIME_TYPES else ans))
        out[f'prompt_{lang}'] = f'{story} {question}'.strip()
        out[f'hint_{lang}'] = ' '.join(r.render(h.get(lang)) for h in t.text_list('hints') if r.visible(h))
        out[f'explanation_{lang}'] = '\n'.join(lines)
        out[f'unit_{lang}'] = unit
    answer_type, answers = answer_strings(t, d.answer)
    mistakes = []
    seen = {d.answer}
    for m, tree in zip(t.text_list('mistakes'), t._mistake_ast):
        try:
            v = expr.evaluate(tree, d.env)
        except expr.ExprError:
            continue
        if v in seen or (v < 0 and not t.signed):
            continue                                  # never "diagnose" the right answer
        seen.add(v)
        mistakes.append({
            'value': value_key(t.answer.get('type'), v),
            'error_type': m.get('error_type', 'application'),
            'feedback_fr': Renderer(d, 'fr').render(m.get('fr')),
            'feedback_en': Renderer(d, 'en').render(m.get('en')),
        })
    out.update({
        'q_type': 'text_input',
        'answer_type': answer_type,
        'correct_answers': answers,
        'level': t.level,
        'template': t.id,
        'schema': t.schema,
        'skills': t.skills,
        'misconceptions': mistakes,
        'show_illustration': False,
        'shape_data': [], 'choices': [], 'pairs': [],
        'points': 3,
        'time_limit': 120,
    })
    return out
