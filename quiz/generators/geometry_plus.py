"""
geometry_plus.py — curriculum upgrade WP5 (geometry), 2026-10.

Solids from pictures, prisms vs pyramids, nets, convex polygons, triangles,
circles, symmetry, translation, friezes, congruent figures, grid maps and
placing points. Pictures come from ``quiz.illustrations``; answers that are a
picture use letters A–E drawn under each panel.
"""
import random

from quiz import illustrations as I
from .kit import mc, typed, pick

L5 = list('ABCDE')

# ── solids ───────────────────────────────────────────────────────────────────

POLY = ['cube', 'rect-prism', 'tri-prism', 'pent-prism', 'hex-prism',
        'square-pyramid', 'tri-pyramid', 'pent-pyramid', 'hex-pyramid']
ROUND = ['cylinder', 'cone', 'sphere']

NAME = {
    'cube':           ('cube', 'cube'),
    'rect-prism':     ('prisme à base rectangulaire', 'rectangular prism'),
    'tri-prism':      ('prisme à base triangulaire', 'triangular prism'),
    'pent-prism':     ('prisme à base pentagonale', 'pentagonal prism'),
    'hex-prism':      ('prisme à base hexagonale', 'hexagonal prism'),
    'square-pyramid': ('pyramide à base carrée', 'square pyramid'),
    'tri-pyramid':    ('pyramide à base triangulaire', 'triangular pyramid'),
    'pent-pyramid':   ('pyramide à base pentagonale', 'pentagonal pyramid'),
    'hex-pyramid':    ('pyramide à base hexagonale', 'hexagonal pyramid'),
    'cylinder':       ('cylindre', 'cylinder'),
    'cone':           ('cône', 'cone'),
    'sphere':         ('boule', 'sphere'),
}
FAMILY = {k: ('prisme', 'prism') if k.endswith('prism') else ('pyramide', 'pyramid') if k.endswith('pyramid') else NAME[k]
          for k in NAME}


def art(kind, name=None):
    """« un cube » / « une pyramide à base carrée » — (fr, en)."""
    fr, en = name or NAME[kind]
    return (('une ' if fr.startswith('pyramide') or fr == 'boule' else 'un ') + fr,
            ('an ' if en[0] in 'aeiou' else 'a ') + en)


# Faces of each polyhedron: (count, shape) pairs — (fr singular, fr plural, en singular, en plural)
SHAPES = {
    'sq': ('carré', 'carrés', 'square', 'squares'),
    'rect': ('rectangle', 'rectangles', 'rectangle', 'rectangles'),
    'tri': ('triangle', 'triangles', 'triangle', 'triangles'),
    'pent': ('pentagone', 'pentagones', 'pentagon', 'pentagons'),
    'hex': ('hexagone', 'hexagones', 'hexagon', 'hexagons'),
}
# Base shape as an adjective: (fr singular, fr plural, en) — « une base hexagonale », « 2 bases hexagonales »
BASE_ADJ = {
    'sq': ('carrée', 'carrées', 'square'),
    'tri': ('triangulaire', 'triangulaires', 'triangular'),
    'pent': ('pentagonale', 'pentagonales', 'pentagonal'),
    'hex': ('hexagonale', 'hexagonales', 'hexagonal'),
}
FACES = {
    'cube': [(6, 'sq')], 'rect-prism': [(6, 'rect')],
    'tri-prism': [(2, 'tri'), (3, 'rect')], 'pent-prism': [(2, 'pent'), (5, 'rect')],
    'hex-prism': [(2, 'hex'), (6, 'rect')],
    'square-pyramid': [(1, 'sq'), (4, 'tri')], 'tri-pyramid': [(4, 'tri')],
    'pent-pyramid': [(1, 'pent'), (5, 'tri')], 'hex-pyramid': [(1, 'hex'), (6, 'tri')],
}
# faces, vertices, edges
FVE = {'cube': (6, 8, 12), 'rect-prism': (6, 8, 12), 'tri-prism': (5, 6, 9), 'pent-prism': (7, 10, 15),
       'hex-prism': (8, 12, 18), 'square-pyramid': (5, 5, 8), 'tri-pyramid': (4, 4, 6),
       'pent-pyramid': (6, 6, 10), 'hex-pyramid': (7, 7, 12)}


def _also_true(kind, other):
    """True when ``other``'s name also fits ``kind``: a cube IS a rectangular prism (its squares are rectangles)."""
    return kind == 'cube' and other == 'rect-prism'


def faces_label(spec):
    fr = ' et '.join(f'{n} {SHAPES[s][0 if n == 1 else 1]}' for n, s in spec)
    en = ' and '.join(f'{n} {SHAPES[s][2 if n == 1 else 3]}' for n, s in spec)
    return fr, en


def net_faces(kind):
    """What a net is made of: (fr, en)."""
    if kind == 'cylinder':
        return '2 disques et 1 rectangle', '2 circles and 1 rectangle'
    if kind == 'cone':
        return '1 disque et 1 morceau de disque', '1 circle and 1 curved sector'
    return faces_label(FACES[kind])


def _solid_panels(kinds, color=None):
    c, boxes = I.panels(len(kinds), 104, 100)
    for k, box in zip(kinds, boxes):
        I.draw_solid(c, k, box, color or pick(I.PALETTE[:4]))
    return c.shape()


def _letters_mc(prompt, kinds, correct_i, hint, explanation, shape):
    correct = L5[correct_i]
    return mc(prompt, correct, [x for x in L5 if x != correct], hint, explanation, shape=shape)


def _in_order(q):
    """Letter choices listed A, B, C, D, E (like the pictures), not shuffled."""
    q['choices'].sort(key=lambda ch: ch.get('label') or ch.get('label_fr') or '')
    return q


def _inset(box, m):
    """A drawing box shrunk by m on every side (keeps red axes inside their own panel)."""
    x0, y0, w, h = box
    return (x0 + m, y0 + m, w - 2 * m, h - 2 * m)


def g3_solid_picture_gen(level='easy'):
    """Name a solid from its drawing (141, 142, 143)."""
    color = pick(I.PALETTE[:4])
    if level == 'easy':
        kind = pick(['cube', 'sphere', 'cylinder', 'cone', 'square-pyramid', 'rect-prism', 'tri-prism'])
        correct = FAMILY[kind]
        pool = [NAME['cube'], NAME['sphere'], NAME['cylinder'], NAME['cone'], ('pyramide', 'pyramid'), ('prisme', 'prism')]
        if kind == 'cube':                       # a cube is also a prism: never offer both
            pool.remove(('prisme', 'prism'))
        return mc(('Quel est ce solide ?', 'What is this solid?'), correct, [p for p in pool if p != correct],
                  ('Regarde les faces : sont-elles plates ou courbes ? Combien de bases ?',
                   'Look at the faces: flat or curved? How many bases?'),
                  (f'C’est {art(kind, correct)[0]}.', f'It is {art(kind, correct)[1]}.'),
                  shape=I.solid(kind, color))
    if level == 'medium' and random.random() < 0.5:
        kind = pick(POLY + ROUND)
        return mc(('Quel est le nom exact de ce solide ?', 'What is the exact name of this solid?'),
                  NAME[kind], [NAME[k] for k in random.sample([k for k in NAME if k != kind and not _also_true(kind, k)], 6)],
                  ('Un prisme a 2 bases identiques ; une pyramide a 1 base et un sommet. Le nom dit la forme de la base.',
                   'A prism has 2 matching bases; a pyramid has 1 base and an apex. The name tells the shape of the base.'),
                  (f'C’est {art(kind)[0]}.', f'It is {art(kind)[1]}.'),
                  shape=I.solid(kind, color))
    if level == 'medium':
        while True:
            kinds = random.sample(POLY[:6] + ROUND, 5)
            i = random.randrange(5)
            if not any(_also_true(k, kinds[i]) for k in kinds):   # a cube also shows a rectangular prism
                break
        a = art(kinds[i])
        return _letters_mc((f'Quelle figure montre {a[0]} ?', f'Which picture shows {a[1]}?'), kinds, i,
                           ('Compare les bases et les faces de chaque solide.', 'Compare the bases and faces of each solid.'),
                           (f'La figure {L5[i]} est {a[0]}.', f'Picture {L5[i]} is {a[1]}.'),
                           _solid_panels(kinds))
    if random.random() < 0.5:
        # 143 — which faces does this solid have?
        kind = pick(POLY)
        others = [faces_label(FACES[k]) for k in POLY if FACES[k] != FACES[kind] and not _also_true(kind, k)]
        extra = [faces_label([(2, 'sq'), (4, 'tri')]), faces_label([(1, 'tri'), (3, 'rect')]),
                 faces_label([(2, 'hex'), (5, 'rect')])]
        return mc(('Quelles sont les faces de ce solide ?', 'What faces does this solid have?'),
                  faces_label(FACES[kind]), random.sample(others, 4) + extra,
                  ('Compte aussi les faces cachées (traits pointillés).', 'Count the hidden faces too (dashed lines).'),
                  (f'{art(kind)[0].capitalize()} a {faces_label(FACES[kind])[0]}.',
                   f'{art(kind)[1].capitalize()} has {faces_label(FACES[kind])[1]}.'),
                  shape=I.solid(kind, color))
    # 142 — curved and flat surfaces
    target = pick(ROUND)
    desc = {'sphere': ('n’a qu’une surface courbe, aucune face plane', 'has only a curved surface, no flat face'),
            'cone': ('a une surface courbe et une seule face plane', 'has a curved surface and only one flat face'),
            'cylinder': ('a une surface courbe et deux faces planes', 'has a curved surface and two flat faces')}[target]
    kinds = [k for k in ROUND] + random.sample(POLY[:6], 2)
    random.shuffle(kinds)
    i = kinds.index(target)
    return _letters_mc((f'Quel solide {desc[0]} ?', f'Which solid {desc[1]}?'), kinds, i,
                       ('Une face plane est toute plate ; une surface courbe peut rouler.',
                        'A flat face is perfectly flat; a curved surface can roll.'),
                       (f'La figure {L5[i]} : {art(target)[0]}.', f'Picture {L5[i]}: {art(target)[1]}.'),
                       _solid_panels(kinds))


