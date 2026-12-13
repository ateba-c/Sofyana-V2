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
    # French language tips
    'agr_gender':          ('Vérifie si le nom donneur d’accord est masculin (un) ou féminin (une).',
                            'Check whether the head noun is masculine (un) or feminine (une).'),
    'agr_number':          ('Vérifie si le nom donneur d’accord est au singulier ou au pluriel.',
                            'Check whether the head noun is singular or plural.'),
    'agr_subject_verb':    ('Trouve le sujet avec « Qui est-ce qui… ? » puis accorde le verbe avec lui.',
                            'Find the subject by asking "Who is doing the action?" and agree the verb with it.'),
    'conj_person':         ('Remplace le sujet par un pronom (je, tu, il/elle, nous, vous, ils/elles) pour choisir la terminaison.',
                            'Replace the subject with a pronoun (je, tu, il, nous, vous, ils) to pick the right ending.'),
    'conj_tense':          ('Vérifie le temps demandé (ou le mot qui indique le moment : hier, aujourd’hui, demain) et sa terminaison.',
                            'Check which tense is asked (or the time clue: hier, aujourd’hui, demain) and its ending.'),
    'conj_auxiliary':      ('Choisis le bon auxiliaire : la plupart des verbes prennent « avoir » ; aller, venir, partir, arriver, rester… prennent « être ».',
                            'Pick the right helping verb: most verbs take "avoir"; aller, venir, partir, arriver, rester… take "être".'),
    'conj_radical':        ('Vérifie bien le radical du verbe avant d’ajouter la terminaison.',
                            'Double-check the verb stem before adding the ending.'),
    'conj_participle':     ('Remplace le verbe par « vendre » ou « vendu » : si « vendre » convient, écris -er (infinitif) ; si « vendu » convient, écris -é (participe passé).',
                            'Swap the verb for "vendre" or "vendu": if "vendre" fits, write -er (infinitive); if "vendu" fits, write -é (past participle).'),
    'orth_accent':         ('Prononce le mot lentement à voix haute pour entendre l’accent (é, è, ê, à, ù).',
                            'Say the word slowly to hear the accent (é, è, ê, à, ù).'),
    'orth_grapheme':       ('Observe la règle d’orthographe (c/ç devant a, o, u ; g/gu ; consonne double).',
                            'Check the spelling rule (c/ç before a, o, u; double consonants; digraphs).'),
    'orth_silent_letter':  ('Pense à un mot de la même famille (ex. grand → grande) pour entendre la lettre muette.',
                            'Think of a related word in the same family (e.g. grand → grande) to hear the silent letter.'),
    'orth_homophone':      ('Utilise le truc de remplacement (a → avait, et → et puis, son → mon, on → il).',
                            'Use the substitution trick (a → avait, et → et puis, son → mon, on → il).'),
    'class_confusion':     ('Vérifie le rôle du mot dans la phrase (peut-on mettre « un/une » devant ? est-ce une action ?).',
                            'Check the word’s grammatical class in context (can it take un/une? does it describe a noun?).'),
    'syn_word_order':      ('Relis la phrase à voix haute : commence par le sujet, puis le prédicat (verbe).',
                            'Read the sentence aloud: check subject, predicate (verb), and natural word order.'),
    'syn_negation':        ('Encadre le verbe conjugué avec « ne … pas » (au passé composé, l’auxiliaire) ; devant une voyelle, « ne » devient « n’ ».',
                            'Wrap the conjugated verb with "ne … pas" (in the passé composé, the helping verb); before a vowel, "ne" becomes "n’".'),
    'punc_missing':        ('Chaque phrase commence par une majuscule et se termine par un point (. ? !).',
                            'Every sentence starts with a capital letter and ends with punctuation (. ? !).'),
    'read_explicit':       ('Relis le texte pour repérer la phrase exacte qui donne la réponse.',
                            'Re-read the passage to locate the exact sentence that states the answer.'),
    'read_inference':      ('Combine les indices du texte avec ce que tu sais déjà pour déduire la réponse.',
                            'Combine the clues in the passage to infer what is implied.'),
    'lit_knowledge':       ('Relis les indices du texte : sa forme (vers, dialogues, intertitres) et son but t’aident à reconnaître le genre ou le procédé.',
                            'Look at the clues in the text: its form (lines of verse, dialogue, headings) and its purpose point to the genre or device.'),
    'voc_meaning':         ('Relis les mots autour dans la phrase : le contexte t’aide à trouver le sens.',
                            'Re-read the surrounding words in the sentence: context gives away the meaning.'),
    'agr_gender_number':   ('Vérifie le genre (un ou une?) et le nombre (un seul ou plusieurs?) du nom donneur d’accord.',
                            'Check both the gender (un or une?) and the number (one or several?) of the head noun.'),
    'orth_capital':        ('Majuscule au premier mot de la phrase et aux noms propres seulement ; les jours, les mois et les mots comme « rue » ou « lac » restent en minuscules.',
                            'Capitalize the first word of a sentence and proper nouns only; days, months and words like "rue" or "lac" stay lowercase.'),
    'punc_extra':          ('Pas de virgule entre le sujet et le verbe, ni entre le verbe et son complément, ni devant le « et » d’une énumération.',
                            'No comma between the subject and the verb, between the verb and its complement, or before the "et" of a list.'),
    'punc_end_mark':       ('Demande-toi si la phrase donne une information (.), pose une question directe (?) ou exprime une émotion forte (!).',
                            'Ask yourself whether the sentence gives information (.), asks a direct question (?) or expresses a strong feeling (!).'),
    'conj_infinitive':     ('Pour trouver l’infinitif, dis « il faut… » devant le verbe conjugué : elles marchent → il faut marcher. L’infinitif se termine par -er, -ir, -re ou -oir.',
                            'To find the infinitive, say "il faut…" before the conjugated verb: elles marchent → il faut marcher. Infinitives end in -er, -ir, -re or -oir.'),
    'syn_structure':      ('Vérifie que la phrase a un sujet et un prédicat, sans mot répété ni mot de l’oral, et qu’elle a un sens complet.',
                        'Check that the sentence has one subject and one predicate, with no repeated or spoken-only words, and that it makes complete sense.'),
    'syn_type':           ('Demande-toi ce que la phrase doit faire : raconter (.), poser une question (?), s’exclamer (!) ou donner un ordre.',
                        'Ask what the sentence must do: tell (.), ask (?), exclaim (!) or give an order.'),
    'syn_function':       ('Fais les manipulations : « C’est … qui » ou un pronom pour le sujet; effacer et déplacer pour le complément de phrase; le reste est le prédicat.',
                        'Use the tests: "C’est … qui" or a pronoun for the subject; delete and move for the sentence complement; the rest is the predicate.'),
    'syn_manipulation':   ('Rappel : on remplace par un pronom ou on encadre par « C’est … qui » pour le sujet, on encadre par « ne … pas » pour le verbe, on efface et on déplace pour le complément de phrase.',
                        'Reminder: replace with a pronoun or frame with "C’est … qui" for the subject, frame with "ne … pas" for the verb, delete and move for the sentence complement.'),
    'orth_elision':       ('Devant une voyelle ou un h muet, « que », « ne », « je », « le » et « la » perdent leur voyelle : qu’, n’, j’, l’.',
                        'Before a vowel or a silent h, "que", "ne", "je", "le" and "la" drop their vowel: qu’, n’, j’, l’.'),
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
