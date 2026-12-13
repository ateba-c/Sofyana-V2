"""
Typed answer checking — the single source of truth for "is this answer right?".

Every problem declares (or we infer) an ``answer_type``.  The same type drives
both the server-side comparison and the input widget shown to the student, so
what the front end accepts and what the back end compares can never drift apart.

Comparison is by *value*, never by string:  "6" == "6.0" == "6,0" == "6 cm",
"1/2" == "2/4" == "0.5",  "1 h 30 min" == "90 min",  "(3, 4)" == "3,4".

Conventions (Québec French first, English tolerated):
- A comma is always a DECIMAL separator ("3,5" → 3.5). Thousands are grouped
  with spaces ("1 234"), never with commas.
- Trailing units, currency signs and words are ignored for numeric types.
"""
import re
import unicodedata
from fractions import Fraction

ANSWER_TYPES = [
    ('integer',         'Integer'),
    ('signed',          'Integer that may be negative (shows a ± key)'),
    ('decimal',         'Decimal number'),
    ('fraction',        'Fraction'),
    ('money',           'Money amount'),
    ('duration',        'Duration (h / min)'),
    ('coordinate',      'Coordinate pair (x, y)'),
    ('symbol',          'Comparison symbol (<, >, =)'),
    ('text',            'Free text / word'),
    ('french_word',     'French word / short phrase (accents preserved, case-insensitive)'),
    ('french_strict',   'French exact (accents, case and punctuation preserved)'),
    ('french_sentence', 'French sentence (accents & punctuation preserved, flexible spacing)'),
]
NUMERIC_TYPES = {'integer', 'signed', 'decimal', 'fraction', 'money'}
FRENCH_TYPES  = {'french_word', 'french_strict', 'french_sentence', 'french_punct'}   # french_punct: one sign (. ? !)

_UNICODE_MINUS = '−'
_SPACES = '   '          # nbsp, narrow nbsp, thin space
_CURRENCY = '$€£'

_DURATION_RE = re.compile(
    r'^\s*(?:(\d+)\s*(?:h(?:eures?|ours?|rs?|r)?|:))?\s*(?:(\d+)\s*(?:min(?:utes?)?|m|mn)?)?\s*$',
    re.IGNORECASE)
# A time of day: « 16 h 05 », « 16h05 », « 16:05 », « 16 h », « 16 heures 05 », « 4:05 pm ».
# An hour mark (h / : ) is required, so a duration typed in minutes (« 965 min ») is refused.
_CLOCK_RE = re.compile(
    r'^\s*(\d{1,2})\s*(?:h(?:eures?|rs?)?|:)\s*(?:(\d{1,2})\s*(?:min(?:utes?)?)?)?\s*([ap]\.?\s*m\.?)?\s*$',
    re.IGNORECASE)
_COORD_RE = re.compile(r'^\s*\(?\s*(-?[\d.,]+)\s*[;,]\s*(-?[\d.,]+)\s*\)?\s*$')
_MIXED_RE = re.compile(r'^(-?)(\d+)\s+(\d+)\s*/\s*(\d+)$')
_FRAC_RE = re.compile(r'^(-?\d+)\s*/\s*(-?\d+)$')
_SYMBOLS = {'<', '>', '=', '≤', '≥', '≠'}


# ── low-level normalisation ──────────────────────────────────────────────────

def _clean(s) -> str:
    s = '' if s is None else str(s)
    for ch in _SPACES:
        s = s.replace(ch, ' ')
    s = s.replace(_UNICODE_MINUS, '-').replace('–', '-')
    s = re.sub(r'\s+', ' ', s).strip()
    return re.sub(r'^-\s+(?=\d)', '-', s)          # "- 4" → "-4"


def _strip_units(s: str) -> str:
    """Drop currency signs, unit words, degree/exponent marks from a numeric string."""
    s = s.strip()
    s = s.strip(_CURRENCY).strip()
    s = re.sub(r'\s*(mm|cm|dm|km|m)\s*[23]\s*$', '', s)       # "24 cm2", "60 cm3" (no ² key on the keyboard)
    # Trailing unit words / symbols: "12 cm", "5 m²", "20 °C".  Only strip when
    # no digit follows the unit, so "1 h 20 min" is NOT reduced to "1".
    s = re.sub(r'\s*[a-zA-Zµ°²³%]+[^\d]*$', '', s).strip()     # "%" too: "25 %" in a percent question
    s = s.strip(_CURRENCY).strip()
    return s