def g3_prism_or_pyramid_gen(level='easy'):
    """Classify prisms and pyramids, name them by their base; polyhedron vocabulary (145, 152)."""
    color = pick(I.PALETTE[:4])
    if level == 'easy':
        kind = pick(POLY[1:])
        fam = FAMILY[kind]
        pool = [('prisme', 'prism'), ('pyramide', 'pyramid'), NAME['cylinder'], NAME['cone'], NAME['sphere']]
        return mc(('Ce solide est-il un prisme ou une pyramide ?', 'Is this solid a prism or a pyramid?'),
                  fam, [p for p in pool if p != fam],
                  ('Un prisme a 2 bases pareilles reliées par des rectangles. Une pyramide a 1 base et des triangles qui se rejoignent en un sommet.',
                   'A prism has 2 matching bases joined by rectangles. A pyramid has 1 base and triangles meeting at an apex.'),
                  (f'C’est {art(kind, fam)[0]} : {"2 bases et des faces rectangulaires" if fam[0] == "prisme" else "1 base et des faces triangulaires"}.',
                   f'It is {art(kind, fam)[1]}: {"2 bases and rectangular faces" if fam[1] == "prism" else "1 base and triangular faces"}.'),
                  shape=I.solid(kind, color))
    if level == 'medium':
        kind = pick(POLY[1:])
        base = kind.split('-')[0]
        twin = f'{base}-{"pyramid" if kind.endswith("prism") else "prism"}'
        same_family = [k for k in POLY[1:] if k.split('-')[1] == kind.split('-')[1] and k != kind]
        distractors = ([NAME[twin]] if twin in NAME else []) + [NAME[k] for k in same_family]
        distractors += [NAME[k] for k in POLY[1:] if k != kind]
        return mc(('Quel est le nom de ce solide ?', 'What is the name of this solid?'),
                  NAME[kind], distractors,
                  ('D’abord : prisme ou pyramide ? Ensuite : quelle est la forme de la base ?',
                   'First: prism or pyramid? Then: what shape is the base?'),
                  (f'C’est {art(kind)[0]}.', f'It is {art(kind)[1]}.'),
                  shape=I.solid(kind, color))
    if random.random() < 0.5:
        kind = pick(POLY[2:])
        n_b = FACES[kind][0]
        n_side = FACES[kind][-1][0]
        if kind.endswith('prism'):
            b = BASE_ADJ[FACES[kind][0][1]]
            riddle = (f'Je suis un polyèdre. J’ai 2 bases {b[1]} et {n_side} faces rectangulaires. Qui suis-je ?',
                      f'I am a polyhedron. I have 2 {b[2]} bases and {n_side} rectangular faces. Who am I?')
            why = (f'2 bases identiques reliées par des rectangles → c’est un prisme. Ses bases sont {b[1]} → {art(kind)[0]}.',
                   f'2 matching bases joined by rectangles → it is a prism. Its bases are {b[2]} → {art(kind)[1]}.')
        elif kind == 'tri-pyramid':
            riddle = ('Je suis un polyèdre. J’ai 4 faces, toutes des triangles, et 4 sommets. Qui suis-je ?',
                      'I am a polyhedron. I have 4 faces, all triangles, and 4 vertices. Who am I?')
            why = ('Une base triangulaire et 3 triangles qui se rejoignent en un sommet → une pyramide à base triangulaire.',
                   'A triangular base and 3 triangles meeting at one apex → a triangular pyramid.')
        else:
            b = BASE_ADJ[n_b[1]]
            riddle = (f'Je suis un polyèdre. J’ai une base {b[0]} et {n_side} faces triangulaires qui se rejoignent en un sommet. Qui suis-je ?',
                      f'I am a polyhedron. I have a {b[2]} base and {n_side} triangular faces meeting at one apex. Who am I?')
            why = (f'1 seule base et des triangles qui se rejoignent en un sommet → c’est une pyramide. Sa base est {b[0]} → {art(kind)[0]}.',
                   f'Only 1 base and triangles meeting at an apex → it is a pyramid. Its base is {b[2]} → {art(kind)[1]}.')
        return mc(riddle, NAME[kind], [NAME[k] for k in POLY[1:] if k != kind],
                  ('Deux bases → prisme. Une base et un sommet → pyramide.', 'Two bases → prism. One base and an apex → pyramid.'),
                  why)
    # 152 — polyhedron: a solid made only of flat polygon faces
    odd = pick(ROUND)
    kinds = random.sample(POLY, 4) + [odd]
    random.shuffle(kinds)
    i = kinds.index(odd)
    return _letters_mc(('Lequel de ces solides n’est **pas** un polyèdre ?', 'Which of these solids is **not** a polyhedron?'),
                       kinds, i,
                       ('Un polyèdre n’a que des faces planes en forme de polygones.', 'A polyhedron has only flat faces shaped like polygons.'),
                       (f'La figure {L5[i]} ({art(odd)[0]}) a une surface courbe : ce n’est pas un polyèdre.',
                        f'Picture {L5[i]} ({art(odd)[1]}) has a curved surface: it is not a polyhedron.'),
                       _solid_panels(kinds))


# ── nets ─────────────────────────────────────────────────────────────────────

def _net_panels(specs, color=None):
    """specs: [(kind, variant)]"""
    c, boxes = I.panels(len(specs), 120, 110)
    for (k, v), box in zip(specs, boxes):
        I.draw_net(c, k, box, color or BLUE, v)
    return c.shape()


def _solid_and_nets(kind, specs, i, prompt, hint, explanation, color):
    pic = I.solid(kind, color, size=120)
    return _letters_mc(prompt, specs, i, hint, explanation, [pic, _net_panels(specs, color)])


def g3_net_match_gen(level='easy'):
    """Match a net with its prism (146, 147, 150)."""
    color = pick(I.PALETTE[:4])
    pool = ['cube', 'rect-prism', 'cylinder'] if level == 'easy' else ['cube', 'rect-prism', 'tri-prism', 'pent-prism', 'hex-prism', 'cylinder']
    kind = pick(pool)
    faces = net_faces(kind)
    if level != 'hard':
        distractors = [NAME[k] for k in ['cube', 'rect-prism', 'tri-prism', 'hex-prism', 'cylinder', 'cone', 'square-pyramid']
                       if k != kind and not _also_true(kind, k)]
        return mc(('Ce **développement** se replie pour former quel solide ?', 'This **net** folds up into which solid?'),
                  NAME[kind], distractors,
                  ('Un développement montre toutes les faces à plat. Compte les bases et regarde leur forme.',
                   'A net shows every face laid flat. Count the bases and look at their shape.'),
                  (f'Ce développement a {faces[0]}. Replié, il donne {art(kind)[0]}.',
                   f'This net has {faces[1]}. Folded up, it makes {art(kind)[1]}.'),
                  shape=I.net(kind, color, variant=random.randrange(3)))
    # a cube net also folds into a (square) rectangular prism: never show both
    # pentagons and hexagons look alike in a small net: never show both prisms together
    others = [k for k in ['cube', 'rect-prism', 'tri-prism', 'pent-prism', 'hex-prism', 'square-pyramid', 'cylinder', 'cone']
              if k != kind and {k, kind} != {'cube', 'rect-prism'} and {k, kind} != {'pent-prism', 'hex-prism'}]
    specs = [(kind, random.randrange(3))] + [(k, random.randrange(3)) for k in random.sample(others, 4)]
    if kind not in ('pent-prism', 'hex-prism') and {'pent-prism', 'hex-prism'} <= {s[0] for s in specs}:
        spare = [k for k in others if k not in {s[0] for s in specs}]
        specs = [s if s[0] != 'pent-prism' else (random.choice(spare), s[1]) for s in specs]
    random.shuffle(specs)
    i = [s[0] for s in specs].index(kind)
    # bigger nets than the shared _net_panels, letters A–E in order
    c, boxes = I.panels(len(specs), 128, 128, reflow=True)
    for (k, v), box in zip(specs, boxes):
        I.draw_net(c, k, box, color, v)
    return _in_order(_letters_mc((f'Quel développement correspond à ce solide ({NAME[kind][0]}) ?', f'Which net matches this solid ({NAME[kind][1]})?'),
                                 specs, i,
                                 ('Les bases du solide doivent apparaître dans le développement, avec le bon nombre de faces.',
                                  'The solid’s bases must appear in the net, with the right number of faces.'),
                                 (f'Le développement {L5[i]} a {faces[0]}, comme {art(kind)[0]}. Les autres n’ont pas ces faces.',
                                  f'Net {L5[i]} has {faces[1]}, like {art(kind)[1]}. The other nets do not have these faces.'),
                                 [I.solid(kind, color, size=100), c.shape()]))


