"""
probability_plus.py — curriculum upgrade WP8 (probability), 2026-10.

Equally likely outcomes, comparing likelihoods, independence of trials,
variability, the 0–1 probability line, tree diagrams, experiments vs theory
(simulated in the generator), and listing the outcomes of a simple experiment.
"""
import random
from fractions import Fraction

from quiz import illustrations as I
from .kit import mc, typed, pick

L5 = list('ABCDE')
COLS = {'rouge': ('red', '#EF4444'), 'bleu': ('blue', '#3B82F6'), 'vert': ('green', '#22C55E'), 'jaune': ('yellow', '#FACC15')}
FEM_FR = {'rouge': 'rouge', 'bleu': 'bleue', 'vert': 'verte', 'jaune': 'jaune'}


def parts_fr(n, colour):
    """« 1 part verte », « 5 parts jaunes » — the colour agrees with « part(s) » (feminine)."""
    adj = FEM_FR[colour] + ('s' if n > 1 else '')
    return f'{n} part{"s" if n > 1 else ""} {adj}'


def hexof(name):
    return COLS[name][1]


def en(name):
    return COLS[name][0]


def _letters(prompt, i, hint, explanation, shape):
    return mc(prompt, L5[i], [x for x in L5 if x != L5[i]], hint, explanation, shape=shape)


# ── G3 · Equally likely ──────────────────────────────────────────────────────

def g3_equally_likely_gen(level='easy'):
    """Recognise equally likely outcomes: spinners, bags, fair objects (222)."""
    a, b = random.sample(list(COLS), 2)
    if level == 'easy':
        good = [a, b] * random.choice([1, 2, 3])
        # wrong spinners are clearly unequal (at least 2 : 1) so the answer is visible at a glance
        bads = [[a, a, a, b], [(a, 3), (b, 1)], [a, b, b], [(a, 1), (b, 2)], [(a, 1), (b, 3)], [a, a, b, a, a, b]]
        spins = [good] + random.sample(bads, 4)
        order = list(range(5))
        random.shuffle(order)
        c, boxes = I.panels(5, 100, 100)
        for j, box in zip(order, boxes):
            I.draw_spinner(c, box, [(hexof(s[0]), s[1]) if isinstance(s, tuple) else hexof(s) for s in spins[j]])
        i = order.index(0)
        return _letters((f'Sur quelle roulette le {a} et le {b} ont-ils **autant de chances** de sortir ?',
                         f'On which spinner do {en(a)} and {en(b)} have **the same chance**?'), i,
                        ('Compare la place occupée par chaque couleur : les deux couleurs doivent couvrir la même surface.',
                         'Compare how much room each colour takes: they must cover the same amount.'),
                        (f'Roulette {L5[i]} : le {a} et le {b} couvrent chacun la moitié.', f'Spinner {L5[i]}: {en(a)} and {en(b)} each cover half.'),
                        c.shape())
    if level == 'medium':
        n = random.randint(2, 5)
        good = [(hexof(a), n), (hexof(b), n)]
        bads = [[(hexof(a), n + 1), (hexof(b), n)], [(hexof(a), n), (hexof(b), n + 2)], [(hexof(a), 2 * n), (hexof(b), n)],
                [(hexof(a), n - 1 if n > 2 else n + 3), (hexof(b), n + 1)], [(hexof(a), 1), (hexof(b), n + 1)]]
        bags = [good] + random.sample(bads, 4)
        order = list(range(5))
        random.shuffle(order)
        c, boxes = I.panels(5, 100, 100)
        for j, box in zip(order, boxes):
            I.draw_bag(c, box, bags[j])
        i = order.index(0)
        return _letters((f'On tire une bille sans regarder. Dans quel sac a-t-on autant de chances de tirer une bille {FEM_FR[a]} qu’une bille {FEM_FR[b]} ?',
                         f'You pick a marble without looking. Which bag gives the same chance of {en(a)} and {en(b)}?'), i,
                        ('Compte les billes de chaque couleur : il en faut autant.', 'Count the marbles of each colour: there must be the same number.'),
                        (f'Sac {L5[i]} : {n} billes {FEM_FR[a]}s et {n} billes {FEM_FR[b]}s.', f'Bag {L5[i]}: {n} {en(a)} and {n} {en(b)} marbles.'),
                        c.shape())
    correct = pick([('un dé à 6 faces bien équilibré (quel nombre sort)', 'a fair six-sided die (which number comes up)'),
                    ('une pièce de monnaie (pile ou face)', 'a coin (heads or tails)'),
                    ('un cube dont chaque face a une couleur différente', 'a cube with a different colour on each face')])
    wrong = [('une punaise lancée (pointe en haut ou en bas)', 'a thumbtack tossed (point up or down)'),
             ('un long bloc rectangulaire (sur quelle face il tombe)', 'a long rectangular block (which face it lands on)'),
             ('une roulette dont le rouge occupe les trois quarts', 'a spinner that is three-quarters red'),
             ('un sac avec 5 billes rouges et 1 bleue', 'a bag with 5 red marbles and 1 blue'),
             ('un verre en plastique lancé (debout, à l’envers ou couché)', 'a plastic cup tossed (upright, upside down or on its side)')]
    return mc(('Avec quel objet chaque résultat a-t-il **autant de chances** de sortir ?',
               'With which object does every result have **the same chance** (equally likely)?'),
              correct, wrong,
              ('Chaque résultat a autant de chances quand l’objet est symétrique ou que chaque possibilité occupe la même place.',
               'Outcomes are equally likely when the object is symmetrical or every possibility takes the same room.'),
              (f'{correct[0].capitalize()} : chaque résultat a la même chance, grâce à sa symétrie.',
               f'{correct[1].capitalize()}: every result has the same chance, thanks to its symmetry.'))


# ── G4 · Compare likelihoods ─────────────────────────────────────────────────