def parse_number(s):
    """
    Parse a student-typed numeric string into a Fraction (exact), or None.
    Accepts integers, decimals (dot or comma), simple fractions, mixed numbers,
    thousands grouped with spaces, and trailing units.
    """
    s = _clean(s)
    if not s:
        return None
    s = _strip_units(s)
    if not s:
        return None
    m = _MIXED_RE.match(s)
    if m:
        sign, whole, num, den = m.groups()
        if int(den) == 0:
            return None
        val = Fraction(int(whole)) + Fraction(int(num), int(den))
        return -val if sign else val
    m = _FRAC_RE.match(s)
    if m:
        num, den = int(m.group(1)), int(m.group(2))
        if den == 0:
            return None
        return Fraction(num, den)
    # thousands with spaces: "1 234 567" → "1234567" (only groups of 3)
    if re.fullmatch(r'-?\d{1,3}(?: \d{3})+(?:[.,]\d+)?', s):
        s = s.replace(' ', '')
    s = s.replace(',', '.')
    if re.fullmatch(r'-?\d+\.', s):          # "3." → "3"
        s = s[:-1]
    if re.fullmatch(r'-?\d+(?:\.\d+)?', s) or re.fullmatch(r'-?\.\d+', s):
        try:
            return Fraction(s)
        except (ValueError, ZeroDivisionError):
            return None
    return None


def parse_duration(s):
    """'1 h 30 min' / '1h30' / '1:30' / '90 min' / '2 h' → minutes (int), or None."""
    s = _clean(s).lower()
    if not s:
        return None
    m = _DURATION_RE.match(s)
    if not m or (m.group(1) is None and m.group(2) is None):
        return None
    hours = int(m.group(1) or 0)
    mins = int(m.group(2) or 0)
    # "2 h" alone → 120; "45" alone (no unit) → treat as minutes
    return hours * 60 + mins


def parse_clock_time(s):
    """'16 h 05' / '16h05' / '16:05' / '16 h' / '4:05 pm' → minutes after midnight (int), or None."""
    m = _CLOCK_RE.match(_clean(s).lower())
    if not m:
        return None
    h, mins = int(m.group(1)), int(m.group(2) or 0)
    if mins > 59 or h > 24:
        return None
    ampm = (m.group(3) or '').replace('.', '').replace(' ', '')
    if ampm:
        if not 1 <= h <= 12:
            return None
        h = h % 12 + (12 if ampm == 'pm' else 0)
    return (h % 24) * 60 + mins


def parse_coordinate(s):
    s = _clean(s)
    m = _COORD_RE.match(s)
    if not m:
        return None
    x, y = parse_number(m.group(1)), parse_number(m.group(2))
    if x is None or y is None:
        return None
    return (x, y)


def normalize_text(s) -> str:
    """Case-, accent- and punctuation-insensitive form for word answers."""
    s = _clean(s).casefold()
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r'[\s\.\!\?\;\:]+$', '', s)          # trailing punctuation
    s = re.sub(r"[’']", "'", s)
    return re.sub(r'\s+', ' ', s).strip()


def normalize_french(s, *, case_sensitive=False, sentence=False) -> str:
    """Accent-preserving normalization for French-subject answers (upgrades.md §5).

    Uses Unicode NFC so composed/decomposed forms match without ever stripping
    diacritics. Unifies apostrophes and non-breaking spaces/hyphens.
    """
    s = '' if s is None else str(s)
    s = unicodedata.normalize('NFC', s)
    for ch in _SPACES:
        s = s.replace(ch, ' ')
    s = s.replace('\u2011', '-')                    # non-breaking hyphen → regular hyphen
    s = re.sub(r"[’‘ʼ]", "'", s)
    s = re.sub(r'\s+', ' ', s).strip()
    if not case_sensitive and not sentence:
        # a word answer: a stray final period or « ! » typed by the child is not part of the word
        s = re.sub(r'\s*[.!?;:,]+$', '', s)
    if sentence:
        # Tolerate space/no-space differences before : ; ? ! and inside « » (OQLF vs keyboard typing)
        s = re.sub(r'\s*([:;?!])', r'\1', s)
        s = re.sub(r'«\s*', '«', s)
        s = re.sub(r'\s*»', '»', s)
    if not case_sensitive:
        s = s.casefold()
    return s