def g4_net_pyramid_gen(level='easy'):
    """Match a net with its pyramid (148)."""
    color = pick(I.PALETTE[:4])
    pyr = ['square-pyramid', 'tri-pyramid', 'pent-pyramid', 'hex-pyramid']
    kind = pick(pyr[:2] if level == 'easy' else pyr)
    if level == 'easy' or (level == 'medium' and random.random() < 0.5):
        distractors = [NAME[k] for k in pyr if k != kind] + [NAME['cone'], NAME[kind.split('-')[0] + '-prism'] if kind != 'square-pyramid' else NAME['cube']]
        return mc(('Ce développement se replie pour former quel solide ?', 'This net folds up into which solid?'),
                  NAME[kind], distractors,
                  ('La face du milieu est la base ; les triangles autour se rejoignent en un sommet.',
                   'The middle face is the base; the triangles around it meet at the apex.'),
                  (f'Une base et {FACES[kind][-1][0]} triangles : {art(kind)[0]}.' if kind != 'tri-pyramid'
                   else 'Quatre triangles : une pyramide à base triangulaire.',
                   f'One base and {FACES[kind][-1][0]} triangles: {art(kind)[1]}.' if kind != 'tri-pyramid'
                   else 'Four triangles: a triangular pyramid.'),
                  shape=I.net(kind, color))
    if level == 'medium':
        base = kind.split('-')[0]
        wrong = [(base + '-prism' if base != 'square' else 'cube', 0), ('bad-pyramid', 0), ('cone', 0),
                 (pick([k for k in pyr if k != kind]), 0)]
        specs = [(kind, 0)] + wrong
        random.shuffle(specs)
        i = [s[0] for s in specs].index(kind)
        return _solid_and_nets(kind, specs, i,
                               (f'Quel développement correspond à cette pyramide ({NAME[kind][0]}) ?',
                                f'Which net matches this pyramid ({NAME[kind][1]})?'),
                               ('Il faut la bonne base et un triangle sur chacun de ses côtés.',
                                'You need the right base and one triangle on each of its sides.'),
                               (f'Le développement {L5[i]} a {faces_label(FACES[kind])[0]} : '
                                f'la bonne base et un triangle sur chacun de ses côtés, comme {art(kind)[0]}.',
                                f'Net {L5[i]} has {faces_label(FACES[kind])[1]}: '
                                f'the right base and one triangle on each of its sides, like {art(kind)[1]}.'), color)
    n = FVE[kind][0] - 1
    ask = pick(['tri', 'faces'])
    if ask == 'tri':
        ans = n if kind != 'tri-pyramid' else 4
        return typed((f'Combien de triangles y a-t-il dans le développement d’une {NAME[kind][0]} ?',
                      f'How many triangles are in the net of a {NAME[kind][1]}?'),
                     [ans], 'integer',
                     ('Une pyramide a un triangle sur chaque côté de sa base.', 'A pyramid has one triangle on each side of its base.'),
                     (f'La base a {n} côtés → {n} triangles' + (' (et la base est aussi un triangle : 4).' if kind == 'tri-pyramid' else '.'),
                      f'The base has {n} sides → {n} triangles' + (' (and the base is a triangle too: 4).' if kind == 'tri-pyramid' else '.')))
    return typed((f'Combien de faces en tout a le développement d’une {NAME[kind][0]} ?',
                  f'How many faces in all does the net of a {NAME[kind][1]} have?'),
                 [FVE[kind][0]], 'integer',
                 ('Compte la base, puis un triangle par côté de la base.', 'Count the base, then one triangle per side of the base.'),
                 (f'1 base + {n} triangles = {FVE[kind][0]} faces.', f'1 base + {n} triangles = {FVE[kind][0]} faces.'))


def g6_polyhedron_net_gen(level='easy'):
    """Convex polyhedron ↔ net; faces/vertices/edges from a net (149, 150)."""
    color = pick(I.PALETTE[:4])
    if level == 'easy':
        kind = pick(POLY)
        others = [k for k in POLY if k != kind and {k, kind} != {'cube', 'rect-prism'}]
        specs = [(kind, random.randrange(3))] + [(k, 0) for k in random.sample(others, 4)]
        random.shuffle(specs)
        i = [s[0] for s in specs].index(kind)
        return _solid_and_nets(kind, specs, i,
                               ('Quel développement se replie pour former ce polyèdre ?', 'Which net folds up into this polyhedron?'),
                               ('Compare la forme et le nombre des faces.', 'Compare the shape and number of faces.'),
                               (f'Le développement {L5[i]} a {faces_label(FACES[kind])[0]}, comme {art(kind)[0]}.',
                                f'Net {L5[i]} has {faces_label(FACES[kind])[1]}, like {art(kind)[1]}.'), color)
    if level == 'medium':
        # same faces, only one arrangement folds
        if random.random() < 0.6:
            specs = [('cube', random.randrange(3))] + [('bad-cube', v) for v in range(3)] + [('rect-prism', 0)]
            kind = 'cube'
        else:
            specs = [('square-pyramid', 0), ('bad-pyramid', 0), ('cube', 1), ('tri-pyramid', 0), ('pent-pyramid', 0)]
            kind = 'square-pyramid'
        random.shuffle(specs)
        i = [s[0] for s in specs].index(kind)
        return _letters_mc((f'Lequel de ces dessins se replie vraiment en {art(kind)[0]} ?',
                            f'Which of these drawings really folds up into a {NAME[kind][1]}?'),
                           specs, i,
                           ('Imagine que tu plies les faces : deux faces ne doivent jamais se superposer et il ne doit manquer aucune face.',
                            'Imagine folding the faces: no two faces may overlap and no face may be missing.'),
                           (f'Seul le dessin {L5[i]} se replie sans trou ni superposition.',
                            f'Only drawing {L5[i]} folds up with no gap and no overlap.'),
                           _net_panels(specs, color))
    kind = pick(POLY[2:])
    f, v, e = FVE[kind]
    what = pick(['faces', 'sommets', 'arêtes'])
    ans, en = {'faces': (f, 'faces'), 'sommets': (v, 'vertices'), 'arêtes': (e, 'edges')}[what]
    de = 'd’' if what[0] in 'aeiouéèê' else 'de '
    prism = kind.endswith('prism')
    hint = {
        'faces': ('Compte toutes les faces du développement : chacune devient une face du polyèdre.',
                  'Count every face of the net: each one becomes a face of the polyhedron.'),
        'sommets': (('Reconnais le solide : un prisme a les sommets de ses 2 bases.' if prism else
                     'Reconnais le solide : une pyramide a les sommets de sa base, plus la pointe.'),
                    ('Recognise the solid: a prism has the vertices of its 2 bases.' if prism else
                     'Recognise the solid: a pyramid has the vertices of its base, plus the apex.')),
        'arêtes': (('Reconnais le solide : compte les arêtes des 2 bases, puis les arêtes qui les relient.' if prism else
                    'Reconnais le solide : compte les arêtes de la base, puis celles qui montent vers la pointe.'),
                   ('Recognise the solid: count the edges of the 2 bases, then the edges joining them.' if prism else
                    'Recognise the solid: count the edges of the base, then those rising to the apex.')),
    }[what]
    return typed((f'On replie ce développement. Combien {de}**{what}** aura le polyèdre obtenu ?',
                  f'This net is folded up. How many **{en}** will the polyhedron have?'),
                 [ans], 'integer',
                 hint,
                 ([f'C’est {art(kind)[0]}.', f'{f} faces, {v} sommets, {e} arêtes ({f} + {v} − {e} = 2).'],
                  [f'It is {art(kind)[1]}.', f'{f} faces, {v} vertices, {e} edges ({f} + {v} − {e} = 2).']),
                 shape=I.net(kind, color, variant=random.randrange(2)))


# ── convex polygons ──────────────────────────────────────────────────────────

def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def is_convex(pts):
    n = len(pts)
    signs = {_cross(pts[i], pts[(i + 1) % n], pts[(i + 2) % n]) > 0 for i in range(n)}
    return len(signs) == 1


def convex_polygon(n):
    """n points on a circle with no two corners too close (gaps built directly, no rejection loop)."""
    import math
    g_min = 0.55
    weights = [random.uniform(0.3, 1.0) for _ in range(n)]
    slack = 2 * math.pi - n * g_min
    gaps = [g_min + slack * w / sum(weights) for w in weights]
    a = random.uniform(0, 2 * math.pi)
    pts = []
    for g in gaps:
        pts.append((math.cos(a), math.sin(a)))
        a += g
    return pts


def max_interior_angle(pts):
    """Largest interior angle in degrees (> 180 for a non-convex polygon)."""
    import math
    n = len(pts)
    orient = 1 if sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n)) > 0 else -1
    worst = 0
    for i in range(n):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        v1, v2 = (a[0] - b[0], a[1] - b[1]), (c[0] - b[0], c[1] - b[1])
        cos = (v1[0] * v2[0] + v1[1] * v2[1]) / (math.hypot(*v1) * math.hypot(*v2))
        ang = math.degrees(math.acos(max(-1.0, min(1.0, cos))))
        worst = max(worst, ang if _cross(a, b, c) * orient > 0 else 360 - ang)
    return worst


def _segments_cross(p, q, r, s):
    d1, d2 = _cross(p, q, r), _cross(p, q, s)
    d3, d4 = _cross(r, s, p), _cross(r, s, q)
    return d1 * d2 < 0 and d3 * d4 < 0


def is_simple(pts):
    n = len(pts)
    for i in range(n):
        for j in range(i + 1, n):
            if j in (i, (i + 1) % n) or i == (j + 1) % n:
                continue
            if _segments_cross(pts[i], pts[(i + 1) % n], pts[j], pts[(j + 1) % n]):
                return False
    return True


def concave_polygon(n, depth):
    """A non-convex polygon: one vertex of a convex polygon pulled inside the chord of its neighbours.

    ``depth`` sets how obvious the dent is: reflex angle 180° + 70° × depth (0.35 → 204.5°, 0.85 → 239.5°).
    The reflex angle is built exactly, so a non-convex polygon never looks convex."""
    import math
    reflex = max(180 + 70 * depth, 200)
    while True:
        pts = convex_polygon(n)
        i = random.randrange(n)
        a, b = pts[i - 1], pts[(i + 1) % n]
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        half = math.hypot(b[0] - a[0], b[1] - a[1]) / 2
        ln = math.hypot(*m) or 1
        u = (-m[0] / ln, -m[1] / ln)                      # from the chord towards the centre
        t = half * math.tan(math.radians((reflex - 180) / 2))
        pts[i] = (m[0] + u[0] * t, m[1] + u[1] * t)
        if not is_convex(pts) and is_simple(pts) and max_interior_angle(pts) >= 200:
            return pts