def g4_compare_likelihood_gen(level='easy'):
    """More / less / equally likely; compare two bags (226, 231)."""
    if level == 'easy':
        a, b, c3 = random.sample(list(COLS), 3)
        na, nb = random.choice([(3, 1), (1, 3), (2, 2), (4, 2), (2, 4), (3, 3), (5, 1), (1, 2)])
        sectors = [a] * na + [b] * nb + [c3]
        random.shuffle(sectors)
        if na > nb:
            k = 0
        elif na < nb:
            k = 1
        else:
            k = 2
        opts = [(f'Le {a} est plus probable que le {b}.', f'{en(a).capitalize()} is more likely than {en(b)}.'),
                (f'Le {a} est moins probable que le {b}.', f'{en(a).capitalize()} is less likely than {en(b)}.'),
                (f'Le {a} et le {b} sont également probables.', f'{en(a).capitalize()} and {en(b)} are equally likely.'),
                (f'Le {a} est impossible.', f'{en(a).capitalize()} is impossible.'),
                (f'Le {b} est certain.', f'{en(b).capitalize()} is certain.')]
        correct = opts[k]
        count_fb = (f'Count the parts: {na} {en(a)}, {nb} {en(b)}.', f'Compte les parts : {parts_fr(na, a)}, {parts_fr(nb, b)}.')
        fbs = [count_fb, count_fb, count_fb,
               (f'There is at least one {en(a)} part: it can come up.', f'Il y a au moins une part {FEM_FR[a]} : le {a} peut sortir.'),
               (f'The spinner has other colours than {en(b)}: it is not certain.', f'La roulette a d’autres couleurs que le {b} : ce n’est pas certain.')]
        return mc(('Les parts de cette roulette sont toutes de la même taille. Que peut-on dire ?',
                   'All the parts of this spinner are the same size. What can we say?'),
                  correct, [(o, 'wrong_comparison', *fbs[j]) for j, o in enumerate(opts) if j != k],
                  ('Compte les parts de chaque couleur.', 'Count the parts of each colour.'),
                  (f'{parts_fr(na, a)}, {parts_fr(nb, b)} : {correct[0][0].lower()}{correct[0][1:]}',
                   f'{na} {en(a)} part{"s" if na > 1 else ""}, {nb} {en(b)} part{"s" if nb > 1 else ""}: {correct[1][0].lower()}{correct[1][1:]}'),
                  shape=I.spinner([hexof(s) for s in sectors]))
    if level == 'medium':
        names = random.sample(list(COLS), 3)
        counts = random.sample(range(1, 8), 3)
        best = names[counts.index(max(counts))]
        bag = I.bag([(hexof(n), c) for n, c in zip(names, counts)])
        left = [x for x in COLS if x not in names]
        opts = [(f'une bille {FEM_FR[n]}', f'a {en(n)} marble') for n in names] + \
               [(f'une bille {FEM_FR[left[0]]}', f'a {en(left[0])} marble'), ('toutes les couleurs ont la même chance', 'all colours have the same chance')]
        correct = (f'une bille {FEM_FR[best]}', f'a {en(best)} marble')
        fb = {o: (f'There are {c} {en(n)} marbles, fewer than {en(best)}.', f'Il y a {c} billes {FEM_FR[n]}s, moins que de {FEM_FR[best]}s.')
              for o, n, c in zip(opts, names, counts)}
        fb[opts[3]] = (f'There is no {en(left[0])} marble in the bag.', f'Il n’y a aucune bille {FEM_FR[left[0]]} dans le sac.')
        fb[opts[4]] = ('The colours do not have the same number of marbles.', 'Les couleurs n’ont pas le même nombre de billes.')
        return mc(('On tire une bille sans regarder. Quel résultat est **le plus probable** ?', 'You pick a marble without looking. Which result is **most likely**?'),
                  correct, [(o, 'wrong_colour', *fb[o]) for o in opts if o != correct],
                  ('La couleur qui a le plus de billes a le plus de chances.', 'The colour with the most marbles has the best chance.'),
                  (f'Il y a {max(counts)} billes {FEM_FR[best]}s : c’est la couleur la plus nombreuse.', f'There are {max(counts)} {en(best)} marbles: the largest number.'),
                  shape=bag)
    # hard — which bag gives the better chance of red?
    pairs = [((2, 3), (3, 6)), ((3, 4), (4, 8)), ((1, 4), (2, 4)), ((2, 5), (4, 10)), ((3, 5), (5, 10)), ((1, 3), (2, 6)),
             ((2, 4), (3, 6)), ((4, 5), (6, 10)), ((1, 2), (3, 8))]
    (ra, ta), (rb, tb) = pick(pairs)
    if random.random() < 0.5:
        (ra, ta), (rb, tb) = (rb, tb), (ra, ta)
    pa, pb = Fraction(ra, ta), Fraction(rb, tb)
    k = 0 if pa > pb else 1 if pb > pa else 2
    opts = [('Le sac A', 'Bag A'), ('Le sac B', 'Bag B'), ('Les deux sacs donnent la même chance', 'Both bags give the same chance'),
            ('Aucun : on ne peut jamais tirer de rouge', 'Neither: red can never be picked'),
            ('On ne peut pas comparer : c’est le hasard', 'You cannot compare: it is just luck')]
    # Feedback on each wrong option; « more red marbles = better » is the misconception
    # attached to the bag that has more red marbles when it is not the answer.
    more_red = 0 if ra > rb else 1 if rb > ra else None
    fb = {}
    for j, (lab, tot_j, red_j) in enumerate((('A', ta, ra), ('B', tb, rb))):
        if j == more_red:
            fb[j] = (f'Bag {lab} has more red marbles, but also more marbles in all: compare the fractions, not the counts.',
                     f'Le sac {lab} a plus de billes rouges, mais aussi plus de billes en tout : compare les fractions, pas les nombres.')
        else:
            fb[j] = (f'Bag {lab}: {red_j} red out of {tot_j}. Compare this fraction with the other bag’s.',
                     f'Sac {lab} : {red_j} rouge{"s" if red_j > 1 else ""} sur {tot_j}. Compare cette fraction avec celle de l’autre sac.')
    fb[2] = ('Write each bag’s fraction of red marbles: they are not equal.', 'Écris la fraction de billes rouges de chaque sac : elles ne sont pas égales.')
    fb[3] = ('Both bags contain red marbles, so red can be picked.', 'Les deux sacs contiennent des billes rouges : on peut en tirer une.')
    fb[4] = ('Luck decides one draw, but the fractions tell which bag gives the better chance.',
             'Le hasard décide d’un tirage, mais les fractions disent quel sac donne la meilleure chance.')
    c, boxes = I.panels(2, 140, 130)
    I.draw_bag(c, boxes[0], [(hexof('rouge'), ra), (hexof('bleu'), ta - ra)])
    I.draw_bag(c, boxes[1], [(hexof('rouge'), rb), (hexof('bleu'), tb - rb)])
    return mc(('Dans quel sac a-t-on **la meilleure chance** de tirer une bille rouge ?', 'Which bag gives **the better chance** of picking a red marble?'),
              opts[k], [(o, 'wrong_comparison', *fb[j]) for j, o in enumerate(opts) if j != k],
              ('Compare la fraction de billes rouges dans chaque sac, pas seulement leur nombre.', 'Compare the fraction of red marbles in each bag, not just how many.'),
              (f'Sac A : {ra}/{ta} ; sac B : {rb}/{tb}. ' + ('Le sac A l’emporte.' if k == 0 else 'Le sac B l’emporte.' if k == 1 else 'Les deux fractions sont égales.'),
               f'Bag A: {ra}/{ta}; bag B: {rb}/{tb}. ' + ('Bag A wins.' if k == 0 else 'Bag B wins.' if k == 1 else 'Both fractions are equal.')),
              shape=c.shape())