# ── inference for problems that don't declare a type ────────────────────────

def infer_answer_type(correct_answers) -> str:
    """
    Guess the answer type from the accepted answers of a legacy generator.
    Explicit ``answer_type`` on a problem always wins over this.
    """
    answers = [_clean(a) for a in (correct_answers or []) if _clean(a)]
    if not answers:
        return 'text'
    if all(a in _SYMBOLS for a in answers):
        return 'symbol'
    if any(_COORD_RE.match(a) and '(' in a for a in answers):
        return 'coordinate'
    if any(re.search(r'\d\s*(h|min)\b', a, re.IGNORECASE) for a in answers):
        return 'duration'
    if any(ch in a for a in answers for ch in _CURRENCY):
        return 'money'
    parsed = [parse_number(a) for a in answers]
    if all(p is not None for p in parsed):
        if any('/' in a for a in answers):
            return 'fraction'
        if all(p.denominator == 1 for p in parsed) and not any(re.search(r'[.,]\d', a) for a in answers):
            return 'signed' if any(p < 0 for p in parsed) else 'integer'
        return 'decimal'
    return 'text'


# ── the check ────────────────────────────────────────────────────────────────

def check_answer(submitted, correct_answers, answer_type=None) -> bool:
    """
    True if ``submitted`` matches any of ``correct_answers`` under ``answer_type``.
    Falls back to a tolerant text comparison whenever typed parsing fails, so a
    mistyped type can never make a correct answer fail.
    """
    correct_answers = [c for c in (correct_answers or []) if _clean(c)]
    if not correct_answers:
        return False
    answer_type = answer_type or infer_answer_type(correct_answers)
    sub_clean = _clean(submitted)
    if not sub_clean:
        return False

    if answer_type in NUMERIC_TYPES:
        sub = parse_number(sub_clean)
        if sub is not None:
            for c in correct_answers:
                if parse_number(c) == sub:
                    return True

    elif answer_type == 'duration':
        sub = parse_duration(sub_clean)
        if sub is not None:
            for c in correct_answers:
                if parse_duration(c) == sub:
                    return True

    elif answer_type == 'clock_time':
        # The accepted readings are listed in correct_answers (e.g. 16 h 05 and,
        # when the 12-hour face allows it, 4 h 05); compared as times of day.
        sub = parse_clock_time(sub_clean)
        if sub is not None:
            for c in correct_answers:
                if parse_clock_time(c) == sub:
                    return True
        return False

    elif answer_type == 'coordinate':
        sub = parse_coordinate(sub_clean)
        if sub is not None:
            for c in correct_answers:
                if parse_coordinate(c) == sub:
                    return True

    elif answer_type == 'symbol':
        s = sub_clean.replace(' ', '')
        s = {'=<': '≤', '<=': '≤', '=>': '≥', '>=': '≥', '==': '='}.get(s, s)
        for c in correct_answers:
            if _clean(c).replace(' ', '') == s:
                return True

    elif answer_type in FRENCH_TYPES:
        # Early return: never fall through to accent-stripping normalize_text() or parse_number().
        case_sensitive = answer_type in ('french_strict', 'french_sentence', 'french_punct')
        sentence = answer_type == 'french_sentence'
        sub = normalize_french(submitted, case_sensitive=case_sensitive, sentence=sentence)
        if not sub:
            return False
        return any(
            normalize_french(c, case_sensitive=case_sensitive, sentence=sentence) == sub
            for c in correct_answers
        )

    # Universal fallback: tolerant text equality, then numeric equality.
    norm = normalize_text(sub_clean)
    for c in correct_answers:
        if normalize_text(c) == norm:
            return True
    sub_num = parse_number(sub_clean)
    if sub_num is not None and answer_type not in ('duration', 'coordinate'):
        for c in correct_answers:
            if parse_number(c) == sub_num:
                return True
    return False


