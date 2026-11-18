import random
from .base import _tagged_shuffle_mc
from .scenarios import fmt_n

# ── Pythagorean triples ───────────────────────────────────────────────────────

_PYTH_TRIPLES = [(3, 4, 5), (5, 12, 13), (8, 15, 17)]

# ── area generator ────────────────────────────────────────────────────────────

def _cm(n, unit='cm'):
    """« 1 250 cm² » — French digit grouping (narrow no-break space) and a unit."""
    return f'{fmt_n(n)} {unit}'


def _cm_en(n, unit='cm'):
    return f'{n} {unit}'


def _mc_measure(result, unit, tagged):
    """MC on a measure with a unit: every label carries the same unit (no give-away),
    distractors are deduplicated by value and never equal to the answer."""
    seen, pool = {result}, []
    for value, err, fb_en, fb_fr in tagged:
        if value is None or value <= 0 or value in seen:
            continue
        seen.add(value)
        pool.append(((_cm(value, unit), _cm_en(value, unit)), err, fb_en, fb_fr))
    return _tagged_shuffle_mc((_cm(result, unit), _cm_en(result, unit)), pool[:4])


_FB_CALC = ('Check your calculation.', 'Vérifie ton calcul.')


def geometry_area_gen(level='medium'):
    """Area of a rectangle, a square or a right triangle, in cm² (primary program: no circle / no π)."""
    shape = random.choice(['rectangle', 'square', 'right_triangle'])

    if shape == 'rectangle':
        lo, hi = {'easy': (2, 10), 'medium': (3, 20)}.get(level, (5, 40))
        w, h = random.randint(lo, hi), random.randint(lo, hi)
        while w == h:
            h = random.randint(lo, hi)
        w, h = max(w, h), min(w, h)          # longueur ≥ largeur
        result = w * h
        tagged = [
            (2 * (w + h), 'wrong_formula',
             'That is the perimeter (the distance around). The area counts the squares inside: length × width.',
             'Ça, c’est le périmètre (le tour). L’aire compte les carrés à l’intérieur : longueur × largeur.'),
            (w + h, 'added_instead', 'You added the two measures. For the area, multiply them.',
             'Tu as additionné les deux mesures. Pour l’aire, on les multiplie.'),
            (w * (h + 1), 'off_by_one', *_FB_CALC),
            ((w - 1) * h, 'off_by_one', *_FB_CALC),
            (w * h + 10, 'calc_error', *_FB_CALC),
            (w * w, 'wrong_side', 'You multiplied the length by itself. Use the length and the width.',
             'Tu as multiplié la longueur par elle-même. Utilise la longueur et la largeur.'),
        ]
        prompt_fr = f'Trouve l’aire d’un rectangle de {w} cm de longueur et de {h} cm de largeur.'
        prompt_en = f'Find the area of a rectangle {w} cm long and {h} cm wide.'
        hint_fr, hint_en = 'Aire d’un rectangle = longueur × largeur', 'Area of a rectangle = length × width'
        expl_fr = (f'Étape 1 : Aire d’un rectangle = longueur × largeur.\n'
                   f'Étape 2 : {w} × {h} = {fmt_n(result)}\n'
                   f'Réponse : Aire = {_cm(result, "cm²")}')
        expl_en = (f'Step 1: Area of a rectangle = length × width.\n'
                   f'Step 2: {w} × {h} = {result}\n'
                   f'Answer: Area = {result} cm²')
        shape_data = [{'type': 'rectangle', 'width': w, 'height': h,
                       'labels': {'w': f'{w} cm', 'h': f'{h} cm', 'inner': 'A = ?'}}]

    elif shape == 'square':
        lo, hi = {'easy': (2, 10), 'medium': (3, 20)}.get(level, (5, 40))
        s = random.randint(lo, hi)
        result = s * s
        tagged = [
            (4 * s, 'wrong_formula',
             'That is the perimeter (4 sides). The area is side × side.',
             'Ça, c’est le périmètre (4 côtés). L’aire, c’est côté × côté.'),
            (2 * s, 'doubled', 'You doubled the side. For the area, multiply the side by itself.',
             'Tu as doublé le côté. Pour l’aire, multiplie le côté par lui-même.'),
            (s * (s + 1), 'off_by_one', *_FB_CALC),
            ((s + 1) ** 2, 'off_by_one', *_FB_CALC),
            ((s - 1) ** 2, 'off_by_one', *_FB_CALC),
            (s * s + 10, 'calc_error', *_FB_CALC),
        ]
        prompt_fr = f'Trouve l’aire d’un carré de {s} cm de côté.'
        prompt_en = f'Find the area of a square with {s} cm sides.'
        hint_fr, hint_en = 'Aire d’un carré = côté × côté', 'Area of a square = side × side'
        expl_fr = (f'Étape 1 : Aire d’un carré = côté × côté.\n'
                   f'Étape 2 : {s} × {s} = {fmt_n(result)}\n'
                   f'Réponse : Aire = {_cm(result, "cm²")}')
        expl_en = (f'Step 1: Area of a square = side × side.\n'
                   f'Step 2: {s} × {s} = {result}\n'
                   f'Answer: Area = {result} cm²')
        shape_data = [{'type': 'square', 'side': s,
                       'labels': {'w': f'{s} cm', 'h': f'{s} cm', 'inner': 'A = ?'}}]

    else:  # right triangle: the two sides of the right angle are base and height
        t = random.choice(_PYTH_TRIPLES)
        k = random.choice([1, 2, 3]) if level != 'easy' else 1
        a, b, c = t[0] * k, t[1] * k, t[2] * k
        result = a * b // 2                   # a × b is always even for these triples
        tagged = [
            (a * b, 'forgot_half',
             'That is the area of the whole rectangle. The triangle is half of it: divide by 2.',
             'C’est l’aire du rectangle complet. Le triangle en est la moitié : divise par 2.'),
            (a + b + c, 'wrong_formula', 'That is the perimeter (the sum of the 3 sides).',
             'Ça, c’est le périmètre (la somme des 3 côtés).'),
            (a * c // 2 if (a * c) % 2 == 0 else None, 'used_long_side',
             'Use the two sides of the right angle, not the longest side.',
             'Utilise les deux côtés de l’angle droit, pas le plus long côté.'),
            (b * c // 2 if (b * c) % 2 == 0 else None, 'used_long_side',
             'Use the two sides of the right angle, not the longest side.',
             'Utilise les deux côtés de l’angle droit, pas le plus long côté.'),
            (result + 1, 'off_by_one', *_FB_CALC),
            (result - 1, 'off_by_one', *_FB_CALC),
            (result * 3 // 2 if result % 2 == 0 else result + 2, 'calc_error', *_FB_CALC),
        ]
        prompt_fr = (f'Trouve l’aire d’un triangle rectangle dont les côtés de l’angle droit mesurent '
                     f'{a} cm et {b} cm.')
        prompt_en = (f'Find the area of a right triangle whose two sides forming the right angle measure '
                     f'{a} cm and {b} cm.')
        hint_fr = 'Aire d’un triangle = base × hauteur ÷ 2'
        hint_en = 'Area of a triangle = base × height ÷ 2'
        expl_fr = (f'Étape 1 : Aire d’un triangle = base × hauteur ÷ 2 ; ici, la base et la hauteur sont '
                   f'les côtés de l’angle droit.\n'
                   f'Étape 2 : Multiplie : {a} × {b} = {fmt_n(a * b)}\n'
                   f'Étape 3 : Divise par 2 : {fmt_n(a * b)} ÷ 2 = {fmt_n(result)}\n'
                   f'Réponse : Aire = {_cm(result, "cm²")}')
        expl_en = (f'Step 1: Area of a triangle = base × height ÷ 2; here the base and the height are '
                   f'the two sides of the right angle.\n'
                   f'Step 2: Multiply: {a} × {b} = {a * b}\n'
                   f'Step 3: Divide by 2: {a * b} ÷ 2 = {result}\n'
                   f'Answer: Area = {result} cm²')
        shape_data = [{'type': 'right_triangle', 'a': a, 'b': b,
                       'labels': {'a': f'{a} cm', 'b': f'{b} cm', 'c': f'{c} cm', 'inner': 'A = ?'}}]

    unit = 'cm²'
    return {
        'q_type':         'multiple_choice',
        'prompt_en':      prompt_en,
        'prompt_fr':      prompt_fr,
        'hint_en':        hint_en,
        'hint_fr':        hint_fr,
        'shape_data':     shape_data,
        'choices':        _mc_measure(result, unit, tagged),
        'correct_answers': list(dict.fromkeys([_cm(result, unit), _cm_en(result, unit), str(result)])),
        'time_limit':     60,
        'points':         3,
        'explanation_en': expl_en,
        'explanation_fr': expl_fr,
    }


# ── perimeter generator ───────────────────────────────────────────────────────

def geometry_perimeter_gen(level='medium'):
    """Perimeter of a rectangle, a square or an equilateral triangle, in cm (no circle / no π)."""
    shape = random.choice(['rectangle', 'square', 'equilateral_triangle'])
    lo, hi = {'easy': (2, 12), 'medium': (3, 25)}.get(level, (5, 60))

    if shape == 'rectangle':
        w, h = random.randint(lo, hi), random.randint(lo, hi)
        while w == h:
            h = random.randint(lo, hi)
        w, h = max(w, h), min(w, h)
        result = 2 * (w + h)
        tagged = [
            (w * h, 'wrong_formula', 'That is the area. The perimeter is the distance around: add the 4 sides.',
             'Ça, c’est l’aire. Le périmètre est le tour : additionne les 4 côtés.'),
            (w + h, 'half_perimeter', 'You counted only 2 sides. A rectangle has 4.',
             'Tu n’as compté que 2 côtés. Un rectangle en a 4.'),
            (2 * w + h, 'missing_side', 'You forgot one side.', 'Tu as oublié un côté.'),
            (w + 2 * h, 'missing_side', 'You forgot one side.', 'Tu as oublié un côté.'),
            (result + 2, 'calc_error', *_FB_CALC),
            (4 * w, 'wrong_side', 'A rectangle has 2 lengths and 2 widths.', 'Un rectangle a 2 longueurs et 2 largeurs.'),
        ]
        prompt_fr = f'Trouve le périmètre d’un rectangle de {w} cm de longueur et de {h} cm de largeur.'
        prompt_en = f'Find the perimeter of a rectangle {w} cm long and {h} cm wide.'
        hint_fr = 'Périmètre d’un rectangle = 2 × (longueur + largeur)'
        hint_en = 'Perimeter of a rectangle = 2 × (length + width)'
        expl_fr = (f'Étape 1 : Périmètre d’un rectangle = 2 × (longueur + largeur).\n'
                   f'Étape 2 : Additionne : {w} + {h} = {w + h}\n'
                   f'Étape 3 : Multiplie par 2 : 2 × {w + h} = {result}\n'
                   f'Réponse : Périmètre = {result} cm')
        expl_en = (f'Step 1: Perimeter of a rectangle = 2 × (length + width).\n'
                   f'Step 2: Add: {w} + {h} = {w + h}\n'
                   f'Step 3: Multiply by 2: 2 × {w + h} = {result}\n'
                   f'Answer: Perimeter = {result} cm')
        shape_data = [{'type': 'rectangle', 'width': w, 'height': h,
                       'labels': {'w': f'{w} cm', 'h': f'{h} cm', 'inner': 'P = ?'}}]

    elif shape == 'square':
        s = random.randint(lo, hi)
        result = 4 * s
        tagged = [
            (s * s, 'wrong_formula', 'That is the area. The perimeter is the distance around: add the 4 sides.',
             'Ça, c’est l’aire. Le périmètre est le tour : additionne les 4 côtés.'),
            (2 * s, 'half_perimeter', 'You counted only 2 sides. A square has 4.', 'Tu n’as compté que 2 côtés. Un carré en a 4.'),
            (3 * s, 'missing_side', 'You forgot one side.', 'Tu as oublié un côté.'),
            (s + 4, 'added_instead', 'Multiply the side by 4 (4 equal sides), do not add 4.',
             'Multiplie le côté par 4 (4 côtés égaux), n’ajoute pas 4.'),
            (5 * s, 'calc_error', *_FB_CALC),
            (result + 1, 'calc_error', *_FB_CALC),
        ]
        prompt_fr = f'Trouve le périmètre d’un carré de {s} cm de côté.'
        prompt_en = f'Find the perimeter of a square with {s} cm sides.'
        hint_fr, hint_en = 'Périmètre d’un carré = 4 × côté', 'Perimeter of a square = 4 × side'
        expl_fr = (f'Étape 1 : Un carré a 4 côtés égaux : périmètre = 4 × côté.\n'
                   f'Étape 2 : 4 × {s} = {result}\n'
                   f'Réponse : Périmètre = {result} cm')
        expl_en = (f'Step 1: A square has 4 equal sides: perimeter = 4 × side.\n'
                   f'Step 2: 4 × {s} = {result}\n'
                   f'Answer: Perimeter = {result} cm')
        shape_data = [{'type': 'square', 'side': s,
                       'labels': {'w': f'{s} cm', 'h': f'{s} cm', 'inner': 'P = ?'}}]

    else:  # equilateral triangle
        s = random.randint(lo, hi)
        result = 3 * s
        tagged = [
            (s * s, 'wrong_formula', 'You multiplied the side by itself. The perimeter is the sum of the 3 sides.',
             'Tu as multiplié le côté par lui-même. Le périmètre est la somme des 3 côtés.'),
            (2 * s, 'missing_side', 'You forgot one side: a triangle has 3.', 'Tu as oublié un côté : un triangle en a 3.'),
            (4 * s, 'wrong_count', 'A triangle has 3 sides, not 4.', 'Un triangle a 3 côtés, pas 4.'),
            (s + 3, 'added_instead', 'Multiply the side by 3 (3 equal sides), do not add 3.',
             'Multiplie le côté par 3 (3 côtés égaux), n’ajoute pas 3.'),
            (result + 1, 'calc_error', *_FB_CALC),
            (result - 1, 'calc_error', *_FB_CALC),
        ]
        prompt_fr = f'Trouve le périmètre d’un triangle équilatéral de {s} cm de côté.'
        prompt_en = f'Find the perimeter of an equilateral triangle with {s} cm sides.'
        hint_fr = 'Un triangle équilatéral a 3 côtés égaux. Périmètre = 3 × côté'
        hint_en = 'An equilateral triangle has 3 equal sides. Perimeter = 3 × side'
        expl_fr = (f'Étape 1 : Un triangle équilatéral a 3 côtés égaux de {s} cm.\n'
                   f'Étape 2 : {s} + {s} + {s} = 3 × {s} = {result}\n'
                   f'Réponse : Périmètre = {result} cm')
        expl_en = (f'Step 1: An equilateral triangle has 3 equal sides of {s} cm.\n'
                   f'Step 2: {s} + {s} + {s} = 3 × {s} = {result}\n'
                   f'Answer: Perimeter = {result} cm')
        shape_data = [{'type': 'equilateral_triangle', 'side': s,
                       'labels': {'side': f'{s} cm', 'inner': 'P = ?'}}]

    return {
        'q_type':         'multiple_choice',
        'prompt_en':      prompt_en,
        'prompt_fr':      prompt_fr,
        'hint_en':        hint_en,
        'hint_fr':        hint_fr,
        'shape_data':     shape_data,
        'choices':        _mc_measure(result, 'cm', tagged),
        'correct_answers': list(dict.fromkeys([_cm(result), _cm_en(result), str(result)])),
        'time_limit':     60,
        'points':         3,
        'explanation_en': expl_en,
        'explanation_fr': expl_fr,
    }


# Grade-3 geometry generators

def identify_angle_gen(level="medium"):
    # Every non-right angle stays at least 15° away from 90°: at phone size, 85° or 95°
    # cannot be told from a right angle by eye. Hard = the closest ones (60–75°, 105–120°).
    angle_types = {
        "easy": [("acute", (20, 70)), ("right", None), ("obtuse", (110, 160))],
        "medium": [("acute", (15, 75)), ("right", None), ("obtuse", (105, 165))],
        "hard": [("acute", (60, 75)), ("obtuse", (105, 120))],
    }
    choices_for_level = angle_types.get(level, angle_types["medium"])
    angle_type, deg_range = random.choice(choices_for_level)
    degrees = 90 if deg_range is None else random.randint(*deg_range)
    names = {"acute": ("aigu", "acute"), "right": ("droit", "right"),
             "obtuse": ("obtus", "obtuse"), "straight": ("plat", "straight")}
    correct = names[angle_type]
    distractors = [(names[t], "wrong_angle_type",
                    "Compare it with a right angle (the corner of a sheet of paper).",
                    "Compare-le à un angle droit (le coin d’une feuille).")
                   for t in ("acute", "right", "obtuse") if t != angle_type]
    distractors.append((names["straight"], "wrong_angle_type",
                        "A straight angle measures 180°: its two sides form a straight line.",
                        "Un angle plat mesure 180° : ses deux côtés forment une ligne droite."))
    mc = _tagged_shuffle_mc(correct, distractors)
    expl = {"acute": ("Il est plus fermé que le coin d’une feuille. Un angle aigu mesure plus de 0° et moins de 90°.",
                      "It is narrower than the corner of a sheet of paper. An acute angle is greater than 0° and less than 90°."),
            "right": ("Il a l’ouverture exacte du coin d’une feuille. Un angle droit mesure exactement 90°.",
                      "It opens exactly like the corner of a sheet of paper. A right angle measures exactly 90°."),
            "obtuse": ("Il est plus ouvert que le coin d’une feuille. Un angle obtus mesure plus de 90° et moins de 180°.",
                       "It is wider than the corner of a sheet of paper. An obtuse angle is greater than 90° and less than 180°.")}[angle_type]
    return {
        "q_type": "multiple_choice",
        "prompt_fr": "Quel type d’angle vois-tu ?",
        "prompt_en": "What type of angle is this?",
        "hint_fr": "Droit = 90° (coin parfait). Aigu : moins de 90°. Obtus : entre 90° et 180°. Plat = 180° (une ligne droite).",
        "hint_en": "Right = 90° (a perfect corner). Acute: less than 90°. Obtuse: between 90° and 180°. Straight = 180° (a straight line).",
        "shape_data": [{"type": "angle", "degrees": degrees}],
        "show_illustration": True,
        "choices": mc,
        "correct_answers": list(correct),
        "time_limit": 25, "points": 1,
        "explanation_fr": f"Cet angle mesure {degrees}°.\n{expl[0]}\nC’est un angle {correct[0]}.",
        "explanation_en": f"This angle measures {degrees}°.\n{expl[1]}\nIt is {_a_en(correct[1])} angle.",
    }


# Line relations — mutually exclusive labels: perpendicular lines are also
# intersecting, so the third relation is « sécantes non perpendiculaires ».
LINE_LABELS = {
    'parallel': ('parallèles', 'parallel'),
    'perpendicular': ('perpendiculaires', 'perpendicular'),
    'intersecting': ('sécantes non perpendiculaires', 'intersecting, not perpendicular'),
}


def parallel_perpendicular_gen(level='medium'):
    """QCM + SVG — identify whether lines are parallel, perpendicular or intersecting (not at a right angle)."""
    relations = ['parallel', 'perpendicular', 'intersecting']
    relation = random.choice(['parallel', 'perpendicular'] if level == 'easy' else relations)
    correct = LINE_LABELS[relation]
    distractors = [
        (LINE_LABELS[r], 'wrong_relation',
         'Parallel: they never meet. Perpendicular: they cross at a right angle. '
         'Intersecting, not perpendicular: they cross without a right angle.',
         'Parallèles : elles ne se croisent jamais. Perpendiculaires : elles se croisent à angle droit. '
         'Sécantes non perpendiculaires : elles se croisent sans angle droit.')
        for r in relations if r != relation
    ]
    distractors.append((('courbes', 'curved'), 'irrelevant_property',
                        'These are straight lines.', 'Ce sont des droites, pas des courbes.'))
    choices = _tagged_shuffle_mc(correct, distractors)
    expl_fr = {'parallel': 'Elles ne se croisent jamais et gardent le même écart : elles sont parallèles.',
               'perpendicular': 'Elles se croisent en formant un angle droit (90°) : elles sont perpendiculaires.',
               'intersecting': 'Elles se croisent en un point, sans angle droit : elles sont sécantes non perpendiculaires.'}[relation]
    expl_en = {'parallel': 'They never meet and stay the same distance apart: they are parallel.',
               'perpendicular': 'They cross forming a right angle (90°): they are perpendicular.',
               'intersecting': 'They cross at one point, without a right angle: they are intersecting, not perpendicular.'}[relation]
    # Varied drawing, with NO right-angle square and NO parallel marks (they gave the
    # answer away): the child judges by eye. Non-right crossings stay ≥ 30° away from 90°.
    from .g4_geometry import _line_pair_canvas
    if relation == 'parallel':
        theta = random.choice([0, 90]) if level == 'easy' and random.random() < 0.4 else random.choice([1, -1]) * random.randint(15, 70)
        gap = random.randint(24, 40)
    elif relation == 'perpendicular':
        theta = random.choice([0, 0, 30, -30, 45, -45]) if level == 'easy' else random.choice([1, -1]) * random.randint(10, 80)
        gap = 0
    else:
        theta = random.choice([1, -1]) * random.randint(0, 60)
        gap = random.choice([1, -1]) * random.randint(30, 60)          # angle between the lines
    shape = _line_pair_canvas(relation, theta, gap, mark_right=False)
    if relation == 'intersecting':
        expl_fr = (f'Elles se croisent en un point en formant un angle de {abs(gap)}°, plus fermé qu’un coin de feuille.\n'
                   'Il n’y a pas d’angle droit : elles sont sécantes non perpendiculaires.')
        expl_en = (f'They cross at one point, forming a {abs(gap)}° angle, narrower than the corner of a sheet.\n'
                   'There is no right angle: they are intersecting, not perpendicular.')
    return {
        'q_type': 'multiple_choice',
        'prompt_fr': 'Ces deux droites sont-elles parallèles, perpendiculaires ou sécantes non perpendiculaires ?',
        'prompt_en': 'Are these two lines parallel, perpendicular, or intersecting but not perpendicular?',
        'hint_fr': 'Imagine les droites prolongées : se croisent-elles ? Si oui, compare l’angle avec le coin d’une feuille. '
                   'Des droites perpendiculaires sont aussi sécantes : choisis la réponse la plus précise.',
        'hint_en': 'Imagine the lines extended: do they cross? If they do, compare the angle with the corner of a sheet of paper. '
                   'Perpendicular lines also intersect: choose the most precise answer.',
        'shape_data': [shape],
        'show_illustration': True,
        'choices': choices,
        'correct_answers': list(correct),
        'time_limit': 25, 'points': 1,
        'explanation_fr': expl_fr,
        'explanation_en': expl_en,
    }


POLYGON_NAMES = {3: ('triangle', 'triangle'), 4: ('quadrilatère', 'quadrilateral'),
                 5: ('pentagone', 'pentagon'), 6: ('hexagone', 'hexagon'),
                 7: ('heptagone', 'heptagon'), 8: ('octogone', 'octagon')}


def _a_en(word):
    """English indefinite article: « an octagon », « a hexagon »."""
    return ('an ' if word[0] in 'aeiou' else 'a ') + word


def _count_steps(n):
    return ', '.join(str(k) for k in range(1, n + 1))


def name_polygon_gen(level='medium'):
    """QCM + SVG — see a regular polygon, choose its name."""
    mapping = {'easy': [3, 4], 'medium': [3, 4, 5, 6], 'hard': [5, 6, 7, 8]}
    sides = random.choice(mapping.get(level, [3, 4, 5, 6]))
    correct = POLYGON_NAMES[sides]
    distract_sides = [s for s in POLYGON_NAMES if s != sides]
    random.shuffle(distract_sides)
    distractors = [
        (POLYGON_NAMES[s], 'wrong_name',
         f'Count the sides: this shape has {sides}.',
         f'Compte les côtés : cette figure en a {sides}.')
        for s in distract_sides[:4]
    ]
    choices = _tagged_shuffle_mc(correct, distractors)
    return {
        'q_type': 'multiple_choice',
        'prompt_fr': 'Comment s’appelle cette figure ?',
        'prompt_en': 'What is this shape called?',
        'hint_fr': 'Compte le nombre de côtés.',
        'hint_en': 'Count the number of sides.',
        'shape_data': [{'type': 'polygon', 'sides': sides}],
        'show_illustration': True,
        'choices': choices,
        'correct_answers': list(correct),
        'time_limit': 25, 'points': 1,
        'explanation_fr': f'Cette figure a {sides} côtés, donc c’est un {correct[0]}.',
        'explanation_en': f'This shape has {sides} sides, so it is {_a_en(correct[1])}.',
    }


def count_sides_gen(level='medium'):
    """Typed + SVG — count the number of sides of a polygon."""
    # Monotonic difficulty: more sides to count at each level.
    mapping = {'easy': [3, 4], 'medium': [5, 6], 'hard': [7, 8]}
    sides = random.choice(mapping.get(level, [5, 6]))
    name_fr, name_en = POLYGON_NAMES[sides]
    return {
        'q_type': 'text_input',
        'answer_type': 'integer',
        'prompt_fr': 'Combien de côtés a cette figure ?',
        'prompt_en': 'How many sides does this shape have?',
        'hint_fr': 'Compte chaque segment du contour une seule fois.',
        'hint_en': 'Count each edge of the outline once.',
        'shape_data': [{'type': 'polygon', 'sides': sides}],
        'show_illustration': True,
        'choices': [],
        'correct_answers': [str(sides)],
        'time_limit': 20, 'points': 1,
        'explanation_fr': (f'Je compte les segments du contour : {_count_steps(sides)}. '
                           f'Cette figure a {sides} côtés : c’est un {name_fr}.'),
        'explanation_en': (f'Count the segments of the outline: {_count_steps(sides)}. '
                           f'This shape has {sides} sides: it is {_a_en(name_en)}.'),
    }


# ─────────────────────────────────────────────────────────────────────────────
# identify_solid_gen  (content2.md Thème 3, section 17)
# ─────────────────────────────────────────────────────────────────────────────

_SOLIDS_FR = {
    'Cône':                      ('1 base circulaire, 1 sommet, 0 arête droite', 'cone'),
    'Cube':                      ('6 faces carrées, 8 sommets, 12 arêtes',        'cube'),
    'Cylindre':                  ('2 bases circulaires, 0 sommet, 0 arête droite', 'cylinder'),
    'Sphère':                    ('0 face plate, 0 arête, 0 sommet',               'sphere'),
    'Prisme à base triangulaire':('5 faces, 6 sommets, 9 arêtes',                 'triangular prism'),
    'Pyramide à base carrée':    ('5 faces, 5 sommets, 8 arêtes',                 'square pyramid'),
}

_SOLIDS_EN = {
    'Cône':                       'Cone',
    'Cube':                       'Cube',
    'Cylindre':                   'Cylinder',
    'Sphère':                     'Sphere',
    'Prisme à base triangulaire': 'Triangular Prism',
    'Pyramide à base carrée':     'Square Pyramid',
}

# English descriptions (plural after 0 and after numbers above 1)
_SOLIDS_DESC_EN = {
    'Cône':                       '1 circular base, 1 vertex, 0 straight edges',
    'Cube':                       '6 square faces, 8 vertices, 12 edges',
    'Cylindre':                   '2 circular bases, 0 vertices, 0 straight edges',
    'Sphère':                     '0 flat faces, 0 edges, 0 vertices',
    'Prisme à base triangulaire': '5 faces, 6 vertices, 9 edges',
    'Pyramide à base carrée':     '5 faces, 5 vertices, 8 edges',
}

# Why each description fits: (fr, en)
_SOLIDS_WHY = {
    'Cône':      ('le cône a une seule base ronde et une pointe (1 sommet)',
                  'the cone has one round base and a tip (1 vertex)'),
    'Cube':      ('le cube a 6 faces carrées', 'the cube has 6 square faces'),
    'Cylindre':  ('le cylindre a 2 bases rondes et aucun sommet', 'the cylinder has 2 round bases and no vertex'),
    'Sphère':    ('la sphère est toute ronde : aucune face plate, aucune arête, aucun sommet',
                  'the sphere is completely round: no flat face, no edge, no vertex'),
    'Prisme à base triangulaire': ('le prisme à base triangulaire a 2 triangles et 3 rectangles : 5 faces et 6 sommets',
                                   'the triangular prism has 2 triangles and 3 rectangles: 5 faces and 6 vertices'),
    'Pyramide à base carrée': ('la pyramide à base carrée a 1 carré et 4 triangles : 5 faces et 5 sommets',
                               'the square pyramid has 1 square and 4 triangles: 5 faces and 5 vertices'),
}


def identify_solid_gen(level='easy'):
    """mix_match — match solid name to its face/vertex/edge description."""
    if level == 'easy':
        pool = ['Cube', 'Cône', 'Sphère']
    elif level == 'medium':
        pool = ['Cube', 'Cône', 'Cylindre', 'Pyramide à base carrée']
    else:
        pool = list(_SOLIDS_FR.keys())

    count = 3 if level == 'easy' else 4
    chosen = random.sample(pool, min(count, len(pool)))

    pairs = []
    for name_fr in chosen:
        desc_fr, _ = _SOLIDS_FR[name_fr]
        pairs.append({'left': name_fr, 'left_en': _SOLIDS_EN.get(name_fr, name_fr),
                      'right': desc_fr, 'right_en': _SOLIDS_DESC_EN[name_fr]})

    return {
        'q_type':          'mix_match',
        'prompt_fr':       'Associe chaque solide à sa description (faces, sommets, arêtes).',
        'prompt_en':       'Match each solid to its description (faces, vertices, edges).',
        'hint_fr':         'Imagine chaque solide : a-t-il des surfaces courbes ? Compte ses faces plates, puis ses sommets (les pointes).',
        'hint_en':         'Picture each solid: does it have curved surfaces? Count its flat faces, then its vertices (the corners and tips).',
        'show_illustration': False,
        'shape_data':      [],
        'choices':         [],
        'pairs':           pairs,
        'explanation_en':  '\n'.join(f'{_SOLIDS_EN[n]} → {_SOLIDS_DESC_EN[n]}: {_SOLIDS_WHY[n][1]}.' for n in chosen),
        'explanation_fr':  '\n'.join(f'{n} → {_SOLIDS_FR[n][0]} : {_SOLIDS_WHY[n][0]}.' for n in chosen),
        'correct_answers': [p['right'] for p in pairs],
    }


# ─────────────────────────────────────────────────────────────────────────────
# perimeter_labeled_gen  (content2.md Thème 3, section 15)
# ─────────────────────────────────────────────────────────────────────────────

_PERIM_HINTS = {
    'rectangle': ('Un rectangle a 4 côtés et ses côtés opposés ont la même longueur. Additionne les 4 côtés.',
                  'A rectangle has 4 sides and its opposite sides are the same length. Add all 4 sides.'),
    'square': ('Un carré a 4 côtés de même longueur. Additionne les 4 côtés.',
               'A square has 4 sides of the same length. Add all 4 sides.'),
    'equilateral': ('Un triangle équilatéral a 3 côtés de même longueur. Additionne les 3 côtés.',
                    'An equilateral triangle has 3 sides of the same length. Add all 3 sides.'),
    'isosceles': ('Ce triangle a 3 côtés, dont 2 de même longueur. Additionne les 3 côtés.',
                  'This triangle has 3 sides, 2 of them the same length. Add all 3 sides.'),
}


def perimeter_labeled_gen(level='easy'):
    """
    Typed input + SVG — add labeled sides, compute perimeter.
    Shapes: rectangle, square, equilateral triangle, or isosceles triangle.
    easy   → small sides ≤ 10 cm, rectangle or square
    medium → sides ≤ 20 cm, any shape
    hard   → sides ≤ 50 cm, any shape; may mix units (dm)
    """
    unit = 'cm'
    if level == 'easy':
        shape_type = random.choice(['rectangle', 'square'])
        if shape_type == 'square':
            s = random.randint(2, 10)
            sides = [s, s, s, s]
            svg = [{'type': 'labeled_rect', 'w_val': s, 'h_val': s, 'unit': unit}]
            perimeter = 4 * s
        else:
            w = random.randint(2, 10)
            h = random.randint(2, 10)
            while h == w or max(w, h) > 3 * min(w, h):   # no thin "stick" rectangle
                h = random.randint(2, 10)
            sides = [w, h, w, h]
            svg = [{'type': 'labeled_rect', 'w_val': w, 'h_val': h, 'unit': unit}]
            perimeter = 2 * (w + h)
    elif level == 'medium':
        shape_type = random.choice(['rectangle', 'square', 'equilateral', 'isosceles'])
        if shape_type == 'square':
            s = random.randint(3, 20)
            sides = [s, s, s, s]
            svg = [{'type': 'labeled_rect', 'w_val': s, 'h_val': s, 'unit': unit}]
            perimeter = 4 * s
        elif shape_type == 'rectangle':
            w = random.randint(3, 20)
            h = random.randint(3, 20)
            while h == w or max(w, h) > 3 * min(w, h):   # no thin "stick" rectangle
                h = random.randint(3, 20)
            sides = [w, h, w, h]
            svg = [{'type': 'labeled_rect', 'w_val': w, 'h_val': h, 'unit': unit}]
            perimeter = 2 * (w + h)
        elif shape_type == 'equilateral':
            s = random.randint(3, 20)
            sides = [s, s, s]
            svg = [{'type': 'labeled_triangle', 'sides': sides, 'unit': unit}]
            perimeter = 3 * s
        else:  # isosceles
            base = random.randint(3, 20)
            leg  = random.randint(3, 20)
            while leg == base or not 0.5 * leg <= base <= 1.5 * leg:   # possible, and not a needle when drawn to scale
                leg = random.randint(3, 20)
            sides = [leg, base, leg]
            svg = [{'type': 'labeled_triangle', 'sides': sides, 'unit': unit}]
            perimeter = 2 * leg + base
    else:
        shape_type = random.choice(['rectangle', 'equilateral', 'isosceles', 'pentagon'])
        if shape_type == 'pentagon':
            sides = [random.randint(4, 15) for _ in range(5)]
            # For pentagon, use the text-based description (no SVG shape type yet)
            sides_str = ' + '.join(str(s) for s in sides)
            perimeter = sum(sides)
            return {
                'q_type':          'text_input',
                'prompt_fr':       f"Un pentagone a des côtés de {', '.join(str(s) for s in sides)} cm. Quel est son périmètre ?",
                'prompt_en':       f"A pentagon has sides of {', '.join(str(s) for s in sides)} cm. What is its perimeter?",
                'hint_fr':         'Le périmètre = somme de tous les côtés.',
                'hint_en':         'Perimeter = sum of all sides.',
                'show_illustration': False,
                'shape_data':      [],
                'choices':         [],
                'pairs':           [],
                'explanation_en': (
                    f'Step 1: A pentagon has 5 sides: {", ".join(str(s) for s in sides)} cm.\n'
                    f'Step 2: Add all 5 sides: {" + ".join(str(s) for s in sides)} = {perimeter}.\n'
                    f'Answer: perimeter = {perimeter} cm'
                ),
                'explanation_fr': (
                    f'Étape 1 : Un pentagone a 5 côtés : {", ".join(str(s) for s in sides)} cm.\n'
                    f'Étape 2 : Additionne les 5 côtés : {" + ".join(str(s) for s in sides)} = {perimeter}.\n'
                    f'Réponse : périmètre = {perimeter} cm'
                ),
                'correct_answers': [str(perimeter), f'{perimeter} cm'],
            }
        elif shape_type == 'rectangle':
            w = random.randint(5, 50)
            h = random.randint(5, 50)
            while h == w or max(w, h) > 3 * min(w, h):   # no thin "stick" rectangle
                h = random.randint(5, 50)
            sides = [w, h, w, h]
            svg = [{'type': 'labeled_rect', 'w_val': w, 'h_val': h, 'unit': unit}]
            perimeter = 2 * (w + h)
        elif shape_type == 'equilateral':
            s = random.randint(5, 50)
            sides = [s, s, s]
            svg = [{'type': 'labeled_triangle', 'sides': sides, 'unit': unit}]
            perimeter = 3 * s
        else:  # isosceles
            base = random.randint(5, 50)
            leg  = random.randint(5, 50)
            while leg == base or not 0.5 * leg <= base <= 1.5 * leg:   # possible, and not a needle when drawn to scale
                leg = random.randint(5, 50)
            sides = [leg, base, leg]
            svg = [{'type': 'labeled_triangle', 'sides': sides, 'unit': unit}]
            perimeter = 2 * leg + base

    sides_str = ' + '.join(str(s) for s in sides)

    return {
        'q_type':          'text_input',
        'prompt_fr':       "Quel est le périmètre de cette figure (en cm) ?",
        'prompt_en':       "What is the perimeter of this shape (in cm)?",
        'hint_fr':         _PERIM_HINTS[shape_type][0],
        'hint_en':         _PERIM_HINTS[shape_type][1],
        'show_illustration': True,
        'shape_data':      svg,
        'choices':         [],
        'pairs':           [],
        'explanation_en': (
            f'Step 1: Identify all sides of the shape: {sides_str} cm.\n'
            f'Step 2: Perimeter = sum of all sides = {sides_str} = {perimeter}.\n'
            f'Answer: perimeter = {perimeter} cm'
        ),
        'explanation_fr': (
            f'Étape 1 : Identifie tous les côtés de la figure : {sides_str} cm.\n'
            f'Étape 2 : Périmètre = somme de tous les côtés = {sides_str} = {perimeter}.\n'
            f'Réponse : périmètre = {perimeter} cm'
        ),
        'correct_answers': [str(perimeter), f'{perimeter} cm'],
    }