# ── G4 · Independence of trials ──────────────────────────────────────────────

def g4_independence_gen(level='easy'):
    """Each new trial ignores the earlier ones (223)."""
    name = pick(['Léa', 'Samuel', 'Inès', 'Noah', 'Maya', 'Félix'])
    k = random.randint(3, 6)
    # « pile » is tails and « face » is heads. Each setup: (prompt, right, wrong, hint, explanation)
    setups = [
        ((f'{name} lance une pièce de monnaie {k} fois de suite et obtient **pile** chaque fois. Au lancer suivant…',
          f'{name} tosses a coin {k} times in a row and gets **tails** every time. On the next toss…'),
         ('pile et face ont toujours autant de chances', 'heads and tails still have the same chance'),
         [('face a plus de chances, c’est son tour', 'heads is more likely, it is its turn'),
          ('pile a plus de chances, la série va continuer', 'tails is more likely, the streak will go on'),
          ('face va sortir à coup sûr', 'heads will surely come up'), ('pile ne peut plus sortir', 'tails can no longer come up')],
         ('Avant le premier lancer, combien de côtés la pièce avait-elle ? Et maintenant ? Qu’est-ce qui a changé ?',
          'Before the first toss, how many sides did the coin have? And now? What has changed?'),
         ('Chaque lancer est indépendant : pile et face ont toujours 1 chance sur 2.',
          'Each toss is independent: heads and tails still have a 1 in 2 chance each.')),
        ((f'{name} lance un dé équilibré {k * 2} fois et n’obtient jamais de 6. Au lancer suivant, le 6…',
          f'{name} rolls a fair die {k * 2} times and never gets a 6. On the next roll, a 6…'),
         ('a toujours 1 chance sur 6', 'still has a 1 in 6 chance'),
         [('est plus probable, il doit bientôt sortir', 'is more likely, it is due'), ('va sortir à coup sûr', 'will surely come up'),
          ('est impossible, le dé ne fait pas de 6', 'is impossible, the die does not roll 6s'), ('a 1 chance sur 2', 'has a 1 in 2 chance')],
         ('Combien de faces montrent un 6 sur le dé, avant le 1er lancer ? Et maintenant ? Qu’est-ce qui a changé ?',
          'How many faces show a 6 on the die before the 1st roll? And now? What has changed?'),
         ('Chaque lancer est indépendant : le 6 a toujours 1 chance sur 6.',
          'Each roll is independent: a 6 still has a 1 in 6 chance.')),
        ((f'Une roulette a 2 parts égales, rouge et bleue. Elle s’arrête {k} fois de suite sur le rouge. Au tour suivant…',
          f'A spinner has 2 equal parts, red and blue. It lands on red {k} times in a row. On the next spin…'),
         ('le rouge et le bleu ont toujours autant de chances', 'red and blue still have the same chance'),
         [('le bleu est plus probable', 'blue is more likely'), ('le rouge est plus probable', 'red is more likely'),
          ('le bleu va sortir à coup sûr', 'blue will surely come up'), ('la roulette est sûrement brisée', 'the spinner must be broken')],
         ('Regarde les parts de la roulette avant le premier tour, puis maintenant. Qu’est-ce qui a changé ?',
          'Look at the spinner’s parts before the first spin, then now. What has changed?'),
         ('Chaque tour est indépendant : le rouge et le bleu ont toujours 1 chance sur 2.',
          'Each spin is independent: red and blue still have a 1 in 2 chance each.')),
        ((f'Un sac contient 1 bille rouge et 1 bille bleue. {name} tire une bille, la regarde, puis **la remet** dans le sac. '
          f'{name} a tiré la rouge {k} fois. Au tirage suivant…',
          f'A bag holds 1 red and 1 blue marble. {name} picks one, looks, then **puts it back**. Red came out {k} times. On the next pick…'),
         ('la bille rouge et la bille bleue ont toujours autant de chances', 'the red and the blue marble still have the same chance'),
         [('la bille bleue est plus probable', 'the blue marble is more likely'), ('la bille rouge est plus probable', 'the red marble is more likely'),
          ('la bille bleue va sortir à coup sûr', 'the blue marble will surely come out'), ('la bille rouge ne peut plus sortir', 'the red marble can no longer come out')],
         ('Recompte les billes : après avoir remis la bille, qu’y a-t-il dans le sac ? Compare avec le début.',
          'Count the marbles again: after putting the marble back, what is in the bag? Compare with the start.'),
         ('Avec remise, chaque tirage est indépendant : la rouge et la bleue ont toujours 1 chance sur 2.',
          'When the marble is put back, each pick is independent: red and blue still have a 1 in 2 chance each.')),
    ]
    if level == 'hard' and random.random() < 0.35:
        # which situation really changes the chances? (with vs without putting back)
        r = random.randint(2, 4)
        return mc(('Dans quelle situation les chances du tirage ou du lancer suivant **changent-elles** ?',
                   'In which situation do the chances of the next pick or throw **change**?'),
                  (f'On tire une bille d’un sac de {r} rouges et {r} bleues, et on ne la remet pas.',
                   f'You pick a marble from a bag of {r} red and {r} blue, and do not put it back.'),
                  [((f'On tire une bille d’un sac de {r} rouges et {r} bleues, puis on la remet.',
                     f'You pick a marble from a bag of {r} red and {r} blue, then put it back.'), 'independence',
                    'The marble goes back: the bag is the same as before.', 'La bille est remise : le sac est le même qu’avant.'),
                   (('On lance une pièce après 5 piles de suite.', 'You toss a coin after 5 tails in a row.'), 'gambler_fallacy',
                    'The coin is the same: still 2 sides.', 'La pièce est la même : toujours 2 côtés.'),
                   (('On lance un dé après trois 6 de suite.', 'You roll a die after three 6s in a row.'), 'gambler_fallacy',
                    'The die is the same: still one face with a 6 out of 6.', 'Le dé est le même : toujours une face 6 sur 6.'),
                   (('On fait tourner une roulette après 4 rouges de suite.', 'You spin a spinner after 4 reds in a row.'), 'gambler_fallacy',
                    'The spinner’s parts have not changed.', 'Les parts de la roulette n’ont pas changé.')],
                  ('Pour chaque situation, demande-toi : l’objet (sac, pièce, dé, roulette) est-il le même qu’avant ?',
                   'For each situation, ask yourself: is the object (bag, coin, die, spinner) the same as before?'),
                  ('Une pièce, un dé ou une roulette restent les mêmes après un lancer, et une bille remise laisse le sac '
                   'comme avant : les chances ne changent pas. Sans remise, le sac a une bille de moins : les chances changent.\n'
                   'Réponse : le tirage sans remise.',
                   'A coin, a die or a spinner stay the same after a throw, and a marble put back leaves the bag as before: '
                   'the chances do not change. Without putting back, the bag has one marble less: the chances change.\n'
                   'Answer: the pick without putting back.'))
    if level == 'hard' and random.random() < 0.5:
        # contrast: without putting back, the chances DO change
        r = random.randint(3, 5)
        return mc((f'Un sac contient {r} billes rouges et {r} billes bleues. {name} tire une bille rouge et **ne la remet pas**. Au tirage suivant…',
                   f'A bag holds {r} red and {r} blue marbles. {name} picks a red marble and **does not put it back**. On the next pick…'),
                  ('le bleu est maintenant un peu plus probable', 'blue is now a little more likely'),
                  [(('rouge et bleu ont toujours autant de chances', 'red and blue still have the same chance'), 'no_change',
                    'The red marble was NOT put back: the bag has changed.', 'La bille rouge n’a PAS été remise : le sac a changé.'),
                   (('le rouge est maintenant plus probable', 'red is now more likely'), 'wrong_direction',
                    'There is one red marble less, not more.', 'Il y a une bille rouge de moins, pas de plus.'),
                   (('le bleu va sortir à coup sûr', 'blue will surely come out'), 'certainty',
                    'Red marbles are still in the bag.', 'Il reste des billes rouges dans le sac.'),
                   (('le rouge ne peut plus sortir', 'red can no longer come out'), 'certainty',
                    'Only one red marble was taken out: others are left.', 'Une seule bille rouge est sortie : il en reste d’autres.')],
                  ('Recompte les billes : combien de rouges et de bleues reste-t-il dans le sac ?', 'Count the marbles again: how many red and blue are left in the bag?'),
                  (f'Il reste {r - 1} rouges et {r} bleues : le bleu a un peu plus de chances.',
                   f'There are {r - 1} red and {r} blue left: blue has a slightly better chance.'))
    prompt, right, wrong, hint, why = pick(setups[:2] if level == 'easy' else setups)
    fb = ('Each new try starts from the same coin, die, spinner or bag: earlier results do not change the chances.',
          'Chaque nouvel essai part du même objet : les résultats d’avant ne changent pas les chances.')
    return mc(prompt, right, [(w, 'gambler_fallacy', *fb) for w in wrong], hint, why)