# ── front-end input spec ─────────────────────────────────────────────────────

def input_spec(answer_type, lang='en') -> dict:
    """
    What the text input should look like for this answer type.  Keys:
    ``inputmode`` (mobile keyboard), ``placeholder``, ``pattern`` (soft, client
    side only), ``hint`` (short format reminder shown under the field).
    """
    fr = lang == 'fr'
    specs = {
        'integer':    dict(inputmode='numeric', pattern=r'[-0-9 ]*',
                           placeholder='12',
                           hint='Un nombre entier' if fr else 'A whole number'),
        'signed':     dict(inputmode='numeric', pattern=r'[-−0-9 ]*',
                           placeholder='−5', signed=True,
                           hint='Un nombre entier — touche ± pour un nombre négatif' if fr else 'A whole number — use ± for a negative number'),
        'decimal':    dict(inputmode='decimal', pattern=r'[-0-9 .,]*',
                           placeholder='3,5' if fr else '3.5',
                           hint='Utilise la virgule pour les décimales' if fr else 'Use a dot or comma for decimals'),
        'money':      dict(inputmode='decimal', pattern=r'[-0-9 .,$€]*',
                           placeholder='4,50' if fr else '4.50',
                           hint='Montant en dollars, ex. 4,50' if fr else 'Amount in dollars, e.g. 4.50'),
        'fraction':   dict(inputmode='text', pattern=r'[-0-9 /.,]*',
                           placeholder='3/4',
                           hint='Écris la fraction avec /, ex. 3/4' if fr else 'Write the fraction with /, e.g. 3/4'),
        'duration':   dict(inputmode='text', pattern=r'[0-9 hminHMIN:]*',
                           placeholder='1 h 30 min',
                           hint='Ex. 1 h 30 min ou 90 min' if fr else 'e.g. 1 h 30 min or 90 min'),
        'clock_time': dict(inputmode='text', pattern=r'[0-9 hH:]*',
                           placeholder='16 h 05' if fr else '16:05',
                           hint='Une heure, ex. 16 h 05' if fr else 'A time of day, e.g. 16:05'),
        'coordinate': dict(inputmode='text', pattern=r'[-0-9 (),;]*',
                           placeholder='(3, 4)',
                           hint='Écris x, y — ex. (3, 4)' if fr else 'Write x, y — e.g. (3, 4)'),
        'symbol':     dict(inputmode='text', pattern=r'[<>=≤≥ ]*',
                           placeholder='<  >  =',
                           hint='Tape <, > ou =' if fr else 'Type <, > or ='),
        'text':            dict(inputmode='text', pattern='',
                                placeholder='Ta réponse…' if fr else 'Your answer…',
                                hint=''),
        'french_word':     dict(inputmode='text', pattern='', accent_bar=True,
                                placeholder='Ta réponse…' if fr else 'Ta réponse (en français)…',
                                hint='N’oublie pas les accents (é, è, ê, à, ç…)' if fr else 'Include French accents (é, è, ê, à, ç…)'),
        'french_strict':   dict(inputmode='text', pattern='', accent_bar=True,
                                placeholder='Ta réponse…' if fr else 'Ta réponse (en français)…',
                                hint='Fais attention aux majuscules, aux accents et à la ponctuation' if fr else 'Watch capitalization, accents and punctuation'),
        'french_punct':    dict(inputmode='text', pattern='',
                                placeholder='.  ?  !',
                                hint='Tape un seul signe : . ou ? ou !' if fr else 'Type one sign: . or ? or !'),
        'french_sentence': dict(inputmode='text', pattern='', accent_bar=True,
                                placeholder='Écris la phrase…' if fr else 'Écris la phrase en français…',
                                hint='Majuscule au début, accents et ponctuation à la fin' if fr else 'Capital letter, accents and ending punctuation'),
    }
    return dict(specs.get(answer_type) or specs['text'], answer_type=answer_type or 'text')