def g3_convex_gen(level='easy'):
    """Convex and non-convex polygons (157)."""
    depth = {'easy': 0.85, 'medium': 0.6, 'hard': 0.35}[level]
    want_convex = level != 'easy' and random.random() < 0.5
    polys = []
    for k in range(5):
        n = random.randint(4, 7) if level != 'easy' else random.randint(4, 6)
        polys.append(convex_polygon(n) if (k == 0) == want_convex else concave_polygon(n, depth))
    order = list(range(5))
    random.shuffle(order)
    polys = [polys[j] for j in order]
    i = order.index(0)
    c, boxes = I.panels(5, 100, 92)
    for p, box in zip(polys, boxes):
        I.draw_polygon(c, p, box, pick(I.PALETTE[:4]))
    word = ('convexe', 'convex') if want_convex else ('non convexe', 'non-convex')
    return _letters_mc((f'Quel polygone est **{word[0]}** ?', f'Which polygon is **{word[1]}**?'), polys, i,
                       ('Un polygone non convexe a un « creux » : un angle rentrant qui pointe vers l’intérieur.',
                        'A non-convex polygon has a “dent”: a corner pointing inwards.'),
                       ((f'Le polygone {L5[i]} n’a aucun creux : il est convexe. Les autres ont un angle rentrant.' if want_convex
                         else f'Le polygone {L5[i]} a un angle rentrant (un creux) : il est non convexe.'),
                        (f'Polygon {L5[i]} has no dent: it is convex. The others have a corner pointing inwards.' if want_convex
                         else f'Polygon {L5[i]} has a corner pointing inwards (a dent): it is non-convex.')),
                       c.shape())


# ── triangles ────────────────────────────────────────────────────────────────

TRI_TYPES = {
    'equi':        ('équilatéral', 'equilateral'),
    'iso-right':   ('isocèle et rectangle', 'isosceles and right'),
    'iso':         ('isocèle, non rectangle', 'isosceles, not right'),
    'scal-right':  ('scalène et rectangle', 'scalene and right'),
    'scal':        ('scalène, non rectangle', 'scalene, not right'),
}


# From the angles to the sides, for the angle-based questions: (fr, en)
ANGLE_WHY = {
    'equi': ('Les trois angles sont égaux, donc les trois côtés sont égaux.',
             'All three angles are equal, so all three sides are equal.'),
    'iso-right': ('Deux angles sont égaux (45°), donc deux côtés sont égaux ; un angle mesure 90°.',
                  'Two angles are equal (45°), so two sides are equal; one angle measures 90°.'),
    'iso': ('Deux angles sont égaux, donc deux côtés sont égaux ; aucun angle ne mesure 90°.',
            'Two angles are equal, so two sides are equal; no angle measures 90°.'),
    'scal-right': ('Les trois angles sont différents, donc les trois côtés aussi ; un angle mesure 90°.',
                   'The three angles are different, so are the three sides; one angle measures 90°.'),
    'scal': ('Les trois angles sont différents, donc les trois côtés aussi ; aucun angle ne mesure 90°.',
             'The three angles are different, so are the three sides; no angle measures 90°.'),
}


def _triangle_of(kind):
    """Vertices (y down), equal-side tick groups, right-angle vertex, side lengths, angles."""
    import math
    if kind == 'equi':
        s = pick([4, 5, 6, 7, 8])
        pts = [(0, 0), (s, 0), (s / 2, -s * math.sqrt(3) / 2)]
        return pts, {0: 1, 1: 1, 2: 1}, None, (s, s, s), (60, 60, 60)
    if kind == 'iso-right':
        s = pick([3, 4, 5, 6])
        pts = [(0, 0), (s, 0), (0, -s)]
        return pts, {0: 1, 2: 1}, 0, (s, None, s), (90, 45, 45)
    if kind == 'scal-right':
        a, b, h = pick([(3, 4, 5), (6, 8, 10), (5, 12, 13), (4, 3, 5), (8, 6, 10)])
        pts = [(0, 0), (a, 0), (0, -b)]
        return pts, {}, 0, (a, h, b), None
    if kind == 'iso':
        # apex angle 39°, 74°, 44°, 70°, 33° — never close to a right angle
        base, apex = pick([(4, 6), (6, 5), (6, 8), (8, 7), (4, 7)])
        hgt = math.sqrt(apex ** 2 - (base / 2) ** 2)
        pts = [(0, 0), (base, 0), (base / 2, -hgt)]
        return pts, {1: 1, 2: 1}, None, (base, apex, apex), None
    # largest angle 73°, 72° (acute) or 107°–131° (obtuse): never within 15° of 90°,
    # so a scalene triangle without the right-angle mark never looks right-angled
    a, b, cc = pick([(7, 8, 9), (8, 9, 10), (5, 7, 10), (4, 6, 9), (4, 7, 9), (3, 5, 7)])
    # place side a on the base, third vertex from the two other lengths
    x = (a * a + cc * cc - b * b) / (2 * a)
    y = math.sqrt(max(cc * cc - x * x, 0.1))
    pts = [(0, 0), (a, 0), (x, -y)]
    return pts, {}, None, (a, b, cc), None


# (sides, right angle) of each category, for the per-choice feedback
_TRI_FEATURES = {'equi': (3, False), 'iso-right': (2, True), 'iso': (2, False), 'scal-right': (0, True), 'scal': (0, False)}
_SIDES_FR = {3: '3 côtés égaux', 2: 'exactement 2 côtés égaux', 0: 'aucun côté égal à un autre'}
_SIDES_EN = {3: '3 equal sides', 2: 'exactly 2 equal sides', 0: 'no two equal sides'}


def _triangle_distractors(kind):
    """Wrong categories with feedback.  An equilateral triangle is ALSO isosceles (at least
    2 equal sides), so « isocèle, non rectangle » is never offered when the answer is
    « équilatéral »: an impossible « équilatéral et rectangle » takes its place."""
    sides, right = _TRI_FEATURES[kind]
    out = []
    for k, label in TRI_TYPES.items():
        if k == kind or (kind == 'equi' and k == 'iso'):
            continue
        ks, kr = _TRI_FEATURES[k]
        if ks != sides:
            fb_fr = f'Compte les côtés égaux : ce triangle a {_SIDES_FR[sides]}.'
            fb_en = f'Count the equal sides: this triangle has {_SIDES_EN[sides]}.'
        else:
            fb_fr = ('Regarde les angles : ce triangle a un angle droit.' if right
                     else 'Regarde les angles : ce triangle n’a pas d’angle droit.')
            fb_en = ('Look at the angles: this triangle has a right angle.' if right
                     else 'Look at the angles: this triangle has no right angle.')
        out.append((label, 'wrong_category', fb_en, fb_fr))
    if kind == 'equi':
        out.append((('équilatéral et rectangle', 'equilateral and right'), 'impossible_triangle',
                    'An equilateral triangle has three 60° angles: it never has a right angle.',
                    'Un triangle équilatéral a trois angles de 60° : il n’a jamais d’angle droit.'))
    return out


def g6_triangle_type_gen(level='easy'):
    """Classify triangles by sides and by angles (162, 163, 165)."""
    kind = pick(list(TRI_TYPES))
    pts, ticks, right, sides, _ang = _triangle_of(kind)
    hint = ('Regarde d’abord les côtés (3 égaux, 2 égaux ou aucun), puis cherche un angle droit.',
            'First look at the sides (3 equal, 2 equal or none), then look for a right angle.')
    expl_fr = {'equi': 'Trois côtés égaux : triangle équilatéral (il n’a jamais d’angle droit).',
               'iso-right': 'Deux côtés égaux et un angle droit : triangle isocèle et rectangle.',
               'iso': 'Deux côtés égaux, pas d’angle droit : triangle isocèle.',
               'scal-right': 'Trois côtés différents et un angle droit : triangle scalène et rectangle.',
               'scal': 'Trois côtés différents, pas d’angle droit : triangle scalène.'}[kind]
    expl_en = {'equi': 'Three equal sides: equilateral triangle (it never has a right angle).',
               'iso-right': 'Two equal sides and a right angle: isosceles right triangle.',
               'iso': 'Two equal sides, no right angle: isosceles triangle.',
               'scal-right': 'Three different sides and a right angle: scalene right triangle.',
               'scal': 'Three different sides, no right angle: scalene triangle.'}[kind]
    distractors = _triangle_distractors(kind)
    if level == 'easy':
        return mc(('Quel est ce triangle ? (Les petits traits montrent les côtés égaux.)',
                   'What kind of triangle is this? (The small marks show equal sides.)'),
                  TRI_TYPES[kind], distractors, hint, (expl_fr, expl_en),
                  shape=I.triangle(pts, ticks=ticks, right_at=right, color=pick(I.PALETTE[:4])))
    if level == 'medium':
        labels = [f'{s} cm' if s else '' for s in sides]
        return mc(('Quel est ce triangle ? Utilise les longueurs.', 'What kind of triangle is this? Use the lengths.'),
                  TRI_TYPES[kind], distractors, hint, (expl_fr, expl_en),
                  shape=I.triangle(pts, right_at=right, labels=labels, color=pick(I.PALETTE[:4])))
    if kind in ('equi', 'iso-right') or random.random() < 0.5:
        if kind == 'equi':
            angs = '60°, 60° et 60°', '60°, 60° and 60°'
        elif kind == 'iso-right':
            angs = '90°, 45° et 45°', '90°, 45° and 45°'
        elif kind == 'scal-right':
            a = random.choice([30, 35, 40, 50, 55, 60, 25, 65])
            angs = f'90°, {a}° et {90 - a}°', f'90°, {a}° and {90 - a}°'
        elif kind == 'iso':
            a = random.choice([40, 50, 70, 75, 80, 35])
            angs = f'{a}°, {a}° et {180 - 2 * a}°', f'{a}°, {a}° and {180 - 2 * a}°'
        else:
            a, b = random.choice([(40, 60), (50, 70), (35, 65), (30, 70), (45, 75), (55, 80)])
            angs = f'{a}°, {b}° et {180 - a - b}°', f'{a}°, {b}° and {180 - a - b}°'
        return mc((f'Les angles d’un triangle mesurent {angs[0]}. Quel est ce triangle ?',
                   f'The angles of a triangle measure {angs[1]}. What kind of triangle is it?'),
                  TRI_TYPES[kind], distractors,
                  ('Si deux angles sont égaux, alors deux côtés sont égaux. Si les trois angles sont égaux, '
                   'les trois côtés aussi. Si un angle mesure 90°, le triangle est rectangle.',
                   'If two angles are equal, then two sides are equal. If all three angles are equal, '
                   'so are all three sides. If one angle measures 90°, the triangle is a right triangle.'),
                  ((f'Les angles mesurent {angs[0]}. ' + ANGLE_WHY[kind][0] + ' ' + expl_fr),
                   (f'The angles measure {angs[1]}. ' + ANGLE_WHY[kind][1] + ' ' + expl_en)))
    s = [x for x in sides if x] if kind != 'scal-right' else list(sides)
    s_txt = (f'{s[0]} cm, {s[1]} cm et {s[2]} cm', f'{s[0]} cm, {s[1]} cm and {s[2]} cm')
    extra = (' Il a un angle droit.', ' It has a right angle.') if right is not None else (' Il n’a pas d’angle droit.', ' It has no right angle.')
    return mc((f'Les côtés d’un triangle mesurent {s_txt[0]}.{extra[0]} Quel est ce triangle ?',
               f'The sides of a triangle measure {s_txt[1]}.{extra[1]} What kind of triangle is it?'),
              TRI_TYPES[kind], distractors, hint, (expl_fr, expl_en))