# ── G4 · Variability ─────────────────────────────────────────────────────────

def g4_variability_gen(level='easy'):
    """Results of a chance experiment vary (221)."""
    n = random.choice([20, 24, 25, 30])
    t = random.choice([10, 12, 20])
    hp, tf = t // 2 + 2, t - t // 2 - 2          # a possible (pile, face) split
    # « pile » = tails, « face » = heads. Each item: (prompt, right, wrong, hint, explanation)
    items = [
        ((f'Les {n} élèves d’une classe lancent chacun un dé {t} fois et comptent leurs 6. Que peut-on prévoir ?',
          f'Each of the {n} students in a class rolls a die {t} times and counts the 6s. What can we predict?'),
         ('Il est très probable que les élèves n’aient pas tous le même nombre de 6.', 'Students will very likely not all get the same number of 6s.'),
         [('Tous les élèves auront sûrement exactement le même nombre de 6.', 'Every student will surely get exactly the same number of 6s.'),
          (f'Chaque élève aura sûrement exactement {t // 6 if t % 6 == 0 else 2} six.', f'Every student will surely get exactly {t // 6 if t % 6 == 0 else 2} sixes.'),
          ('Personne n’aura de 6.', 'Nobody will get a 6.'), ('Tout le monde n’aura que des 6.', 'Everyone will get only 6s.')],
         ('Chaque élève lance son propre dé : ses résultats ne dépendent pas de ceux des autres.',
          'Each student rolls their own die: their results do not depend on the others’.'),
         (f'Les résultats varient d’un élève à l’autre : avec {n} élèves, il est très probable qu’ils n’aient pas tous le même nombre de 6 '
          '(ce n’est pas garanti, mais presque).',
          f'Results vary from one student to the next: with {n} students, they will very likely not all get the same number of 6s '
          '(not guaranteed, but almost).')),
        ((f'Tu lances une pièce {t} fois. Lequel de ces résultats est **possible** ?', f'You toss a coin {t} times. Which of these results is **possible**?'),
         (f'{hp} piles et {tf} faces', f'{hp} tails and {tf} heads'),
         [(f'{t + 1} piles', f'{t + 1} tails'), (f'{t // 2} piles et {t // 2 + 3} faces', f'{t // 2} tails and {t // 2 + 3} heads'),
          (f'{t} piles et {t} faces', f'{t} tails and {t} heads'), ('0 pile et 0 face', '0 tails and 0 heads')],
         (f'Le nombre de piles plus le nombre de faces doit donner exactement {t} lancers.',
          f'The number of tails plus the number of heads must make exactly {t} tosses.'),
         (f'{hp} + {tf} = {t} : c’est possible en {t} lancers. Les autres choix ne donnent pas {t} lancers en tout.',
          f'{hp} + {tf} = {t}: that is possible in {t} tosses. The other choices do not add up to {t} tosses.')),
        ((f'Lucas et Zoé tournent chacun la même roulette (moitié rouge, moitié bleue) {t} fois. Lucas obtient {t // 2 + 1} rouges. Zoé…',
          f'Lucas and Zoé each spin the same spinner (half red, half blue) {t} times. Lucas gets {t // 2 + 1} reds. Zoé…'),
         ('peut obtenir un autre nombre de rouges', 'may get a different number of reds'),
         [(f'obtiendra sûrement {t // 2 + 1} rouges aussi', f'will surely get {t // 2 + 1} reds too'),
          (f'obtiendra sûrement exactement {t // 2} rouges', f'will surely get exactly {t // 2} reds'),
          ('ne peut pas obtenir de rouge', 'cannot get any red'), ('obtiendra seulement du bleu', 'will get only blue')],
         ('Zoé fait ses propres tours : ses résultats ne dépendent pas de ceux de Lucas.',
          'Zoé does her own spins: her results do not depend on Lucas’s.'),
         ('Zoé fait ses propres tours, donc elle peut obtenir un autre nombre de rouges : le hasard fait varier les résultats.',
          'Zoé does her own spins, so she may get a different number of reds: chance makes results vary.')),
    ]
    prompt, right, wrong, hint, why = pick(items[:2] if level == 'easy' else items)
    return mc(prompt, right, wrong, hint, why)


