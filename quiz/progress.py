"""
Per-skill progress summaries for the child's "Mes compétences" tab and the parent dashboard.

Built only from what ProblemInteraction already stores (skill, right/wrong, mistake
code, time): no new data is collected.  For each skill practised:

  status      'new' (< 5 answers) · 'learning' · 'mastered' (≥ 8 of the last 10 right)
  recent      the last 10 answers, oldest first, as True/False (dot strip)
  mistake     the most frequent mistake among the last 20 wrong answers, in plain words,
              with a one-line tip on what to do about it (when we have one)
"""
from collections import Counter

from .models import ProblemInteraction
from .taxonomy import topic_meta

RECENT = 10
MASTERED_AT = 8          # right answers among the last RECENT
MIN_ANSWERS = 5

# What to do about a mistake: short, actionable, for a child or a parent.
TIPS = {
    'forgot_carry':        ('Quand une colonne dépasse 9, écris les unités et reporte la dizaine dans la colonne suivante.',
                            'When a column goes over 9, write the ones and carry the ten to the next column.'),
    'extra_carry':         ('Ne reporte une retenue que si la colonne dépasse 9.',
                            'Only carry when the column goes over 9.'),
    'smaller_from_larger': ('Si le chiffre du haut est plus petit, échange d’abord 1 de la colonne suivante.',
                            'If the top digit is smaller, exchange 1 from the next column first.'),
    'forgot_borrow':       ('Après un échange, enlève 1 dans la colonne d’où vient l’échange.',
                            'After an exchange, take 1 away from the column you exchanged from.'),
    'used_addition':       ('Relis la question et trouve le mot qui dit quelle opération faire.',
                            'Read the question again and find the word that says which operation to do.'),
    'used_subtraction':    ('Relis la question et trouve le mot qui dit quelle opération faire.',
                            'Read the question again and find the word that says which operation to do.'),
    'used_multiplication': ('Relis la question et trouve le mot qui dit quelle opération faire.',
                            'Read the question again and find the word that says which operation to do.'),
    'wrong_operation':     ('Relis la question et trouve le mot qui dit quelle opération faire.',
                            'Read the question again and find the word that says which operation to do.'),
    'copied_given':        ('Un nombre de l’énoncé n’est pas la réponse : que faut-il en faire ?',
                            'A number from the question is not the answer: what must you do with it?'),
    'place_value_shift':   ('Vérifie le rang de chaque chiffre (unités, dizaines, centaines) et les conversions.',
                            'Check the place of each digit (ones, tens, hundreds) and unit conversions.'),
    'place_value':         ('Aligne bien les colonnes : unités sous unités, dizaines sous dizaines.',
                            'Line up the columns: ones under ones, tens under tens.'),
    'digits_swapped':      ('Lis le nombre chiffre par chiffre en nommant le rang de chacun.',
                            'Read the number digit by digit, naming the place of each one.'),
    'digit_swap':          ('Lis le nombre chiffre par chiffre en nommant le rang de chacun.',
                            'Read the number digit by digit, naming the place of each one.'),
    'off_by_one':          ('Recompte lentement, surtout le premier et le dernier élément.',
                            'Count again slowly, especially the first and last item.'),
    'regrouping':          ('Refais la colonne où il y a une retenue ou un emprunt.',
                            'Redo the column where there is a carry or a borrow.'),
    'sign_error':          ('Demande-toi si le résultat est au-dessus ou au-dessous de zéro.',
                            'Ask yourself whether the result is above or below zero.'),
    'reversed':            ('Le nombre de parts prises va en haut, le total des parts en bas.',
                            'The parts taken go on top, the total number of parts below.'),
    'inverted':            ('Les cas favorables vont en haut, tous les cas possibles en bas.',
                            'Favourable outcomes go on top, all possible outcomes below.'),
    'complement':          ('Vérifie si on te demande ce qui arrive ou ce qui n’arrive pas.',
                            'Check whether the question asks what happens or what does not.'),
    'wrong_time':          ('La petite aiguille donne l’heure, la grande donne les minutes (chaque chiffre = 5 min).',
                            'The short hand gives the hour, the long hand the minutes (each number = 5 min).'),
    'decimal_shift':       ('Aligne les virgules avant de calculer.',
                            'Line up the decimal points before calculating.'),
}

# Codes that carry no information about the mistake: never shown as "the" mistake.
_UNINFORMATIVE = {'', 'distractor'}


def _label(slug, lang):
    meta = topic_meta().get(slug, {})
    if meta:
        return meta['name_fr'] if lang == 'fr' else meta['name_en']
    from .models import Skill
    row = Skill.objects.filter(slug=slug).values('name_en', 'name_fr').first()
    if not row:
        return None
    return (row['name_fr'] or row['name_en']) if lang == 'fr' else row['name_en']


def skill_summaries(user, lang='fr', error_label=None, limit=None, subject=None):
    """List of per-skill dicts, the ones that need help first."""
    from .taxonomy import subject_of
    rows = (ProblemInteraction.objects.filter(user=user)
            .order_by('-created_at')
            .values_list('topic', 'is_correct', 'error_type', 'created_at'))
    by_topic = {}
    for topic, ok, err, at in rows.iterator():
        if subject and subject_of(topic) != subject:
            continue
        d = by_topic.setdefault(topic, {'answers': [], 'errors': [], 'last': at})
        if len(d['answers']) < 50:
            d['answers'].append(ok)
        if not ok and err not in _UNINFORMATIVE and len(d['errors']) < 20:
            d['errors'].append(err)

    out = []
    for slug, d in by_topic.items():
        label = _label(slug, lang)
        if label is None:          # skill no longer offered (or hidden): don't show a raw code
            continue
        recent = d['answers'][:RECENT]
        n_all = len(d['answers'])
        right = sum(recent)
        if n_all < MIN_ANSWERS:
            status = 'new'
        elif len(recent) >= RECENT and right >= MASTERED_AT:
            status = 'mastered'
        else:
            status = 'learning'
        mistake = None
        if d['errors'] and status != 'mastered':
            code, count = Counter(d['errors']).most_common(1)[0]
            if count >= 2:          # once is a slip, twice is a pattern
                tip = TIPS.get(code)
                mistake = {
                    'code': code,
                    'count': count,
                    'label': error_label(code, lang) if error_label else code,
                    'tip': (tip[0] if lang == 'fr' else tip[1]) if tip else '',
                }
        out.append({
            'slug': slug,
            'subject': subject_of(slug),
            'label': label,
            'icon': topic_meta().get(slug, {}).get('group_icon', '🧩'),
            'answers': n_all,
            'recent': list(reversed(recent)),
            'recent_right': right,
            'recent_total': len(recent),
            'status': status,
            'mistake': mistake,
            'last': d['last'],
        })
    order = {'learning': 0, 'new': 1, 'mastered': 2}
    out.sort(key=lambda s: (order[s['status']], s['mistake'] is None, s['recent_right'] / max(1, s['recent_total']),
                            -s['last'].timestamp()))
    return out[:limit] if limit else out