# ── circle ───────────────────────────────────────────────────────────────────

CIRCLE_PARTS = {
    'radius':        ('rayon', 'radius'),
    'diameter':      ('diamètre', 'diameter'),
    'chord':         ('corde', 'chord'),
    'circumference': ('circonférence', 'circumference'),
    'central-angle': ('angle au centre', 'central angle'),
}


_PART_FB = {
    'radius': ('A radius joins the centre O to ONE point of the circle.', 'Un rayon relie le centre O à UN point du cercle.'),
    'diameter': ('A diameter joins two points of the circle and goes through the centre O.',
                 'Un diamètre relie deux points du cercle en passant par le centre O.'),
    'chord': ('A chord joins two points of the circle.', 'Une corde relie deux points du cercle.'),
    'circumference': ('The circumference is the whole way around the circle.', 'La circonférence est le tour complet du cercle.'),
    'central-angle': ('A central angle has its vertex at the centre O, between two radii.',
                      'Un angle au centre a son sommet au centre O, entre deux rayons.'),
}


def _circle_distractors(part):
    """Other parts, with feedback.  A diameter is a chord (the longest one): « corde » is
    never offered when the answer is « diamètre » (an arc takes its place)."""
    out = [(v, 'wrong_part', *_PART_FB[k]) for k, v in CIRCLE_PARTS.items()
           if k != part and not (part == 'diameter' and k == 'chord')]
    if part == 'diameter':
        out.append((('arc de cercle', 'arc'), 'wrong_part', 'An arc is a piece of the circle itself, not a segment.',
                    'Un arc est un morceau du tour du cercle, pas un segment.'))
    return out