# ── G5 · The 0–1 probability line ────────────────────────────────────────────

def g5_probability_line_gen(level='easy'):
    """A probability lies between 0 and 1: place an event on the line (232, 225)."""
    spots = [Fraction(0), Fraction(1, 4), Fraction(1, 2), Fraction(3, 4), Fraction(1)] if level != 'hard' else \
            [Fraction(0), Fraction(1, 5), Fraction(1, 2), Fraction(4, 5), Fraction(1)]
    p = pick(spots)
    total = p.denominator * random.choice([1, 2]) if p not in (0, 1) else random.choice([4, 5, 6])
    red = int(p * total)
    other = pick(['bleu', 'vert', 'jaune'])
    contents = [(hexof('rouge'), red), (hexof(other), total - red)]
    word = {Fraction(0): ('impossible', 'impossible'), Fraction(1): ('certain', 'certain'),
            Fraction(1, 2): ('une chance sur deux', 'an even chance')}.get(p, ('peu probable' if p < Fraction(1, 2) else 'très probable',
                                                                              'unlikely' if p < Fraction(1, 2) else 'very likely'))
    i = spots.index(p)
    pics = [I.bag([c for c in contents if c[1]]), I.prob_line([(float(v), L5[k]) for k, v in enumerate(spots)])]
    return _letters(('On tire une bille sans regarder. Où places-tu l’événement « tirer une bille rouge » sur la droite des probabilités ?',
                     'You pick a marble without looking. Where does the event “picking a red marble” go on the probability line?'), i,
                    ('0 = impossible, 1 = certain, ½ = une chance sur deux. Compare le nombre de billes rouges au nombre total.',
                     '0 = impossible, 1 = certain, ½ = an even chance. Compare the red marbles with the total.'),
                    (f'{red} rouge{"s" if red > 1 else ""} sur {total} : probabilité {red}/{total} → point {L5[i]} ({word[0]}).',
                     f'{red} red out of {total}: probability {red}/{total} → point {L5[i]} ({word[1]}).'),
                    pics)


# ── G5 · Tree diagrams ───────────────────────────────────────────────────────

TREES = [
    ((('pile', 'tails'), ('face', 'heads')), [(str(k), str(k)) for k in range(1, 7)],
     ('On lance une pièce, puis un dé.', 'You toss a coin, then roll a die.')),
    ((('chandail rouge', 'red top'), ('chandail bleu', 'blue top'), ('chandail vert', 'green top')),
     [('jupe', 'skirt'), ('short', 'shorts'), ('pantalon', 'trousers')],
     ('Mia choisit un chandail, puis un vêtement pour le bas (jupe, short ou pantalon).',
      'Mia picks a top, then something for the bottom (skirt, shorts or trousers).')),
    ((('pâtes', 'pasta'), ('pizza', 'pizza')), [('pomme', 'apple'), ('yogourt', 'yogurt'), ('biscuit', 'cookie'), ('raisins', 'grapes')],
     ('Au dîner, on choisit un plat, puis un dessert.', 'At lunch you pick a main, then a dessert.')),
    ((('rouge', 'red'), ('bleu', 'blue')), [('A', 'A'), ('B', 'B'), ('C', 'C')],
     ('On tourne une roulette rouge/bleu, puis on tire une carte A, B ou C.', 'You spin a red/blue spinner, then draw card A, B or C.')),
]


