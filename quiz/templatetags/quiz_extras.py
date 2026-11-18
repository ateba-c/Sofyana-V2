import json as _json
import re as _re
from django import template
from django.utils.html import escape as _escape
from django.utils.safestring import mark_safe
from quiz.geometry_utils import render_shapes as _render_shapes

register = template.Library()


@register.inclusion_tag('partials/shape_canvas.html')
def shape_canvas(shape_data, lang='en'):
    shapes = _render_shapes(shape_data or [])
    return {'shapes': shapes, 'count': len(shapes), 'lang': lang}


@register.filter
def get_item(dictionary, key):
    if isinstance(dictionary, dict):
        return dictionary.get(str(key))
    return None


@register.filter
def split_lines(value):
    """Split a \n-separated explanation into a list of non-empty lines."""
    if not value:
        return []
    return [line.strip() for line in str(value).split('\n') if line.strip()]


@register.filter
def to_json(value):
    """Serialize a Python value to a JSON string safe for inline JavaScript AND for a
    single-quoted HTML attribute (x-data='...'): a French apostrophe (J'ai...) used to
    end the attribute and break the widget. JavaScript decodes the escapes back."""
    out = _json.dumps(value)
    for ch, esc in (('&', r'\u0026'), ('<', r'\u003c'), ('>', r'\u003e'), ("'", r'\u0027')):
        out = out.replace(ch, esc)
    return mark_safe(out)


@register.filter
def speech(value):
    """Plain text for read-aloud: drop **bold** markers."""
    return _re.sub(r'\*\*(.+?)\*\*', r'\1', str(value or ''))


@register.filter
def speech_choices(choices):
    """JSON list of the choice labels (multiple choice), read after the question."""
    import json
    labels = [str(c.get('label', '')) for c in (choices or []) if isinstance(c, dict)]
    return json.dumps(labels, ensure_ascii=False)        # autoescaping makes it attribute-safe


@register.filter
def md_bold(value):
    """Render **text** as <strong>text</strong>. Escapes HTML first for safety."""
    if not value:
        return value
    safe = _escape(str(value))
    result = _re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', safe)
    # Never break inside a quantity: « 10 000 », « 12 $ », « 6 h 53 », « 25 cm », « 3 °C ».
    nb = ' '
    result = _re.sub(r'(?<=\d) (?=\d{3}\b)', nb, result)
    result = _re.sub(r'(?<=\d) (?=(?:\$|¢|%|h\b|min\b|s\b|°C|mm\b|cm\b|dm\b|km\b|m\b|g\b|kg\b|mg\b|mL\b|L\b))', nb, result)
    result = _re.sub(r'(?<=\bh) (?=\d)', nb, result)
    # French typography: the space before ? ! : ; never breaks, and units stay with their number
    # (« 4 jours », « 3 heures », « 2 semaines »); « fait-il » never splits at the hyphen.
    result = _re.sub(r' (?=[?!:;](?:\s|$|<))', nb, result)
    result = _re.sub(r'(?<=\d) (?=(?:jours?|heures?|semaines?|mois|ans|années?|minutes?|secondes?|siècles?|days?|hours?|weeks?|months?|years?|minutes?|seconds?)\b)', nb, result)
    # No break inside a hyphenated word (« a-t-il », « Saint-Marc », « Rivière-Bleue »).
    result = _re.sub(r'(?<=[^\W\d_])-(?=[^\W\d_])', '‑', result)
    # A number stays with the word it counts (« entre 3 amis »), and short products stay whole
    # (« 20 cm × 10 cm × 30 cm »).
    result = _re.sub(r'(?<=\d) (?=[^\W\d_])', nb, result)
    result = _re.sub(r'(?<=\d</strong>) (?=[^\W\d_])', nb, result)     # « **6** amis »
    result = _re.sub(r' (×|÷) ', lambda m: nb + m.group(1) + nb, result)
    result = _re.sub(r'(?<=\s)([<>=≤≥]) ', lambda m: m.group(1) + nb, result)
    # Keep short bracketed terms on one line: « (9 × 10 000) » must not split into « (9 × » / « 10 000) ».
    result = _re.sub(r'\([^()<>]{1,24}\)', lambda m: f'<span class="whitespace-nowrap">{m.group(0)}</span>', result)
    return mark_safe(result)


@register.filter
def percent(value, max_val):
    try:
        return round(int(value) / int(max_val) * 100)
    except (ValueError, ZeroDivisionError):
        return 0


@register.filter
def ordinal_fr(n):
    """French school-grade ordinal: 1 → « 1re », 2 → « 2e »…"""
    try:
        n = int(n)
    except (TypeError, ValueError):
        return n
    return '1re' if n == 1 else f'{n}e'


@register.filter
def bars_layout(spec, lang='fr'):
    """Geometry of the tap-to-build bar chart (quiz/widgets.py)."""
    from quiz.widgets import bars_layout as _bars
    return _bars(spec or {}, lang)


@register.filter
def plane_layout(spec):
    """Geometry of the tap-to-place point grid (quiz/widgets.py)."""
    from quiz.widgets import plane_layout as _plane
    return _plane(spec or {})


@register.filter
def outcome_weights(outcomes):
    """Simulator outcome weights as a plain list for the browser."""
    return [float(o.get('w', 1)) for o in outcomes or []]