def g6_circle_parts_gen(level='easy'):
    """Radius, diameter, chord, circumference, central angle; d = 2 × r (164, 165)."""
    if level == 'easy':
        part = pick(list(CIRCLE_PARTS))
        expl = {'radius': ('Le rayon relie le centre O à un point du cercle.', 'The radius joins the centre O to a point on the circle.'),
                'diameter': ('Le diamètre relie deux points du cercle en passant par le centre O : c’est la plus longue corde du cercle.',
                             'The diameter joins two points of the circle through the centre O: it is the longest chord of the circle.'),
                'chord': ('Une corde est un segment qui relie deux points du cercle. Celle-ci ne passe pas par le centre O : ce n’est donc pas un diamètre.',
                          'A chord is a segment joining two points of the circle. This one does not go through the centre O, so it is not a diameter.'),
                'circumference': ('La circonférence est le tour du cercle (sa longueur).', 'The circumference is the distance around the circle.'),
                'central-angle': ('L’angle au centre a son sommet au centre O, entre deux rayons.', 'A central angle has its vertex at the centre O, between two radii.')}[part]
        return mc(('Comment s’appelle la partie en rouge ?', 'What is the part shown in red called?'),
                  CIRCLE_PARTS[part], _circle_distractors(part),
                  ('Le point O est le centre du cercle.', 'Point O is the centre of the circle.'), expl,
                  shape=I.circle_parts(part, color=pick(I.PALETTE[:4]), angle=random.choice([50, 70, 90, 110])))
    if level == 'medium':
        r = random.randint(2, 15)
        if random.random() < 0.5:
            return typed((f'Le rayon de ce cercle mesure {r} cm. Combien mesure son diamètre ?',
                          f'The radius of this circle is {r} cm. How long is its diameter?'),
                         [r * 2], 'integer',
                         ('Le diamètre vaut deux rayons.', 'The diameter is two radii long.'),
                         (f'd = 2 × r = 2 × {r} = {2 * r} cm', f'd = 2 × r = 2 × {r} = {2 * r} cm'),
                         shape=I.circle_parts('radius', value=f'{r} cm'))
        return typed((f'Le diamètre de ce cercle mesure {2 * r} cm. Combien mesure son rayon ?',
                      f'The diameter of this circle is {2 * r} cm. How long is its radius?'),
                     [r], 'integer',
                     ('Le rayon est la moitié du diamètre.', 'The radius is half of the diameter.'),
                     (f'r = d ÷ 2 = {2 * r} ÷ 2 = {r} cm', f'r = d ÷ 2 = {2 * r} ÷ 2 = {r} cm'),
                     shape=I.circle_parts('diameter', value=f'{2 * r} cm'))
    if random.random() < 0.5:
        n = pick([2, 3, 4, 5, 6, 8, 9, 10, 12])
        return typed((f'Une pizza ronde est coupée en {n} parts égales à partir du centre. Combien de degrés mesure l’angle au centre de chaque part ?',
                      f'A round pizza is cut into {n} equal slices from the centre. How many degrees is the central angle of each slice?'),
                     [360 // n], 'integer',
                     ('Un tour complet autour du centre mesure 360°.', 'A full turn around the centre is 360°.'),
                     (f'360° ÷ {n} = {360 // n}°', f'360° ÷ {n} = {360 // n}°'))
    r = random.randint(3, 25)
    a = pick(['d-from-r', 'r-from-d', 'two-r'])
    if a == 'two-r':
        return typed((f'Deux cercles identiques sont posés côte à côte, sans espace, sur une ligne droite. Chacun a un rayon de {r} cm. Quelle longueur occupent-ils ?',
                      f'Two identical circles sit side by side on a straight line with no gap. Each has a radius of {r} cm. How long a stretch do they cover?'),
                     [4 * r], 'integer',
                     ('Chaque cercle occupe son diamètre.', 'Each circle covers its diameter.'),
                     (f'Un diamètre = 2 × {r} = {2 * r} cm ; deux diamètres = {4 * r} cm.', f'One diameter = 2 × {r} = {2 * r} cm; two diameters = {4 * r} cm.'))
    if a == 'd-from-r':
        return typed((f'Une roue a un rayon de {r} cm. Quel est son diamètre ?', f'A wheel has a radius of {r} cm. What is its diameter?'),
                     [2 * r], 'integer', ('Le diamètre mesure deux fois le rayon.', 'The diameter is twice the radius.'),
                     (f'2 × {r} = {2 * r} cm', f'2 × {r} = {2 * r} cm'))
    return typed((f'Une table ronde a un diamètre de {2 * r} dm. Quel est son rayon ?', f'A round table has a diameter of {2 * r} dm. What is its radius?'),
                 [r], 'integer', ('Le rayon mesure la moitié du diamètre.', 'The radius is half of the diameter.'),
                 (f'{2 * r} ÷ 2 = {r} dm', f'{2 * r} ÷ 2 = {r} dm'))


# ── square-grid motifs (symmetry, translation, friezes, congruence) ─────────

def _norm(cells):
    mx, my = min(x for x, _ in cells), min(y for _, y in cells)
    return frozenset((x - mx, y - my) for x, y in cells)


def _mirror_v(cells):
    return _norm({(-x, y) for x, y in cells})


def _mirror_h(cells):
    return _norm({(x, -y) for x, y in cells})


def _rot90(cells):
    return _norm({(-y, x) for x, y in cells})


def _connected(cells):
    cells = set(cells)
    start = next(iter(cells))
    seen, todo = {start}, [start]
    while todo:
        x, y = todo.pop()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n in cells and n not in seen:
                seen.add(n)
                todo.append(n)
    return len(seen) == len(cells)


def motif(n_cells, w=3, h=3, asymmetric=True):
    """A connected set of cells in a w×h box with no line of symmetry and no half-turn symmetry."""
    while True:
        cells = _norm(set(random.sample([(x, y) for x in range(w) for y in range(h)], n_cells)))
        if not _connected(cells):
            continue
        if asymmetric:
            rot180 = _mirror_h(_mirror_v(cells))
            if cells in (_mirror_v(cells), _mirror_h(cells), rot180, _rot90(cells)):
                continue
        return cells


def _size(cells):
    return max(x for x, _ in cells) + 1, max(y for _, y in cells) + 1


def _place(cells, dx, dy, color):
    return {(x + dx, y + dy): color for x, y in cells}


def g3_symmetry_axis_gen(level='easy'):
    """Lines of symmetry: spot the axis, complete a figure, count axes (168, 170)."""
    blue, red = I.SHADES[I.BLUE][2], I.SHADES[I.RED][2]
    if level == 'easy':
        # which dashed line is an axis of symmetry?
        c, boxes = I.panels(5, 128, 128, reflow=True)
        good = random.randrange(5)
        for k, box in enumerate(boxes):
            half = motif(random.randint(3, 4), 3, 4, asymmetric=False)
            vertical = random.random() < 0.5
            if k == good:
                full = set(half) | {(5 - x, y) for x, y in half}
            elif k % 2:
                full = set(half) | {(x + 3, y) for x, y in half}      # copied, not mirrored
                if _mirror_v(full) == _norm(full):
                    full = set(half) | {(5 - x, y) for x, y in half} | {(0, 4)}
            else:
                full = set(half) | {(5 - x, y) for x, y in half} | {(random.choice([0, 1, 2]), 4)}  # one extra square
            cells = {(x, y) if vertical else (y, x): blue for x, y in full}
            I.draw_grid(c, _inset(box, 10), 6, 6, cells=cells, axis=('v', 3) if vertical else ('h', 3))
        return _in_order(_letters_mc(('Dans quelle figure la ligne rouge est-elle un **axe de symétrie** ?',
                            'In which picture is the red line a **line of symmetry**?'),
                           boxes, good,
                           ('Plie la figure le long de la ligne : les deux moitiés doivent se superposer exactement.',
                            'Fold the picture along the line: both halves must match exactly.'),
                           (f'Figure {L5[good]} : chaque carré a son reflet à la même distance de l’autre côté de la ligne.',
                            f'Picture {L5[good]}: every square has its mirror image at the same distance on the other side.'),
                           c.shape()))
    if level == 'medium':
        while True:
            half = set(motif(random.randint(4, 5), 3, 4, asymmetric=True))
            mirror = {(5 - x, y) for x, y in half}
            gone = random.choice(sorted(mirror))
            spare = random.choice([(x, y) for x in range(3, 6) for y in range(5) if (x, y) not in mirror])
            options = [mirror,
                       {(x + 3, y) for x, y in half},                    # copied, not mirrored
                       {(5 - x, 4 - y) for x, y in half},                # mirrored and upside down
                       (mirror - {gone}) | {spare},                      # one square misplaced
                       {(5 - x, y) for x, y in _mirror_h(half)}]
            if len({frozenset(o) for o in options}) == 5:
                break
        main = I.grid(6, 5, cell=20, cells=_place(half, 0, 0, blue), axis=('v', 3))
        order = list(range(5))
        random.shuffle(order)
        c, boxes = I.panels(5, 128, 120, reflow=True)
        for j, box in zip(order, boxes):
            cells = _place(half, 0, 0, blue)
            cells.update({p: red for p in options[j]})
            I.draw_grid(c, _inset(box, 10), 6, 5, cells=cells, axis=('v', 3))
        i = order.index(0)
        return _in_order(_letters_mc(('Quelle figure complète correctement le dessin par **réflexion** sur la ligne rouge ?',
                            'Which picture correctly completes the drawing by **reflection** in the red line?'),
                           boxes, i,
                           ('Chaque carré doit se retrouver à la même distance de la ligne, de l’autre côté (comme dans un miroir).',
                            'Each square must land the same distance from the line, on the other side (like in a mirror).'),
                           (f'Figure {L5[i]} : c’est l’image dans un miroir posé sur la ligne rouge.',
                            f'Picture {L5[i]}: it is the mirror image in the red line.'),
                           [main, c.shape()]))
    import math
    shapes = {
        'square': ([(0, 0), (1, 0), (1, 1), (0, 1)], 4, ('un carré', 'a square')),
        'rect': ([(0, 0), (2, 0), (2, 1), (0, 1)], 2, ('un rectangle', 'a rectangle')),
        'equi': ([(0, 0), (2, 0), (1, -math.sqrt(3))], 3, ('un triangle équilatéral', 'an equilateral triangle')),
        'iso': ([(0, 0), (2, 0), (1, -2.4)], 1, ('un triangle isocèle', 'an isosceles triangle')),
        'scal': ([(0, 0), (3, 0), (0.9, -1.7)], 0, ('un triangle scalène', 'a scalene triangle')),
        'rhombus': ([(0, -1), (1.5, 0), (0, 1), (-1.5, 0)], 2, ('un losange', 'a rhombus')),
        'para': ([(0, 0), (2, 0), (2.8, -1.2), (0.8, -1.2)], 0, ('un parallélogramme', 'a parallelogram')),
        'pent': (I._ngon(5), 5, ('un pentagone régulier', 'a regular pentagon')),
        'hex': (I._ngon(6), 6, ('un hexagone régulier', 'a regular hexagon')),
    }
    key = pick(list(shapes))
    pts, axes, name = shapes[key]
    c = I.Canvas(170, 150, max_h=160, css_w='max-w-[12rem]')
    I.draw_polygon(c, pts, (10, 10, 150, 130), pick(I.PALETTE[:4]))
    # The explanation SHOWS the axes (and the fold lines that are not axes); the prompt
    # does not name the shape, so the child looks at the figure instead of recalling a fact.
    why = {
        'square': (['2 axes joignent les milieux des côtés opposés (un vertical, un horizontal).',
                    '2 axes passent par les coins opposés : les 2 diagonales.', '2 + 2 = 4 axes de symétrie'],
                   ['2 lines join the midpoints of opposite sides (one vertical, one horizontal).',
                    '2 lines go through opposite corners: the 2 diagonals.', '2 + 2 = 4 lines of symmetry']),
        'rect': (['2 axes joignent les milieux des côtés opposés (un vertical, un horizontal).',
                  'Les diagonales ne sont pas des axes : si on plie le long d’une diagonale, les deux moitiés ne se superposent pas.',
                  '2 axes de symétrie'],
                 ['2 lines join the midpoints of opposite sides (one vertical, one horizontal).',
                  'The diagonals are not lines of symmetry: folding along a diagonal, the two halves do not match.',
                  '2 lines of symmetry']),
        'equi': (['Les 3 côtés sont égaux.', 'Chaque axe va d’un sommet au milieu du côté opposé : 1 axe par sommet.',
                  '3 axes de symétrie'],
                 ['The 3 sides are equal.', 'Each line goes from a corner to the middle of the opposite side: 1 line per corner.',
                  '3 lines of symmetry']),
        'iso': (['Seuls 2 côtés sont égaux.', 'Un seul pli marche : du sommet entre les 2 côtés égaux jusqu’au milieu du 3e côté.',
                 '1 axe de symétrie'],
                ['Only 2 sides are equal.', 'Only one fold works: from the corner between the 2 equal sides to the middle of the 3rd side.',
                 '1 line of symmetry']),
        'scal': (['Les 3 côtés ont des longueurs différentes.', 'Aucun pli ne superpose les deux moitiés.', '0 axe de symétrie'],
                 ['The 3 sides all have different lengths.', 'No fold makes the two halves match.', '0 lines of symmetry']),
        'rhombus': (['Les 2 diagonales sont des axes : chacune coupe la figure en deux moitiés qui se superposent.',
                     'Les lignes qui joignent les milieux des côtés opposés ne sont pas des axes.', '2 axes de symétrie'],
                    ['The 2 diagonals are lines of symmetry: each one cuts the shape into two matching halves.',
                     'The lines joining the midpoints of opposite sides are not lines of symmetry.', '2 lines of symmetry']),
        'para': (['Plier le long d’une diagonale : les moitiés ne se superposent pas.',
                  'Plier le long d’une ligne qui joint les milieux de deux côtés opposés : les moitiés penchent dans le même sens, elles ne se superposent pas.',
                  '0 axe de symétrie'],
                 ['Folding along a diagonal: the halves do not match.',
                  'Folding along a line joining the midpoints of opposite sides: both halves lean the same way, they do not match.',
                  '0 lines of symmetry']),
        'pent': (['Les 5 côtés sont égaux.', 'Chaque axe va d’un sommet au milieu du côté opposé : 1 axe par sommet.',
                  '5 axes de symétrie'],
                 ['The 5 sides are equal.', 'Each line goes from a corner to the middle of the opposite side: 1 line per corner.',
                  '5 lines of symmetry']),
        'hex': (['3 axes passent par deux sommets opposés.', '3 axes joignent les milieux de deux côtés opposés.',
                 '3 + 3 = 6 axes de symétrie'],
                ['3 lines go through two opposite corners.', '3 lines join the midpoints of two opposite sides.',
                 '3 + 3 = 6 lines of symmetry']),
    }[key]
    if len(pts) % 2:
        # Triangles and the pentagon have no opposite corners: a fold goes from a corner to the
        # middle of the opposite side (no diagonals, no midpoint-to-midpoint folds).
        hint = ('Essaie de plier d’un sommet jusqu’au milieu du côté opposé, pour chaque sommet. '
                'Les deux moitiés se superposent-elles ? Il peut y en avoir 0.',
                'Try folding from a corner to the middle of the opposite side, for each corner. '
                'Do both halves match? There may be none.')
    else:
        hint = ('Essaie chaque pli possible : les diagonales et les lignes qui joignent les milieux des côtés. '
                'Les deux moitiés se superposent-elles ? Il peut y en avoir 0.',
                'Try every possible fold: the diagonals and the lines joining the midpoints of the sides. '
                'Do both halves match? There may be none.')
    return typed(('Combien d’axes de symétrie a cette figure ?', 'How many lines of symmetry does this shape have?'),
                 [axes], 'integer', hint, why, shape=c.shape())


def _dir_words(dx, dy):
    """dy > 0 = up. Returns (fr, en)."""
    parts_fr, parts_en = [], []
    if dx:
        parts_fr.append(f'{abs(dx)} carreau{"x" if abs(dx) > 1 else ""} vers la {"droite" if dx > 0 else "gauche"}')
        parts_en.append(f'{abs(dx)} square{"s" if abs(dx) > 1 else ""} {"right" if dx > 0 else "left"}')
    if dy:
        parts_fr.append(f'{abs(dy)} carreau{"x" if abs(dy) > 1 else ""} vers le {"haut" if dy > 0 else "bas"}')
        parts_en.append(f'{abs(dy)} square{"s" if abs(dy) > 1 else ""} {"up" if dy > 0 else "down"}')
    return ' et '.join(parts_fr), ' and '.join(parts_en)


def g6_translation_gen(level='easy'):
    """Translations on a grid: describe the arrow, tell translation from reflection, image of a point (169, 171)."""
    blue, green = I.SHADES[I.BLUE][2], I.SHADES[I.GREEN][2]
    if level == 'hard' and random.random() < 0.5:
        x, y = random.randint(0, 6), random.randint(0, 6)
        dx, dy = random.randint(-x if x else 1, 5), random.randint(-y if y else 1, 5)
        if dx == 0 and dy == 0:
            dx = 3
        w = _dir_words(dx, dy)
        nx, ny = x + dx, y + dy
        return typed((f'Le point A ({x}, {y}) glisse de {w[0]}. Quelles sont les coordonnées de son image ? (Écris x, y)',
                      f'Point A ({x}, {y}) slides {w[1]}. What are the coordinates of its image? (Write x, y)'),
                     [f'({nx}, {ny})', f'{nx}, {ny}', f'{nx},{ny}', f'({nx},{ny})'], 'coordinate',
                     ('Vers la droite : x augmente ; vers le haut : y augmente.', 'Right: x goes up; up: y goes up.'),
                     ([f'x : {x} {"+" if dx >= 0 else "−"} {abs(dx)} = {nx}', f'y : {y} {"+" if dy >= 0 else "−"} {abs(dy)} = {ny}', f'Image : ({nx}, {ny})'],
                      [f'x: {x} {"+" if dx >= 0 else "−"} {abs(dx)} = {nx}', f'y: {y} {"+" if dy >= 0 else "−"} {abs(dy)} = {ny}', f'Image: ({nx}, {ny})']))
    m = motif(random.randint(4, 5), 3, 3)
    mw, mh = _size(m)
    cols, rows = 11, 7
    if level == 'easy':
        if random.random() < 0.5:
            dx, dy = random.choice([-1, 1]) * random.randint(3, 6), 0
        else:
            dx, dy = 0, random.choice([-1, 1]) * random.randint(3, 4)
    else:
        dx, dy = random.choice([-1, 1]) * random.randint(2, 5), random.choice([-1, 1]) * random.randint(1, 3)
    while abs(dx) <= mw and abs(dy) <= mh:        # leave a gap between the two copies
        if dx:
            dx += 1 if dx > 0 else -1
        else:
            dy += 1 if dy > 0 else -1
    # place the motif so both copies fit (screen rows go down; dy > 0 means up)
    x0 = random.randint(max(0, -dx), cols - mw - max(0, dx))
    y0 = random.randint(max(0, dy), rows - mh - max(0, -dy))
    if level == 'medium' and random.random() < 0.5:
        # translation or reflection?
        is_tr = random.random() < 0.5
        img = {(x + dx, y - dy) for x, y in m} if is_tr else {(mw - 1 - x + dx, y - dy) for x, y in m}
        cells = _place(m, x0, y0, blue)
        cells.update({(x + x0, y + y0): green for x, y in img})
        correct = ('une translation', 'a translation') if is_tr else ('une réflexion', 'a reflection')
        return mc(('La figure bleue a été transformée en la figure verte. Par quelle transformation ?',
                   'The blue shape was transformed into the green shape. Which transformation was used?'),
                  correct, [('une translation', 'a translation'), ('une réflexion', 'a reflection'),
                            ('un agrandissement', 'an enlargement'), ('une réduction', 'a reduction'),
                            ('aucune : les figures sont différentes', 'none: the shapes are different')],
                  ('Une translation fait glisser la figure sans la retourner. Une réflexion la retourne comme dans un miroir.',
                   'A translation slides the shape without flipping it. A reflection flips it like a mirror.'),
                  (('La figure verte est la même, orientée de la même façon : elle a glissé (translation).',
                    'The green shape is the same and faces the same way: it slid (translation).') if is_tr else
                   ('La figure verte est retournée, comme dans un miroir : c’est une réflexion.',
                    'The green shape is flipped, like in a mirror: it is a reflection.')),
                  shape=I.grid(cols, rows, cell=20, cells=cells))
    cells = _place(m, x0, y0, blue)
    cells.update(_place(m, x0 + dx, y0 - dy, green))
    w = _dir_words(dx, dy)
    wrongs = [_dir_words(-dx, -dy), _dir_words(dx + (1 if dx > 0 else -1) if dx else 1, dy),
              _dir_words(dx, dy + (1 if dy > 0 else -1) if dy else 1), _dir_words(dy, dx) if dx != dy else _dir_words(dx * 2, dy),
              _dir_words(-dx, dy) if dx and dy else _dir_words(dx - (1 if dx > 0 else -1) if dx else 2, dy)]
    return mc(('La figure bleue a glissé jusqu’à la figure verte. Décris la **translation**.',
               'The blue shape slid onto the green shape. Describe the **translation**.'),
              w, wrongs,
              ('Choisis un coin de la figure bleue et compte les carreaux jusqu’au même coin de la figure verte.',
               'Pick one corner of the blue shape and count the squares to the same corner of the green shape.'),
              (f'Chaque carré a glissé de {w[0]}.', f'Every square slid {w[1]}.'),
              shape=I.grid(cols, rows, cell=20, cells=cells))


def _tile_panel(c, box, cells, color, size=3):
    I.draw_grid(c, box, size, size, cells={p: color for p in cells})


def g3_frieze_gen(level='easy'):
    """Friezes made by translation or reflection: what comes next? (167, 168, 169)"""
    m = motif(random.randint(3, 4), 3, 3)
    w, h = 3, 3
    mv = frozenset((w - 1 - x, y) for x, y in m)
    mh = frozenset((x, h - 1 - y) for x, y in m)
    rot = frozenset((w - 1 - x, h - 1 - y) for x, y in m)
    colors = [I.SHADES[I.BLUE][2], I.SHADES[I.AMBER][2]]
    if level == 'easy':
        seq = [(m, colors[0])] * 5
        rule = ('par translation : le même motif glisse et se répète', 'by translation: the same motif slides and repeats')
    elif level == 'medium':
        seq = [(m if k % 2 == 0 else mv, colors[0]) for k in range(5)]
        rule = ('par réflexion : chaque motif est le reflet du précédent', 'by reflection: each motif is the mirror image of the one before')
    else:
        seq = [(m if k % 2 == 0 else mh, colors[k % 2]) for k in range(5)]
        rule = ('par réflexion (miroir horizontal) et en alternant les couleurs', 'by reflection (horizontal mirror), alternating colours')
    shown = random.choice([3, 4])                 # so the answer is not always the first tile
    c = I.Canvas((shown + 1) * 62 + 8, 70, max_h=90, css_w='max-w-md')
    for k in range(shown):
        _tile_panel(c, (4 + k * 62, 4, 58, 58), seq[k][0], seq[k][1])
    c.rect(4 + shown * 62 + 2, 6, 54, 54, fill='#FFFFFF', stroke=I.PURPLE, sw=2, rx=6)
    c.text(4 + shown * 62 + 29, 42, '?', size=26, bold=True, color=I.PURPLE)
    ans_cells, ans_col = seq[shown]
    pool = [(m, colors[0]), (mv, colors[0]), (mh, colors[0]), (rot, colors[0]), (m, colors[1]), (mh, colors[1]), (mv, colors[1])]
    opts = [(ans_cells, ans_col)]
    for o in pool:
        if all(not (o[0] == p[0] and o[1] == p[1]) for p in opts):
            opts.append(o)
        if len(opts) == 5:
            break
    order = list(range(5))
    random.shuffle(order)
    cp, boxes = I.panels(5, 80, 70)
    for j, box in zip(order, boxes):
        _tile_panel(cp, box, opts[j][0], opts[j][1])
    i = order.index(0)
    return _letters_mc(('Cette frise suit une régularité. Quelle tuile vient ensuite ?', 'This frieze follows a pattern. Which tile comes next?'),
                       boxes, i,
                       {'easy': ('Compare chaque tuile avec la précédente : est-ce exactement le même motif, au même endroit ?',
                                 'Compare each tile with the one before: is it exactly the same pattern, in the same place?'),
                        'medium': ('Compare deux tuiles voisines : la deuxième est-elle retournée comme dans un miroir ?',
                                   'Compare two neighbouring tiles: is the second one flipped like in a mirror?'),
                        'hard': ('Vérifie deux choses à la fois : le motif (retourné ou non) et la couleur.',
                                 'Check two things at once: the pattern (flipped or not) and the colour.')}[level],
                       ((f'La frise est construite {rule[0]}. '
                         + ('Toutes les tuiles sont pareilles' if level == 'easy' else
                            f'Les tuiles se répètent toutes les 2 : la tuile suivante est pareille à la tuile n° {shown - 1}')
                         + f'. C’est la tuile {L5[i]}.'),
                        (f'The frieze is built {rule[1]}. '
                         + ('All the tiles are the same' if level == 'easy' else
                            f'The tiles repeat every 2: the next tile matches tile number {shown - 1}')
                         + f'. It is tile {L5[i]}.')),
                       [c.shape(), cp.shape()])


def g3_congruent_gen(level='easy'):
    """Congruent (isometric) figures: same shape and same size (166)."""
    blue = '#3B82F6'          # saturated: the coloured squares must stand out at phone size
    m = motif(5, 3, 3) if level != 'easy' else motif(4, 3, 3)
    if level == 'easy':
        same, how = m, ('elle est seulement déplacée', 'it is only moved')
    elif level == 'medium':
        same, how = _rot90(m), ('elle est tournée d’un quart de tour', 'it is turned a quarter turn')
    else:
        same, how = pick([(_rot90(_rot90(m)), ('elle est tournée d’un demi-tour', 'it is turned a half turn')),
                          (_mirror_v(m), ('elle est retournée comme dans un miroir', 'it is flipped like in a mirror')),
                          (_rot90(_mirror_h(m)), ('elle est retournée puis tournée', 'it is flipped and then turned'))])
    wrong = []
    big = _norm({(2 * x + a, 2 * y + b) for x, y in m for a in (0, 1) for b in (0, 1)})   # same shape, twice as big
    while len(wrong) < 3:
        cells = set(m)
        cells.discard(random.choice(list(cells)))
        free = [(x, y) for x in range(4) for y in range(4) if (x, y) not in cells and
                any((x + a, y + b) in cells for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        cells.add(random.choice(free))
        cand = _norm(cells)
        variants = {m, _rot90(m), _rot90(_rot90(m)), _rot90(_rot90(_rot90(m))), _mirror_v(m), _mirror_h(m),
                    _rot90(_mirror_v(m)), _rot90(_mirror_h(m))}
        if cand not in variants and cand not in wrong and _connected(cand):
            wrong.append(_rot90(cand) if level != 'easy' else cand)
    opts = [(same, 4), (big, 8)] + [(w, 4) for w in wrong]
    order = list(range(5))
    random.shuffle(order)
    # The model sits in the same picture as the options so every square has the same size.
    c, boxes = I.panels(6, 128, 128, cols=3, letters=[('Modèle', 'Model')] + L5, reflow=True)
    tiles = [(m, 4, blue)] + [(opts[j][0], opts[j][1], '#22C55E') for j in order]
    for k, ((cells, g, col), box) in enumerate(zip(tiles, boxes)):
        gw, gh = _size(cells)
        size = max(4, gw, gh) if g == 4 else max(gw, gh) + 1
        x0, y0, bw, bh = box
        cell = min(bw, bh) / 7
        span = size * cell
        I.draw_grid(c, (x0 + (bw - span) / 2, y0 + (bh - span) / 2, span, span), size, size,
                    cells=_place(cells, 0, 0, col), cell=cell)
    i = order.index(0)
    return _in_order(_letters_mc(('Quelle figure est **isométrique** au modèle (même forme et même taille) ?',
                        'Which shape is **congruent** to the model (same shape and same size)?'),
                       boxes, i,
                       ('Compte les carrés et compare la forme. On peut tourner ou retourner la figure, mais pas l’agrandir.',
                        'Count the squares and compare the shape. You may turn or flip it, but not make it bigger.'),
                       (f'La figure {L5[i]} a {len(m)} carrés placés comme ceux du modèle : {how[0]}. '
                        f'Elle a la même forme et la même taille. La grande figure a la bonne forme, mais elle est agrandie ; '
                        f'les autres n’ont pas la même forme.',
                        f'Shape {L5[i]} has {len(m)} squares arranged like the model’s: {how[1]}. '
                        f'It has the same shape and size. The big shape has the right form but is enlarged; '
                        f'the others do not have the same shape.'),
                       c.shape()))


# ── grid map & first-quadrant points ─────────────────────────────────────────

MAP_ICONS = [('🌳', 'l’arbre', 'the tree'), ('🏠', 'la maison', 'the house'), ('⭐', 'l’étoile', 'the star'),
             ('🐶', 'le chien', 'the dog'), ('🚗', 'la voiture', 'the car'), ('🍎', 'la pomme', 'the apple'),
             ('⚽', 'le ballon', 'the ball'), ('🌸', 'la fleur', 'the flower'), ('🐱', 'le chat', 'the cat')]


def _de(name):
    if name.startswith('le '):
        return 'du ' + name[3:]
    return 'de ' + name


def g3_grid_map_gen(level='easy'):
    """Locate squares on a plan (B3) and follow directions (133)."""
    cols, rows = (5, 4) if level == 'easy' else (6, 5)
    letters = 'ABCDEF'[:cols]
    icons = random.sample(MAP_ICONS, 6)
    spots = random.sample([(x, y) for x in range(cols) for y in range(rows)], 6)
    placed = {s: ic[0] for s, ic in zip(spots, icons)}
    name = lambda p: f'{letters[p[0]]}{p[1] + 1}'
    pic = I.grid(cols, rows, cell=30, col_labels=list(letters), row_labels=[str(r + 1) for r in range(rows)], icons=placed)
    if level == 'easy':
        k = random.randrange(6)
        p = spots[k]
        alts = [f'{letters[p[1]]}{p[0] + 1}' if p[1] < cols and p[0] < rows else None,
                *(name(q) for q in spots if q != p)]
        alts += [name(((p[0] + 1) % cols, p[1])), name((p[0], (p[1] + 1) % rows))]
        return mc((f'Dans quelle case se trouve {icons[k][1]} {icons[k][0]} ?', f'Which square is {icons[k][2]} {icons[k][0]} in?'),
                  name(p), alts,
                  ('Lis d’abord la lettre de la colonne, puis le chiffre de la ligne.', 'Read the column letter first, then the row number.'),
                  (f'{icons[k][0]} est dans la colonne {letters[p[0]]} et la ligne {p[1] + 1} : case {name(p)}.',
                   f'{icons[k][0]} is in column {letters[p[0]]} and row {p[1] + 1}: square {name(p)}.'),
                  shape=pic)
    label = lambda ic: (f'{ic[0]} {ic[1]}', f'{ic[0]} {ic[2]}')
    if level == 'medium':
        k = random.randrange(6)
        return mc((f'Qu’y a-t-il dans la case {name(spots[k])} ?', f'What is in square {name(spots[k])}?'),
                  label(icons[k]), [label(ic) for j, ic in enumerate(icons) if j != k],
                  ('Trouve la colonne (lettre), puis descends jusqu’à la ligne (chiffre).', 'Find the column (letter), then go down to the row (number).'),
                  (f'Colonne {letters[spots[k][0]]}, ligne {spots[k][1] + 1} : {icons[k][1]}.',
                   f'Column {letters[spots[k][0]]}, row {spots[k][1] + 1}: {icons[k][2]}.'),
                  shape=pic)
    for _ in range(200):
        s, t = random.sample(range(6), 2)
        dx, dy = spots[t][0] - spots[s][0], spots[s][1] - spots[t][1]     # dy > 0 = up the page
        if dx and dy:
            break
    w = _dir_words(dx, dy)
    w = (w[0].replace('carreaux', 'cases').replace('carreau', 'case'), w[1])
    return mc((f'Pars {_de(icons[s][1])} {icons[s][0]}. Avance de {w[0]}. Où arrives-tu ?',
               f'Start at {icons[s][2]} {icons[s][0]}. Move {w[1]}. Where do you end up?'),
              label(icons[t]), [label(ic) for j, ic in enumerate(icons) if j not in (s, t)],
              ('Avance une case à la fois avec ton doigt.', 'Move one square at a time with your finger.'),
              (f'De {name(spots[s])}, on arrive en {name(spots[t])} : {icons[t][1]}.',
               f'From {name(spots[s])} you reach {name(spots[t])}: {icons[t][2]}.'),
              shape=pic)


def cartesian_place_point_gen(level='easy'):
    """Which point is at (x, y)? First quadrant (135)."""
    size = {'easy': 5, 'medium': 7, 'hard': 9}[level]
    while True:
        x, y = random.randint(1, size - 1), random.randint(1, size - 1)
        if level == 'easy' or x != y:
            break
    if level == 'hard' or (level == 'medium' and random.random() < 0.5):
        # tap-to-place: the child puts the point on the grid themselves
        from ..widgets import place_point
        return place_point((f'Place le point ({x}, {y}) sur le quadrillage.', f'Place the point ({x}, {y}) on the grid.'), (x, y),
                           ('Pars de l’origine (0, 0) : avance d’abord sur l’axe horizontal (x), puis monte (y).',
                            'Start at the origin (0, 0): first move along the horizontal axis (x), then go up (y).'),
                           (f'Avance de {x} vers la droite, puis monte de {y}.', f'Go {x} to the right, then {y} up.'),
                           xmax=size, ymax=size)
    cands = [(y, x), (x + 2, y), (x, y + 2), (x - 2, y), (x, y - 2), (x + 2, y - 1), (x - 1, y + 2),
             (x + 2, y + 2), (x - 2, y - 2), (x + 1, y - 2), (x - 2, y + 1)]
    rest = [(a, b) for a in range(size) for b in range(size)]
    random.shuffle(rest)
    def far(p, q, strict):
        dx, dy = abs(p[0] - q[0]), abs(p[1] - q[1])
        if strict:
            return max(dx, dy) >= 2
        return not (dx == 1 and dy <= 1)          # never a neighbour to the left/right (same or next row)

    others = []
    for strict in (True, False):
        for p in cands + rest:
            # stay off the last grid line, so no point letter is clipped at the top or right edge;
            # no two points in neighbouring nodes: a letter (drawn up-right of its point) would sit
            # halfway to the neighbour and belong to either point.
            if len(others) == 4:
                break
            if (0 <= p[0] < size and 0 <= p[1] < size and p != (x, y) and p not in others
                    and all(far(p, q, strict) for q in others + [(x, y)])):
                others.append(p)
    pts = [(x, y)] + others
    random.shuffle(pts)
    names = {p: L5[k] for k, p in enumerate(pts)}
    correct = names[(x, y)]
    return _in_order(mc((f'Quel point a pour coordonnées ({x}, {y}) ?', f'Which point is at ({x}, {y})?'),
              correct, [l for l in L5 if l != correct],
              ('Le premier nombre se lit sur l’axe horizontal (x), le deuxième sur l’axe vertical (y).',
               'The first number is on the horizontal axis (x), the second on the vertical axis (y).'),
              (f'Avance de {x} vers la droite, puis monte de {y} : c’est le point {correct}.',
               f'Go {x} to the right, then {y} up: it is point {correct}.'),
              shape=I.grid(size, size, cell=24 if size < 9 else 20, axes_numbers=True, points=names)))