def g5_tree_diagram_gen(level='easy'):
    """Count outcomes with a tree diagram (230)."""
    first, second, story = pick(TREES)
    if level == 'easy':
        n = len(first) * len(second)
        return typed((f'{story[0]} Combien de résultats possibles y a-t-il en tout ?', f'{story[1]} How many possible outcomes are there in all?'),
                     [n], 'integer',
                     ('Compte les bouts de branches à droite de l’arbre.', 'Count the branch ends on the right of the tree.'),
                     ([f'{len(first)} branches au premier choix ; chacune se divise en {len(second)} branches.',
                       f'{len(first)} × {len(second)} = {n} bouts de branches', f'{n} résultats'],
                      [f'{len(first)} branches for the first choice; each splits into {len(second)} branches.',
                       f'{len(first)} × {len(second)} = {n} branch ends', f'{n} outcomes']),
                     shape=I.tree_diagram(first, second))
    if level == 'medium':
        i, j = random.randrange(len(first)), random.randrange(len(second))
        return mc((f'{story[0]} Une étiquette de l’arbre est cachée. Laquelle manque ?', f'{story[1]} One label of the tree is hidden. Which one is missing?'),
                  second[j],
                  [(s, 'already_shown', 'This label is already on the other branches of the same level.',
                    'Cette étiquette est déjà sur les autres branches du même étage.') for s in second if s != second[j]]
                  + [(f, 'wrong_level', 'That is a first-choice label: the hidden one is a second choice.',
                      'C’est une étiquette du premier choix : celle qui manque est un deuxième choix.') for f in (first[0], first[-1])]
                  + [(('rien', 'nothing'), 'missing_branch', 'Every first-choice branch has the same second-choice branches.',
                      'Chaque branche du premier choix porte les mêmes branches du deuxième choix.')],
                  ('Chaque branche du premier choix porte les mêmes possibilités au deuxième choix.', 'Every first-choice branch carries the same second-choice options.'),
                  (f'Les autres branches montrent {", ".join(s[0] for s in second)} : il manque « {second[j][0]} ».',
                   f'The other branches show {", ".join(s[1] for s in second)}: “{second[j][1]}” is missing.'),
                  shape=I.tree_diagram(first, second, hide=(i, j)))
    a, b, c = random.randint(2, 4), random.randint(2, 5), random.randint(2, 3)
    if random.random() < 0.5:
        return typed((f'Un restaurant propose {a} entrées, {b} plats et {c} desserts. Combien de repas différents (une entrée, un plat, un dessert) peut-on composer ?',
                      f'A restaurant offers {a} starters, {b} mains and {c} desserts. How many different meals (one of each) can you make?'),
                     [a * b * c], 'integer',
                     ('Imagine un arbre à trois étages : multiplie le nombre de choix à chaque étage.', 'Picture a three-level tree: multiply the number of choices at each level.'),
                     ([f'Chaque entrée va avec {b} plats : {a} × {b} = {a * b} paires.',
                       f'Chaque paire va avec {c} desserts : {a * b} × {c} = {a * b * c}', f'{a * b * c} repas'],
                      [f'Each starter goes with {b} mains: {a} × {b} = {a * b} pairs.',
                       f'Each pair goes with {c} desserts: {a * b} × {c} = {a * b * c}', f'{a * b * c} meals']))
    return typed((f'On lance une pièce, puis on tire une carte parmi {b + 2} cartes numérotées. Combien de résultats possibles ?',
                  f'You toss a coin, then draw one of {b + 2} numbered cards. How many possible outcomes?'),
                 [2 * (b + 2)], 'integer',
                 ('Chaque côté de la pièce peut aller avec chaque carte.', 'Each side of the coin can go with each card.'),
                 ([f'2 côtés × {b + 2} cartes : chaque côté se combine avec {b + 2} cartes.',
                   f'2 × {b + 2} = {2 * (b + 2)}', f'{2 * (b + 2)} résultats'],
                  [f'2 sides × {b + 2} cards: each side combines with {b + 2} cards.',
                   f'2 × {b + 2} = {2 * (b + 2)}', f'{2 * (b + 2)} outcomes']))


# ── G5 · Experiments, predictions and theory (simulated here) ────────────────

def _spin(weights, n):
    names = list(weights)
    return [random.choices(names, weights=[weights[k] for k in names])[0] for _ in range(n)]


# Simulation runner specs (partials/simulator.html): the child can try the experiment; the answer never
# depends on their trials.
COIN = {'kind': 'coin', 'label_fr': 'une pièce équilibrée', 'label_en': 'a fair coin', 'batches': [10, 100],
        'outcomes': [{'fr': 'Pile', 'en': 'Tails', 'color': '#2563EB', 'w': 1}, {'fr': 'Face', 'en': 'Heads', 'color': '#D97706', 'w': 1}]}
DIE = {'kind': 'die', 'label_fr': 'un dé équilibré', 'label_en': 'a fair die', 'batches': [6, 60, 600],
       'outcomes': [{'fr': str(k), 'en': str(k), 'color': c, 'w': 1}
                    for k, c in zip(range(1, 7), ['#EF4444', '#D97706', '#16A34A', '#0891B2', '#2563EB', '#9333EA'])]}


def _sim(spec, q):
    q['simulator'] = spec
    return q


def g5_simulation_gen(level='easy'):
    """Prediction vs result, record results, experimental vs theoretical (224, 227, 228, 234, 235)."""
    if level == 'easy':
        t = random.choice([10, 20])
        spread = 2 if t == 10 else 3                 # ±2 on 10 tosses, ±3 on 20: gaps that really happen often
        got = random.choice([x for x in range(t // 2 - spread, t // 2 + spread + 1) if x != t // 2])
        gap = abs(got - t // 2)
        gap_fr = 'un petit écart' if gap == 1 else 'un écart'
        gap_en = 'a small gap' if gap == 1 else 'a gap'
        # « pile » = tails
        return _sim(COIN, mc((f'Avant de lancer une pièce {t} fois, Jade prédit {t // 2} piles. Elle obtient {got} piles. Que peut-on dire ?',
                   f'Before tossing a coin {t} times, Jade predicts {t // 2} tails. She gets {got} tails. What can we say?'),
                  ('Un résultat peut être différent de la prédiction : c’est le hasard.', 'A result can differ from the prediction: that is chance.'),
                  [(('La pièce est sûrement truquée.', 'The coin must be rigged.'), 'over_conclusion',
                    'A gap like this happens often with a fair coin: it does not prove the coin is rigged.',
                    'Un écart comme celui-ci arrive souvent avec une pièce équilibrée : il ne prouve pas que la pièce est truquée.'),
                   (('Jade a sûrement mal compté.', 'Jade must have counted wrong.'), 'over_conclusion',
                    'Nothing says she counted wrong: chance alone explains the gap.',
                    'Rien ne dit qu’elle a mal compté : le hasard suffit à expliquer l’écart.'),
                   ((f'Il fallait obtenir exactement {t // 2} piles.', f'She had to get exactly {t // 2} tails.'), 'certainty',
                    f'{t // 2} is the most likely number, not a sure one.', f'{t // 2} est le nombre le plus probable, pas un résultat certain.'),
                   (('Sa prédiction était impossible.', 'Her prediction was impossible.'), 'certainty',
                    f'Getting {t // 2} tails is possible; it just did not happen this time.',
                    f'Obtenir {t // 2} piles est possible ; ce n’est simplement pas arrivé cette fois.')],
                  (f'Si Jade relançait la pièce {t} fois, obtiendrait-elle sûrement le même nombre de piles ?',
                   f'If Jade tossed the coin {t} times again, would she surely get the same number of tails?'),
                  ([f'Prédiction : {t // 2} piles (la moitié de {t}). Résultat : {got} piles, {gap_fr} de {gap}.',
                    f'Avec seulement {t} lancers, un écart comme celui-ci arrive souvent par hasard.',
                    'Réponse : un résultat peut être différent de la prédiction.'],
                   [f'Prediction: {t // 2} tails (half of {t}). Result: {got} tails, {gap_en} of {gap}.',
                    f'With only {t} tosses, a gap like this often happens by chance.',
                    'Answer: a result can differ from the prediction.'])))
    if level == 'medium':
        colors = random.sample(list(COLS), 3)
        weights = dict(zip(colors, random.choice([(2, 1, 1), (1, 1, 1), (3, 2, 1)])))
        n = random.choice([20, 30, 40])
        res = _spin(weights, n)
        counts = [res.count(k) for k in colors]
        cats = [(k, en(k)) for k in colors]
        chart = I.bar_chart(cats, counts, color=[hexof(k) for k in colors], step=2 if max(counts) <= 16 else 5)
        i = random.randrange(3)
        if random.random() < 0.5:
            return typed((f'On a fait tourner une roulette {n} fois et noté les résultats dans ce diagramme. Combien de fois est sorti le {colors[i]} ?',
                          f'A spinner was spun {n} times and the results recorded in this chart. How many times did {en(colors[i])} come up?'),
                         [counts[i]], 'integer',
                         ('Lis la hauteur de la bande sur l’axe.', 'Read the height of the bar on the axis.'),
                         (f'La bande {colors[i]} monte jusqu’à {counts[i]}.', f'The {en(colors[i])} bar reaches {counts[i]}.'), shape=chart)
        f = Fraction(counts[i], n)
        return typed((f'On a fait tourner une roulette {n} fois (voir le diagramme). Quelle fraction des tours a donné le {colors[i]} ? (Écris a/b)',
                      f'A spinner was spun {n} times (see the chart). What fraction of the spins gave {en(colors[i])}? (Write a/b)'),
                     [f'{counts[i]}/{n}', f'{f.numerator}/{f.denominator}'], 'fraction',
                     ('Probabilité fréquentielle = nombre de fois / nombre total de tours.', 'Experimental probability = number of times ÷ total spins.'),
                     (f'{counts[i]} fois sur {n} : {counts[i]}/{n}', f'{counts[i]} times out of {n}: {counts[i]}/{n}'), shape=chart)
    if random.random() < 0.5:
        t = random.choice([12, 18, 24, 30, 60, 120])
        face = random.randint(1, 6)
        return _sim(DIE, typed((f'On lance un dé équilibré {t} fois. Combien de fois peut-on **s’attendre** à obtenir un {face} ?',
                      f'A fair die is rolled {t} times. How many times can you **expect** to roll a {face}?'),
                     [t // 6], 'integer',
                     ('Probabilité théorique d’une face : 1 sur 6.', 'Theoretical probability of one face: 1 in 6.'),
                     (f'{t} ÷ 6 = {t // 6} fois (environ ; le résultat réel peut varier).', f'{t} ÷ 6 = {t // 6} times (about; the real result can vary).')))
    small, big = 10, 500
    # The data shown must agree with the key: keep a run where the 500 tosses really are
    # closer to ½ than the 10 tosses (so never 5 tails out of 10).
    while True:
        a = _spin({'P': 1, 'F': 1}, small).count('P')
        b = _spin({'P': 1, 'F': 1}, big).count('P')
        if abs(Fraction(b, big) - Fraction(1, 2)) < abs(Fraction(a, small) - Fraction(1, 2)):
            break
    return _sim(dict(COIN, batches=[10, 100, 500]), mc(('Deux expériences avec une pièce. Laquelle a le plus de chances de donner une fréquence de piles **proche** de ½ ?',
               'Two experiments with a coin. Which one is more likely to give a share of tails **close** to ½?'),
              (f'L’expérience 2 ({big} lancers)', f'Experiment 2 ({big} tosses)'),
              [((f'L’expérience 1 ({small} lancers)', f'Experiment 1 ({small} tosses)'), 'few_trials',
                'With few tosses, the share can be far from ½.', 'Avec peu de lancers, la fréquence peut être loin de ½.'),
               (('Les deux, toujours exactement ½', 'Both, always exactly ½'), 'certainty',
                'Chance rarely gives exactly ½.', 'Le hasard donne rarement exactement ½.'),
               (('Aucune des deux', 'Neither'), 'no_trend', 'Many tosses bring the share close to ½.',
                'Beaucoup de lancers rapprochent la fréquence de ½.'),
               (('On ne peut jamais comparer avec ½', 'You can never compare with ½'), 'no_trend',
                '½ is the theoretical probability: you can compare a share with it.',
                '½ est la probabilité théorique : on peut y comparer une fréquence.')],
              ('Calcule la fréquence de piles de chaque expérience, puis compare chaque fréquence avec ½.',
               'Work out the share of tails in each experiment and compare it with ½.'),
              ([f'Expérience 1 : {a}/{small} ; ½ = {small // 2}/{small}, un écart de {abs(a - small // 2)} sur {small}.',
                f'Expérience 2 : {b}/{big} ; ½ = {big // 2}/{big}, un écart de {abs(b - big // 2)} sur {big}, très petit pour {big} lancers.',
                'Avec beaucoup de lancers, la fréquence s’approche de ½ ; avec peu de lancers, elle peut s’en éloigner beaucoup.',
                f'Réponse : l’expérience 2 ({big} lancers)'],
               [f'Experiment 1: {a}/{small}; ½ = {small // 2}/{small}, a gap of {abs(a - small // 2)} out of {small}.',
                f'Experiment 2: {b}/{big}; ½ = {big // 2}/{big}, a gap of {abs(b - big // 2)} out of {big}, very small for {big} tosses.',
                'With many tosses the share gets close to ½; with few tosses it can be far from it.',
                f'Answer: experiment 2 ({big} tosses)']),
              bullets=[(f'Expérience 1 : {small} lancers, {a} piles', f'Experiment 1: {small} tosses, {a} tails'),
                       (f'Expérience 2 : {big} lancers, {b} piles', f'Experiment 2: {big} tosses, {b} tails')]))


# ── G3 · List the outcomes ───────────────────────────────────────────────────

def g3_list_outcomes_gen(level='easy'):
    """Count/list the possible outcomes of a simple experiment (229)."""
    if level == 'easy':
        names = random.sample(list(COLS), random.randint(2, 4))
        sectors = names + random.sample(names, random.randint(0, 2))
        random.shuffle(sectors)
        return typed(('Combien de résultats différents peut donner cette roulette ? (Compte les couleurs différentes.)',
                      'How many different results can this spinner give? (Count the different colours.)'),
                     [len(names)], 'integer',
                     ('Deux parts de la même couleur donnent le même résultat.', 'Two parts of the same colour give the same result.'),
                     (f'Couleurs possibles : {", ".join(names)} → {len(names)} résultats.', f'Possible colours: {", ".join(en(n) for n in names)} → {len(names)} results.'),
                     shape=I.spinner([hexof(s) for s in sectors]))
    if level == 'medium':
        sides = random.choice([4, 6, 8])
        correct = (', '.join(str(k) for k in range(1, sides + 1)),) * 2
        wrong = [((', '.join(str(k) for k in range(1, sides)),) * 2, 'missing_outcome',
                  f'A face is missing: the die goes up to {sides}.', f'Il manque une face : le dé va jusqu’à {sides}.'),
                 ((', '.join(str(k) for k in range(0, sides + 1)),) * 2, 'extra_outcome',
                  'No face shows 0.', 'Aucune face ne montre 0.'),
                 ((', '.join(str(k) for k in range(2, sides + 1, 2)),) * 2, 'missing_outcome',
                  'The odd numbers are faces too.', 'Les nombres impairs sont aussi des faces.'),
                 ((', '.join(str(k) for k in range(1, sides + 2)),) * 2, 'extra_outcome',
                  f'The die has only {sides} faces.', f'Le dé n’a que {sides} faces.')]
        return mc((f'On lance un dé à {sides} faces numérotées de 1 à {sides}. Quelle liste donne **tous** les résultats possibles ?',
                   f'You roll a die with {sides} faces numbered 1 to {sides}. Which list gives **all** the possible results?'),
                  correct, wrong,
                  ('Chaque face donne un résultat : n’en oublie aucune et n’en ajoute pas.', 'Each face gives one result: do not miss any or add extra.'),
                  (f'Les {sides} faces : {correct[0]}.', f'The {sides} faces: {correct[1]}.'))
    k = random.choice([2, 3])
    if k == 2:
        # « pile » = tails (T), « face » = heads (H)
        correct = ('PP, PF, FP, FF', 'TT, TH, HT, HH')
        wrong = [(('PP, PF, FF', 'TT, TH, HH'), 'order_ignored',
                  'PF and FP are different: in PF the $1 coin shows P, in FP it shows F.',
                  'PF et FP sont différents : dans PF, la pièce de 1 $ montre P ; dans FP, elle montre F.'),
                 (('P, F', 'T, H'), 'one_coin', 'That is one coin. Each result shows both coins.',
                  'Ça, c’est une seule pièce. Chaque résultat montre les deux pièces.'),
                 (('PP, FF', 'TT, HH'), 'missing_outcomes', 'The two coins can also show different sides.',
                  'Les deux pièces peuvent aussi montrer des côtés différents.'),
                 (('PF, FP', 'TH, HT'), 'missing_outcomes', 'The two coins can also show the same side.',
                  'Les deux pièces peuvent aussi montrer le même côté.')]
        return mc(('On lance deux pièces (une pièce de 1 $ puis une pièce de 2 $). Quelle liste donne tous les résultats ? (P = pile, F = face)',
                   'You toss two coins (a $1 coin then a $2 coin). Which list gives all the results? (T = tails, H = heads)'),
                  correct, wrong,
                  ('Fais un arbre : pour la pièce de 1 $, écris P et F ; pour chacun, que peut donner la pièce de 2 $ ?',
                   'Draw a tree: for the $1 coin, write T and H; for each one, what can the $2 coin show?'),
                  (['Pièce de 1 $ : P ou F. Pour chacun, la pièce de 2 $ donne P ou F.',
                    'P → PP, PF ; F → FP, FF. PF et FP sont différents : ce n’est pas la même pièce qui montre P.',
                    '2 × 2 = 4 résultats : PP, PF, FP, FF'],
                   ['$1 coin: T or H. For each, the $2 coin shows T or H.',
                    'T → TT, TH; H → HT, HH. TH and HT are different: it is not the same coin that shows T.',
                    '2 × 2 = 4 results: TT, TH, HT, HH']))
    return typed(('On lance trois pièces l’une après l’autre. Combien de résultats possibles (comme PFP) y a-t-il ?',
                  'You toss three coins one after another. How many possible results (like HTH) are there?'),
                 [8], 'integer',
                 ('Fais un arbre : la 1re pièce donne P ou F ; pour chacun, la 2e pièce donne P ou F ; puis la 3e. Compte les bouts de branches.',
                  'Draw a tree: the 1st coin gives H or T; for each, the 2nd coin gives H or T; then the 3rd. Count the branch ends.'),
                 (['Avec P en premier : PPP, PPF, PFP, PFF', 'Avec F en premier : FPP, FPF, FFP, FFF',
                   '2 × 2 × 2 = 8 résultats'],
                  ['Starting with H: HHH, HHT, HTH, HTT', 'Starting with T: THH, THT, TTH, TTT',
                   '2 × 2 × 2 = 8 results']))
