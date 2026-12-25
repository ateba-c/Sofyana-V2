import json
from django.http import HttpResponse
import random as _random
from django import forms
from django.contrib import messages
from django.contrib.auth import login as auth_login, logout as auth_logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.db.models import Sum
from django.db.models import Count, Q
from .models import QuizSet, Question, StudentSession, Student, ProblemInteraction, ParentProfile, ParentAssignment, ParentLinkRequest, AVATAR_SLUGS, AVATAR_EMOJIS
from . import applications, scorecards
from .generators import GENERATORS, LEVEL_NAMES, generator_for
from .taxonomy import topic_groups, topic_meta, skill_map, answer_type_for, available_grades, subject_of, french_slugs, french_available
from .answers import check_answer, infer_answer_type, input_spec
from .diagnose import diagnose, prompt_numbers
from .labels import resolve_lang, resolve_subject, localize_problem
from . import accounts, activity, competitions, facts, progress, recommend, throttle, widgets


# ── Error-type human-readable labels (bilingual) ──────────────────────────────
ERROR_TYPE_LABELS = {
    # Arithmetic
    'off_by_one':           {'en': 'Off by one',               'fr': 'Erreur d\'une unité'},
    'off_by_ten':           {'en': 'Off by ten',               'fr': 'Erreur d\'une dizaine'},
    'place_value':          {'en': 'Place value error',        'fr': 'Erreur de valeur de position'},
    'wrong_operation':      {'en': 'Wrong operation',          'fr': 'Mauvaise opération'},
    'partial_product':      {'en': 'Partial product error',    'fr': 'Erreur de produit partiel'},
    'factor_error':         {'en': 'Factor error',             'fr': 'Erreur de facteur'},
    'quotient_error':       {'en': 'Quotient error',           'fr': 'Erreur de quotient'},
    'digit_error':          {'en': 'Digit error',              'fr': 'Erreur de chiffre'},
    'arithmetic_error':     {'en': 'Arithmetic error',         'fr': 'Erreur de calcul'},
    # Decimal & fractions
    'decimal_shift':        {'en': 'Decimal point shifted',    'fr': 'Virgule décalée'},
    'add_across':           {'en': 'Added numerators/denominators separately', 'fr': 'Numérateurs et dénominateurs additionnés séparément'},
    'forgot_flip':          {'en': 'Forgot to flip for division', 'fr': 'Oubli d\'inverser pour la division'},
    'digit_swap':           {'en': 'Digits swapped',           'fr': 'Chiffres inversés'},
    'extra_zero':           {'en': 'Extra zero added',         'fr': 'Zéro en trop'},
    'missing_comma':        {'en': 'Missing decimal point',    'fr': 'Virgule oubliée'},
    'wrong_place':          {'en': 'Wrong decimal place',      'fr': 'Mauvaise position décimale'},
    'too_small':            {'en': 'Value too small',          'fr': 'Valeur trop petite'},
    'missing_dec':          {'en': 'Missing decimal part',     'fr': 'Partie décimale manquante'},
    'fraction_kept':        {'en': 'Fraction not converted',   'fr': 'Fraction non convertie'},
    'reversed':             {'en': 'Fraction inverted',        'fr': 'Fraction inversée'},
    # Comparison & number sense
    'reversed_comparison':  {'en': 'Comparison reversed',      'fr': 'Comparaison inversée'},
    'not_prime':            {'en': 'Number not prime',         'fr': 'Nombre non premier'},
    'not_square':           {'en': 'Not a perfect square',     'fr': 'Nombre non carré'},
    'parity_confusion':     {'en': 'Parity confusion',         'fr': 'Parité confondue'},
    'wrong_classification': {'en': 'Wrong classification',     'fr': 'Mauvaise classification'},
    'wrong_formula':        {'en': 'Wrong formula',            'fr': 'Mauvaise formule'},
    'sign_error':           {'en': 'Sign error',               'fr': 'Erreur de signe'},
    # Measurement & units
    'wrong_conversion':     {'en': 'Wrong conversion',         'fr': 'Mauvaise conversion'},
    'wrong_unit':           {'en': 'Wrong unit',               'fr': 'Mauvaise unité'},
    'wrong_quantity':       {'en': 'Wrong quantity type',      'fr': 'Mauvaise grandeur'},
    'close_unit':           {'en': 'Close unit (wrong scale)', 'fr': 'Unité proche (mauvaise échelle)'},
    'wrong_time':           {'en': 'Wrong time',               'fr': 'Heure incorrecte'},
    'wrong_temperature':    {'en': 'Wrong temperature',        'fr': 'Température incorrecte'},
    # Statistics & probability
    'wrong_probability':    {'en': 'Wrong probability',        'fr': 'Probabilité incorrecte'},
    'complement':           {'en': 'Complement confused',      'fr': 'Complémentaire confondu'},
    'ratio_not_prob':       {'en': 'Ratio ≠ probability',      'fr': 'Rapport ≠ probabilité'},
    'inverted':             {'en': 'Fraction inverted',        'fr': 'Fraction inversée'},
    'wrong_category':       {'en': 'Wrong category',           'fr': 'Mauvaise catégorie'},
    'wrong_sector':         {'en': 'Wrong pie sector',         'fr': 'Mauvais secteur'},
    'sum_not_product':      {'en': 'Added instead of multiplied', 'fr': 'Addition au lieu de multiplication'},
    'forgot_category':      {'en': 'Forgot a category',        'fr': 'Catégorie oubliée'},
    'forgot_last':          {'en': 'Forgot last item',         'fr': 'Dernier élément oublié'},
    'counted_twice':        {'en': 'Counted twice',            'fr': 'Compté deux fois'},
    'max_not_total':        {'en': 'Max confused with total',  'fr': 'Maximum confondu avec le total'},
    'max_not_diff':         {'en': 'Max confused with difference', 'fr': 'Maximum confondu avec la différence'},
    'min_not_diff':         {'en': 'Min confused with difference', 'fr': 'Minimum confondu avec la différence'},
    'added_not_subtracted': {'en': 'Added instead of subtracted', 'fr': 'Addition au lieu de soustraction'},
    # Number line & sequences
    'one_step_left':        {'en': 'One step too far left',    'fr': 'Un pas trop à gauche'},
    'one_step_right':       {'en': 'One step too far right',   'fr': 'Un pas trop à droite'},
    'two_steps_off':        {'en': 'Two steps off',            'fr': 'Deux pas de décalage'},
    'at_origin':            {'en': 'Read from origin',         'fr': 'Lu depuis l\'origine'},
    'wrong_group':          {'en': 'Wrong digit group',        'fr': 'Mauvais groupe de chiffres'},
    'wrong_fact':           {'en': 'Incorrect number fact',    'fr': 'Calcul incorrect'},
    'left_to_right':        {'en': 'Left-to-right error',      'fr': 'Erreur gauche-droite'},
    # Column arithmetic & diagnosed typed answers (quiz/diagnose.py, generators/column.py)
    'forgot_carry':         {'en': 'Forgot to carry',          'fr': 'Retenue oubliée'},
    'extra_carry':          {'en': 'Extra carry',              'fr': 'Retenue en trop'},
    'smaller_from_larger':  {'en': 'Took the smaller digit from the larger', 'fr': 'Petit chiffre enlevé du grand'},
    'forgot_borrow':        {'en': 'Forgot to take away the exchanged ten', 'fr': 'Dizaine échangée non enlevée'},
    'used_addition':        {'en': 'Added instead of doing the operation asked', 'fr': 'Addition à la place de l’opération demandée'},
    'used_subtraction':     {'en': 'Subtracted instead of doing the operation asked', 'fr': 'Soustraction à la place de l’opération demandée'},
    'used_multiplication':  {'en': 'Multiplied instead of doing the operation asked', 'fr': 'Multiplication à la place de l’opération demandée'},
    'copied_given':         {'en': 'Copied a number from the question', 'fr': 'Nombre recopié de l’énoncé'},
    'place_value_shift':    {'en': '10, 100 or 1000 times off', 'fr': '10, 100 ou 1000 fois trop'},
    'digits_swapped':       {'en': 'Digits swapped',           'fr': 'Chiffres inversés'},
    'regrouping':           {'en': 'Carry / borrow slip',      'fr': 'Erreur de retenue ou d’emprunt'},
    # French language diagnostics (upgrades.md §6.1)
    'agr_gender':           {'en': 'Gender agreement error',        'fr': 'Erreur d’accord en genre'},
    'agr_number':           {'en': 'Number agreement error',        'fr': 'Erreur d’accord en nombre'},
    'agr_subject_verb':     {'en': 'Subject-verb agreement error',  'fr': 'Erreur d’accord sujet-verbe'},
    'conj_person':          {'en': 'Wrong grammatical person',      'fr': 'Erreur de personne'},
    'conj_tense':           {'en': 'Wrong verb tense',              'fr': 'Erreur de temps de verbe'},
    'conj_auxiliary':       {'en': 'Wrong auxiliary (avoir / être)', 'fr': 'Erreur d’auxiliaire (avoir / être)'},
    'conj_radical':         {'en': 'Verb stem error',               'fr': 'Erreur de radical'},
    'conj_participle':      {'en': 'Infinitive vs past participle', 'fr': 'Confusion infinitif / participe passé'},
    'orth_accent':          {'en': 'Missing or wrong accent',       'fr': 'Erreur d’accent'},
    'orth_grapheme':        {'en': 'Grapheme spelling error',       'fr': 'Erreur de graphie'},
    'orth_silent_letter':   {'en': 'Silent letter error',           'fr': 'Erreur de lettre muette'},
    'orth_homophone':       {'en': 'Homophone confusion',           'fr': 'Confusion d’homophone'},
    'class_confusion':      {'en': 'Word class confusion',          'fr': 'Confusion de classe de mots'},
    'syn_word_order':       {'en': 'Sentence word order error',     'fr': 'Erreur d’ordre des mots'},
    'syn_negation':         {'en': 'Negation error (ne … pas)',     'fr': 'Erreur de négation (ne … pas)'},
    'punc_missing':         {'en': 'Punctuation error',             'fr': 'Erreur de ponctuation'},
    'read_explicit':        {'en': 'Missed explicit detail',        'fr': 'Information explicite manquée'},
    'read_inference':       {'en': 'Unsupported inference',         'fr': 'Inférence non appuyée par le texte'},
    'voc_meaning':          {'en': 'Vocabulary meaning error',      'fr': 'Erreur de sens du mot'},
    'lit_knowledge':        {'en': 'Genre or literary device',      'fr': 'Genre ou procédé littéraire'},
    'agr_gender_number':    {'en': 'Gender and number agreement error', 'fr': 'Erreur d’accord en genre et en nombre'},
    'orth_capital':         {'en': 'Capital letter error',          'fr': 'Erreur de majuscule'},
    'punc_extra':           {'en': 'Extra or misplaced punctuation', 'fr': 'Ponctuation en trop ou mal placée'},
    'punc_end_mark':        {'en': 'Wrong end-of-sentence mark',    'fr': 'Mauvais signe de fin de phrase'},
    'conj_infinitive':      {'en': 'Infinitive not identified',     'fr': 'Infinitif mal trouvé ou mal écrit'},
    # Misc
    'distractor':           {'en': 'Random error',             'fr': 'Erreur aléatoire'},
    'syn_structure':       {'en': 'Sentence or phrase structure error', 'fr': 'Erreur de construction (phrase ou groupe)'},
    'syn_type':            {'en': 'Wrong sentence type',            'fr': 'Mauvais type de phrase'},
    'syn_function':        {'en': 'Sentence part confused (subject, predicate, complement)', 'fr': 'Confusion de constituant (sujet, prédicat, complément)'},
    'syn_manipulation':    {'en': 'Wrong syntactic test',           'fr': 'Mauvaise manipulation syntaxique'},
    'orth_elision':        {'en': 'Missing elision (que → qu’)',    'fr': 'Élision oubliée (que → qu’)'},
}


def _error_label(error_type, lang):
    """Return human-readable label for an error type slug."""
    entry = ERROR_TYPE_LABELS.get(error_type)
    if entry:
        return entry.get(lang) or entry.get('en') or error_type
    # Fallback: convert snake_case to Title Case
    return error_type.replace('_', ' ').title()



PRIZE_CATALOG = [
    {'slug': 'cat', 'cost': 25, 'icon': AVATAR_EMOJIS['cat'], 'name_en': 'Curious Cat', 'name_fr': 'Chat Curieux', 'description_en': 'A playful buddy for practice time.', 'description_fr': 'Un ami joueur pour t accompagner.', 'type': 'avatar'},
    {'slug': 'dog', 'cost': 25, 'icon': AVATAR_EMOJIS['dog'], 'name_en': 'Brave Dog', 'name_fr': 'Chien Courageux', 'description_en': 'A happy helper who cheers each answer.', 'description_fr': 'Un compagnon joyeux qui t encourage.', 'type': 'avatar'},
    {'slug': 'frog', 'cost': 35, 'icon': AVATAR_EMOJIS['frog'], 'name_en': 'Leap Frog', 'name_fr': 'Grenouille Bondissante', 'description_en': 'Jump into the next challenge with confidence.', 'description_fr': 'Bondis vers le prochain défi.', 'type': 'avatar'},
    {'slug': 'fox', 'cost': 40, 'icon': AVATAR_EMOJIS['fox'], 'name_en': 'Smart Fox', 'name_fr': 'Renard Malin', 'description_en': 'For sharp thinkers and quick patterns.', 'description_fr': 'Pour les esprits vifs et malins.', 'type': 'avatar'},
    {'slug': 'bear', 'cost': 50, 'icon': AVATAR_EMOJIS['bear'], 'name_en': 'Strong Bear', 'name_fr': 'Ours Fort', 'description_en': 'A calm champion for steady learners.', 'description_fr': 'Un champion calme pour progresser.', 'type': 'avatar'},
    {'slug': 'butterfly', 'cost': 60, 'icon': AVATAR_EMOJIS['butterfly'], 'name_en': 'Rainbow Butterfly', 'name_fr': 'Papillon Arc-en-ciel', 'description_en': 'A bright reward for growing skills.', 'description_fr': 'Une récompense lumineuse pour tes progrès.', 'type': 'avatar'},
    {'slug': 'lion', 'cost': 70, 'icon': AVATAR_EMOJIS['lion'], 'name_en': 'Lion Leader', 'name_fr': 'Lion Leader', 'description_en': 'For students ready to roar with confidence.', 'description_fr': 'Pour les élèves prêts à rugir de confiance.', 'type': 'avatar'},
    {'slug': 'panda', 'cost': 85, 'icon': AVATAR_EMOJIS['panda'], 'name_en': 'Panda Master', 'name_fr': 'Panda Maître', 'description_en': 'A special friend for consistent effort.', 'description_fr': 'Un ami spécial pour les efforts réguliers.', 'type': 'avatar'},
    {'slug': 'octopus', 'cost': 95, 'icon': AVATAR_EMOJIS['octopus'], 'name_en': 'Octopus Genius', 'name_fr': 'Pieuvre Géniale', 'description_en': 'Handle many skills at once.', 'description_fr': 'Maîtrise plusieurs compétences à la fois.', 'type': 'avatar'},
    {'slug': 'unicorn', 'cost': 120, 'icon': AVATAR_EMOJIS['unicorn'], 'name_en': 'Magic Unicorn', 'name_fr': 'Licorne Magique', 'description_en': 'A magical prize for big progress.', 'description_fr': 'Un prix magique pour de grands progrès.', 'type': 'avatar'},
    {'slug': 'dino', 'cost': 140, 'icon': AVATAR_EMOJIS['dino'], 'name_en': 'Dino Hero', 'name_fr': 'Dino Héros', 'description_en': 'A big reward for fearless learners.', 'description_fr': 'Une grande récompense pour les élèves courageux.', 'type': 'avatar'},
    {'slug': 'rocket', 'cost': 0, 'icon': AVATAR_EMOJIS['rocket'], 'name_en': 'Starter Rocket', 'name_fr': 'Fusée de Départ', 'description_en': 'Your first avatar, ready for lift-off.', 'description_fr': 'Ton premier avatar, prêt au décollage.', 'type': 'avatar'},
]


# ── Auth forms ────────────────────────────────────────────────────────────────

def _student_of(user):
    """The practice profile of a signed-in user. Accounts made outside the sign-up form
    (admin, reviewer, a parent who wants to try) have none; give them an empty one rather
    than a 500. It holds only avatar, stars and grade."""
    return Student.objects.get_or_create(user=user)[0]


def _parse_grade(raw):
    """'4' → 4 when that grade has content, else None (= all grades)."""
    try:
        g = int(raw)
    except (ValueError, TypeError):
        return None
    return g if g in available_grades() else None


class RegisterForm(forms.Form):
    username  = forms.CharField(min_length=2, max_length=30)
    password1 = forms.CharField(widget=forms.PasswordInput, min_length=4)
    password2 = forms.CharField(widget=forms.PasswordInput, min_length=4)
    grade     = forms.CharField(required=False)

    def __init__(self, *args, lang='en', **kwargs):
        super().__init__(*args, **kwargs)
        self.lang = lang

    def clean_username(self):
        u = self.cleaned_data['username'].strip()
        if accounts.username_clash(u):
            # also refuses look-alikes ("Léa B" vs "lea-b"): see quiz/accounts.py
            raise forms.ValidationError("Ce nom est déjà pris ou ressemble trop à un compte existant. Choisis-en un autre."
                                        if self.lang == 'fr' else
                                        'This name is taken or too close to an existing account. Pick another one.')
        return u

    def clean(self):
        cd = super().clean()
        if cd.get('password1') != cd.get('password2'):
            self.add_error('password2', 'Passwords do not match.')
        return cd


# ── Auth views ────────────────────────────────────────────────────────────────

def register_view(request):
    lang = resolve_lang(request)
    if request.method == 'POST':
        form = RegisterForm(request.POST, lang=lang)
        if form.is_valid():
            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                password=form.cleaned_data['password1'],
            )
            Student.objects.create(user=user, grade=_parse_grade(form.cleaned_data.get('grade')))
            auth_login(request, user)
            from django.utils.http import url_has_allowed_host_and_scheme
            next_url = request.POST.get('next') or request.GET.get('next')
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()},
                                                            require_https=request.is_secure()):
                return redirect(next_url)
            return redirect('quiz:index')
    else:
        form = RegisterForm(lang=lang)
    return render(request, 'quiz/register.html', {'form': form, 'lang': lang,
                                                  'available_grades': available_grades()})


def login_view(request):
    lang  = resolve_lang(request)
    error = ''
    if request.method == 'POST':
        from django.utils.http import url_has_allowed_host_and_scheme
        username = request.POST.get('username', '')
        if throttle.blocked('login', username):
            error = ('Too many attempts. Wait 15 minutes, or ask a parent to reset the password.' if lang == 'en'
                     else "Trop d'essais. Attends 15 minutes, ou demande à un parent de changer le mot de passe.")
            return render(request, 'quiz/login.html', {'error': error, 'lang': lang})
        user = authenticate(request, username=username, password=request.POST.get('password', ''))
        if user is not None:
            throttle.reset('login', username)
            auth_login(request, user)
            next_url = request.GET.get('next') or request.POST.get('next') or '/'
            if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()},
                                                   require_https=request.is_secure()):
                next_url = '/'
            return redirect(next_url)
        throttle.fail('login', username)
        error = 'Invalid username or password.' if lang == 'en' else 'Identifiants incorrects.'
    return render(request, 'quiz/login.html', {'error': error, 'lang': lang})


def logout_view(request):
    auth_logout(request)
    return redirect('quiz:index')


MAX_QUESTION_SECONDS = 300
RESOLUTION_UNLOCK_AT = 5   # correct answers at Hard that open the problem-solving level


def _topic_label(topic_slug, lang='en'):
    meta = topic_meta().get(topic_slug, {})
    if not meta:
        # Hidden skills (e.g. grades 1-2 behind SOFYANA_EARLY_GRADES) still have a name.
        from .models import Skill
        row = Skill.objects.filter(slug=topic_slug).values('name_en', 'name_fr').first()
        if row:
            return (row['name_fr'] or row['name_en']) if lang == 'fr' else row['name_en']
        return topic_slug
    return meta['name_fr'] if lang == 'fr' else meta['name_en']


def _topic_card_groups(student=None, grade_filter=None, subject_filter=None):
    ratings = (student.skill_ratings if student else {}) or {}
    groups = []
    for group in topic_groups():
        if subject_filter and group.get('subject', 'math') != subject_filter:
            continue
        # Apply grade filter: None/0 = all, N = only groups where grade == N
        if grade_filter and group.get('grade') != grade_filter:
            continue
        topics = []
        for topic in group['topics']:
            stat = ratings.get(topic['slug'], {})
            total = stat.get('total', 0)
            correct = stat.get('correct', 0)
            topics.append({
                **topic,
                'answered': total,
                'accuracy': round(correct / total * 100) if total else None,
            })
        groups.append({**group, 'topics': topics})
    return groups


def _prize_cards(student, lang='en'):
    unlocked = set(student.unlocked_avatars or [])
    unlocked.add(student.avatar_slug)
    unlocked.add('rocket')
    cards = []
    for prize in PRIZE_CATALOG:
        cards.append({
            **prize,
            'name': prize['name_fr'] if lang == 'fr' else prize['name_en'],
            'description': prize['description_fr'] if lang == 'fr' else prize['description_en'],
            'is_unlocked': prize['slug'] in unlocked,
            'is_selected': prize['slug'] == student.avatar_slug,
            'can_afford': student.total_stars >= prize['cost'],
        })
    cards.sort(key=lambda item: (item['cost'], item['slug']))
    return cards


def _student_level(stars):
    if stars >= 200: return 7
    if stars >= 150: return 6
    if stars >= 100: return 5
    if stars >= 60:  return 4
    if stars >= 30:  return 3
    if stars >= 10:  return 2
    return 1


def index(request):
    lang = resolve_lang(request)
    # Parents land on their own dashboard
    if request.user.is_authenticated and hasattr(request.user, 'parent_profile'):
        from django.urls import reverse
        return redirect(f"{reverse('quiz:parent_dashboard')}?lang={lang}")

    quizsets = QuizSet.objects.prefetch_related('questions').all()
    student  = getattr(request.user, 'student', None) if request.user.is_authenticated else None
    recent_count = ProblemInteraction.objects.filter(user=request.user).count() if request.user.is_authenticated else 0

    # Parent assignments for this student
    parent_assignments = []
    if student:
        parent_assignments = sorted(
            ParentAssignment.objects.filter(student=request.user).select_related('parent__user'),
            key=lambda a: (a.completed_at is not None, -a.assigned_at.timestamp()),
        )

    # Recent topics (for "Recent skills" tab)
    recent_topics = []
    if student:
        from django.db.models import Max
        recent_topics = list(
            ProblemInteraction.objects.filter(user=request.user)
            .values('topic')
            .annotate(last=Max('created_at'))
            .order_by('-last')
            .values_list('topic', flat=True)[:6]
        )

    # Student level
    level = _student_level(student.total_stars if student else 0)

    # Grade filter (school grade, separate from gamification level).
    # No ?grade → the child's own grade; ?grade=0 → every grade.
    raw_grade = request.GET.get('grade')
    if raw_grade is None:
        grade_filter = (student.grade if student and student.grade in available_grades() else None)
    else:
        try:
            grade_filter = int(raw_grade) or None
        except (ValueError, TypeError):
            grade_filter = None

    is_guest = not request.user.is_authenticated
    template = 'quiz/index_landing.html' if is_guest else 'quiz/index.html'
    subject = resolve_subject(request)
    topic_groups_ = _topic_card_groups(student, grade_filter=grade_filter, subject_filter=subject)

    # slug -> {name_fr, name_en, icon, grade, subject, accuracy…}: one lookup instead of template loops
    lookup = {t['slug']: {**t, 'icon': g['icon'], 'grade': g.get('grade'), 'subject': g.get('subject', 'math')}
              for g in _topic_card_groups(student) for t in g['topics']}
    subject_lookup = {s: info for s, info in lookup.items() if info.get('subject', 'math') == subject}
    for a in parent_assignments:
        a.topic_info = lookup.get(a.topic_slug)
    recent_cards = [lookup[s] for s in recent_topics if s in lookup]
    recommended = recommend.recommendations(request.user, student, subject_lookup) if student else []
    for r in recommended:
        r['level_name'] = LEVEL_NAMES.get(r['level'], (r['level'], r['level']))[1 if lang == 'fr' else 0]

    # Missions card (maths only): the child's grade (or the grade being browsed), once a mission of it is live
    mission_grade = (next((g for g in (student and student.grade, grade_filter)
                           if g in applications.MISSION_GRADES and applications.live_missions(grade=g)), None)
                     if subject == 'math' else None)

    # Reading Missions card (French only): appears once a Lecture/Littérature skill is live
    lecture_grade = None
    if subject == 'fr':
        from . import lecture_views as _lv
        live_lg = _lv.live_lecture_grades()
        if live_lg:
            lecture_grade = next((g for g in (grade_filter, student and student.grade) if g in live_lg), live_lg[0])

    # Landing page grade cards: live skill counts per grade so copy never goes stale
    landing_grades = []
    if is_guest:
        grade_meta = {
            1: ('🌱', '1re année', 'Grade 1', 'Nombres, additions, formes et premières mesures.', 'Numbers, addition, shapes and early measurement.'),
            2: ('🌼', '2e année', 'Grade 2', 'Calcul mental, regroupements, heure et monnaie.', 'Mental math, regrouping, time and money.'),
            3: ('➕', '3e année', 'Grade 3', 'Numération, multiplication, fractions, géométrie, mesure et stats.', 'Number sense, multiplication, fractions, geometry, measurement & stats.'),
            4: ('📐', '4e année', 'Grade 4', 'Multiplication, division, décimaux, aire, périmètre et problèmes.', 'Multiplication, division, decimals, area, perimeter & word problems.'),
            5: ('➗', '5e année', 'Grade 5', 'Priorité des opérations, fractions, décimaux, volumes et probabilités.', 'Order of operations, fractions, decimals, volume & probability.'),
            6: ('🚀', '6e année', 'Grade 6', 'Pourcentages, nombres entiers, géométrie avancée et préparation secondaire.', 'Percentages, integers, advanced geometry & high-school readiness.'),
        }
        counts = {}
        for g in topic_groups_:
            gr = g.get('grade')
            counts[gr] = counts.get(gr, 0) + len(g['topics'])
        for gr in available_grades():
            if counts.get(gr):
                icon, lbl_fr, lbl_en, desc_fr, desc_en = grade_meta.get(gr, ('📘', f'{gr}e année', f'Grade {gr}', '', ''))
                landing_grades.append({
                    'grade': gr, 'icon': icon, 'count': counts[gr],
                    'label_fr': lbl_fr, 'label_en': lbl_en,
                    'desc_fr': desc_fr, 'desc_en': desc_en,
                })
        if counts.get(None):
            landing_grades.append({
                'grade': 0, 'icon': '🔢', 'count': counts[None],
                'label_fr': 'Fondamentaux (tous niveaux)', 'label_en': 'Core skills (all grades)',
                'desc_fr': 'Révision transversale : calcul, fractions, logique et mesures.',
                'desc_en': 'Cross-grade review: arithmetic, fractions, logic and measurement.',
            })

    # The home panel's tabs: homework, the whole catalogue of the chosen grade, recent skills.
    open_assignments = sum(1 for a in parent_assignments if not a.completed_at)
    tab = request.GET.get('tab')
    if tab not in ('parent', 'all', 'recent') or (tab == 'parent' and not parent_assignments):
        tab = 'parent' if open_assignments else 'all'
    return render(request, template, {
        'quizsets':           quizsets,
        'lang':               lang,
        'subject':            subject,
        'topic_groups':       topic_groups_,
        'skill_count':        sum(len(g['topics']) for g in topic_groups_),
        'landing_grades':     landing_grades,
        'recent_count':       recent_count,
        'is_guest':           is_guest,
        'parent_assignments': parent_assignments,
        'open_assignments':   open_assignments,
        'done_assignments':   len(parent_assignments) - open_assignments,
        'recent_topics':      recent_topics,
        'recent_cards':       recent_cards,
        'recommended':        recommended,
        'mission_grade':      mission_grade,
        'lecture_grade':      lecture_grade,
        'home_tab':           tab,
        'competition':        competitions.current(),
        'student_level':      level,
        'grade_filter':       grade_filter,
        'available_grades':   available_grades(),
    })


def playground(request, quiz_id):
    quiz    = get_object_or_404(QuizSet, pk=quiz_id)
    lang    = resolve_lang(request)
    q_index = int(request.GET.get('q', 0))
    questions = list(quiz.questions.prefetch_related('choices', 'pairs').all())

    if not questions:
        return render(request, 'quiz/empty.html', {'quiz': quiz})

    q_index  = max(0, min(q_index, len(questions) - 1))
    question = questions[q_index]

    session_id = request.session.get(f'session_{quiz_id}')
    if not session_id:
        session = StudentSession.objects.create(
            quiz_set=quiz,
            max_score=sum(q.points for q in questions),
            language=lang,
        )
        request.session[f'session_{quiz_id}'] = session.pk
    else:
        session = StudentSession.objects.get(pk=session_id)

    choices = list(question.choices.all())
    _random.shuffle(choices)
    context = {
        'quiz':                quiz,
        'question':            question,
        'questions':           questions,
        'q_index':             q_index,
        'total':               len(questions),
        'lang':                lang,
        'session':             session,
        'session_answers_json': json.dumps(session.answers),
        'progress':            round((q_index / len(questions)) * 100),
        'shuffled_choices':    choices,
        'input':               _question_input_spec(question, lang),
    }
    return render(request, 'quiz/playground.html', context)


def question_partial(request, quiz_id, q_index):
    """htmx partial — swaps just the question area"""
    quiz      = get_object_or_404(QuizSet, pk=quiz_id)
    lang      = resolve_lang(request)
    questions = list(quiz.questions.prefetch_related('choices', 'pairs').all())
    q_index   = max(0, min(int(q_index), len(questions) - 1))
    question  = questions[q_index]

    session_id = request.session.get(f'session_{quiz_id}')
    session    = StudentSession.objects.get(pk=session_id) if session_id else None

    choices = list(question.choices.all())
    _random.shuffle(choices)
    context = {
        'quiz':             quiz,
        'question':         question,
        'questions':        questions,
        'q_index':          q_index,
        'total':            len(questions),
        'lang':             lang,
        'session':          session,
        'progress':         round((q_index / len(questions)) * 100),
        'partial':          True,
        'shuffled_choices': choices,
        'input':            _question_input_spec(question, lang),
    }
    return render(request, 'partials/question_area.html', context)


def _question_input_spec(question, lang):
    """Typed-input spec for a hand-authored (QuizSet) text question."""
    if question.q_type != 'text_input':
        return None
    keys = []
    for c in question.choices.all():
        if c.is_correct:
            keys += [c.label_en, c.label_fr]
    return input_spec(infer_answer_type(keys), lang)


def review_question_partial(request, quiz_id, q_pk):
    """Frozen review partial: shows submitted answer vs correct answer."""
    quiz     = get_object_or_404(QuizSet, pk=quiz_id)
    lang     = resolve_lang(request)
    question = get_object_or_404(Question, pk=q_pk)

    session_id = request.session.get(f'session_{quiz_id}')
    session    = StudentSession.objects.get(pk=session_id) if session_id else None

    submitted_answer = None
    was_correct      = None
    if session:
        ans = session.answers.get(str(q_pk))
        if ans:
            submitted_answer = ans.get('answer')   # list of choice PKs (strings)
            was_correct      = ans.get('correct')

    submitted_pks = [str(pk) for pk in (submitted_answer or [])]

    choice_display = []
    for c in question.choices.all():
        label = (c.label_fr or c.label_en) if lang == 'fr' else c.label_en
        choice_display.append({
            'label':       label,
            'is_correct':  c.is_correct,
            'was_selected': str(c.pk) in submitted_pks,
        })

    context = {
        'quiz':             quiz,
        'question':         question,
        'lang':             lang,
        'choice_display':   choice_display,
        'was_correct':      was_correct,
        'submitted':        submitted_answer is not None,
        'submitted_answer': submitted_answer,
    }
    return render(request, 'partials/review_question.html', context)


@require_POST
def submit_answer(request, quiz_id, q_index):
    quiz      = get_object_or_404(QuizSet, pk=quiz_id)
    questions = list(quiz.questions.prefetch_related('choices', 'pairs').all())
    q_index   = max(0, min(int(q_index), len(questions) - 1))
    question  = questions[q_index]
    try:
        body   = json.loads(request.body)
        answer = body.get('answer')
        lang   = body.get('lang', 'en')
    except (json.JSONDecodeError, AttributeError):
        answer = request.POST.get('answer')
        lang   = resolve_lang(request)

    correct    = _check_answer(question, answer)
    points_won = question.points if correct else 0

    session_id = request.session.get(f'session_{quiz_id}')
    if session_id:
        session = StudentSession.objects.get(pk=session_id)
        answers = session.answers
        if str(question.pk) not in answers:
            answers[str(question.pk)] = {
                'answer':  answer,
                'correct': correct,
                'points':  points_won,
            }
            session.answers = answers
            session.score   = sum(v['points'] for v in answers.values())
            session.save()

    return JsonResponse({
        'correct':    correct,
        'points':     points_won,
        'q_index':    q_index,
        'next_index': min(q_index + 1, len(questions) - 1),
        'is_last':    q_index == len(questions) - 1,
        'score':      session.score if session_id else 0,
        'max_score':  quiz.questions.aggregate(total=Sum('points'))['total'] or 0,
        'feedback_en': _feedback(question, correct, 'en'),
        'feedback_fr': _feedback(question, correct, 'fr'),
    })


def scoreboard(request, quiz_id):
    quiz       = get_object_or_404(QuizSet, pk=quiz_id)
    lang       = resolve_lang(request)
    session_id = request.session.get(f'session_{quiz_id}')
    session    = StudentSession.objects.get(pk=session_id) if session_id else None
    questions  = list(quiz.questions.prefetch_related('choices', 'pairs').all())

    if session and not session.finished_at:
        session.finished_at = timezone.now()
        session.save()

    context = {
        'quiz':      quiz,
        'session':   session,
        'questions': questions,
        'lang':      lang,
    }
    return render(request, 'quiz/scoreboard.html', context)


# ---------- practice views ----------

def _skill_locked(request, topic, lang):
    """QA Studio gate: a skill that isn't certified yet shows a 'coming soon' page instead of questions.
    Applications have their own gate, always on: only stories a reviewer approved are served."""
    from qastudio.certification import is_skill_live
    if applications.is_template_skill(topic):
        if applications.has_live(topic):
            return None
    elif is_skill_live(topic):
        return None
    return render(request, 'quiz/skill_locked.html', {'lang': lang, 'topic_name': _topic_label(topic, lang)}, status=403)


@login_required
def practice_page(request, topic):
    if topic not in GENERATORS:
        from django.http import Http404
        raise Http404
    lang  = resolve_lang(request)
    if applications.track_of(topic):              # a key-skill track (rule3-g6) opens its missions directly
        return redirect(f"{reverse('quiz:mission', args=[topic])}?lang={lang}")
    if applications.is_mission_skill(topic):      # a grade's missions open in the Missions hub
        return redirect(f"{reverse('quiz:missions')}?lang={lang}&grade={applications.MISSION_SKILLS[topic]}")
    locked = _skill_locked(request, topic, lang)
    if locked:
        return locked
    # no level asked: open at the child's own level on this skill (quiz/recommend.py)
    level = request.GET.get('level') or recommend.level_for(request.user, topic)
    level_seq = skill_map().get(topic, {}).get('level_sequence') or ['easy', 'medium', 'hard']
    if level not in level_seq:
        level = 'medium' if 'medium' in level_seq else level_seq[0]
    # A new practice session: the streak / done / score badges start from zero.
    request.session.pop(f'ps_{topic}', None)
    # The 4th level (problem solving) opens after 5 correct answers at the hard level.
    resolution_unlocked = True
    locked_notice = ''
    if 'resolution' in level_seq:
        hard_correct = ProblemInteraction.objects.filter(user=request.user, topic=topic, level='hard', is_correct=True).count()
        resolution_unlocked = hard_correct >= RESOLUTION_UNLOCK_AT
        if level == 'resolution' and not resolution_unlocked:
            level = 'hard'
            left = RESOLUTION_UNLOCK_AT - hard_correct
            locked_notice = (f"Réussis {left} question{'s' if left > 1 else ''} de plus au niveau Difficile pour débloquer la Résolution (des problèmes écrits à interpréter)."
                             if lang == 'fr' else
                             f"Get {left} more correct at Hard to unlock Problem solving (word problems to interpret).")
    topic_info = None
    for g in topic_groups():
        for t in g['topics']:
            if t['slug'] == topic:
                topic_info = t
                break

    # Parent assignments for this student
    parent_assignments = []
    if request.user.is_authenticated:
        pas = ParentAssignment.objects.filter(student=request.user, completed_at__isnull=True).select_related('parent__user')
        # Enrich with topic display name
        all_topics = topic_meta()
        for pa in pas:
            ti = all_topics.get(pa.topic_slug, {})
            parent_assignments.append({
                'slug': pa.topic_slug,
                'grade': ti.get('grade'),
                'name_fr': ti.get('name_fr', pa.topic_slug),
                'name_en': ti.get('name_en', pa.topic_slug),
                'parent_name': pa.parent.user.get_full_name() or pa.parent.user.username,
            })

    # Machine recommendations: next + mastery_next from the skill learning path
    skill_info = skill_map().get(topic, {})
    all_topics = topic_meta()
    recommendations = []
    for key, label_fr, label_en, icon in [
        ('next',         'Prochaine étape',    'Next step',        '➡️'),
        ('mastery_next', 'Après maîtrise',     'After mastery',    '🏆'),
    ]:
        slug = skill_info.get(key)
        if slug and slug in GENERATORS and slug != topic:
            ti = all_topics.get(slug, {})
            recommendations.append({
                'slug':     slug,
                'name_fr':  ti.get('name_fr', slug),
                'name_en':  ti.get('name_en', slug),
                'label_fr': label_fr,
                'label_en': label_en,
                'icon':     icon,
            })

    topic_subject = subject_of(topic)
    from django.conf import settings as _dj
    if getattr(_dj, 'FRENCH_ENABLED', False):
        request.session['ui_subject'] = topic_subject
    return render(request, 'quiz/practice.html', {
        'topic':              topic,
        'level':              level,
        'lang':               lang,
        'subject':            topic_subject,
        'topic_info':         topic_info,
        'topic_groups':       _topic_card_groups(_student_of(request.user), subject_filter=topic_subject),
        'levels':             [(lv, LEVEL_NAMES[lv][0], LEVEL_NAMES[lv][1]) for lv in level_seq],
        'resolution_unlocked': resolution_unlocked,
        'locked_notice':      locked_notice,
        'parent_assignments': parent_assignments,
        'recommendations':    recommendations,
        'mission_available':  bool(applications.live_missions(skill=topic)),
    })


@login_required
def practice_next(request, topic):
    """htmx GET — generate and return the next question partial."""
    if topic not in GENERATORS or applications.is_mission_skill(topic):
        from django.http import Http404
        raise Http404
    import random as _random
    lang  = resolve_lang(request)
    locked = _skill_locked(request, topic, lang)
    if locked:
        return locked
    level = request.GET.get('level', 'medium')
    from . import plans, competitions
    if plans.counts_toward_limit(topic) and plans.questions_left(request.user) == 0:  # free tier used up for today (quiz/plans.py)
        return render(request, 'partials/daily_limit.html', {
            'lang': lang, 'limit': plans.daily_limit(), 'competition': competitions.current()})
    # Student dismissed a suggestion — snooze it for 5 more questions
    if request.GET.get('snooze') == '1':
        key = f'ps_{topic}'
        stats = request.session.get(key, {})
        stats['snooze'] = 5
        request.session[key] = stats
    is_french = subject_of(topic) == 'fr'
    gen = generator_for(topic, level) or GENERATORS[topic]
    if topic in facts.FACT_SKILLS and level != 'resolution':
        # Fact fluency: missed facts come back about half the time until answered right twice in a row.
        raw = facts.serve(gen, level, facts.weak_facts(request.user, topic))
        raw['fact'] = facts.fact_key(raw)
        if is_french:
            raw['content_lang'] = 'fr'
        q = localize_problem(raw, lang)
    else:
        # Seeded, so the exact question can be regenerated later (student reports, QA).
        seed = _random.SystemRandom().randrange(1, 2 ** 31)
        if applications.is_app_skill(topic):
            # pick the story first (unseeded), then draw it with the seed, so QA can redraw it from (template, seed)
            try:
                template = applications.pick_live(topic, level)
            except applications.NoTemplate:
                return render(request, 'quiz/skill_locked.html', {'lang': lang, 'topic_name': _topic_label(topic, lang)}, status=403)
            _random.seed(seed)
            raw = gen(level, template=template)
        else:
            _random.seed(seed)
            raw = gen(level)
        if is_french:
            raw['content_lang'] = 'fr'
        q = localize_problem(raw, lang)
        q['seed'] = seed
    # Typed answer: explicit on the problem > editor-declared on the skill > inferred from the key.
    if q.get('q_type') == 'text_input':
        q['answer_type'] = (q.get('answer_type') or answer_type_for(topic)
                            or infer_answer_type(q.get('correct_answers', [])))
        q['input'] = input_spec(q['answer_type'], lang)
    # Generators that always need an illustration set show_illustration=True themselves;
    # for the rest, show it probabilistically (or always for classic geometry).
    if not is_french and not q.get('show_illustration'):
        q['show_illustration'] = (
            topic in ('geometry-area', 'geometry-perimeter') or _random.random() < 0.30
        )
    import time as _time
    q['served_at'] = _time.time()
    request.session[f'pq_{topic}'] = q
    return render(request, 'partials/practice_question.html', {
        'question': q,
        'topic':    topic,
        'level':    level,
        'lang':     lang,
    })


@login_required
@require_POST
def practice_report(request, topic):
    """htmx POST — a student flags the question they just answered (queued for a human in QA Studio)."""
    from qastudio import services as qa
    q_data = request.session.get(f'pq_{topic}')
    lang = resolve_lang(request)
    fr = lang == 'fr'
    if not q_data or topic not in GENERATORS:
        return HttpResponse('')
    key = f'reported_{topic}'
    if request.session.get(key) == q_data.get('served_at'):          # one report per question
        done = True
    else:
        payload = {k: v for k, v in q_data.items() if k not in ('served_at', 'seed', 'input', 'answer_type', 'fact')}
        qa.student_report(topic, request.POST.get('level', 'medium'), q_data.get('seed'), payload,
                          request.user, request.POST.get('reason', 'other'), request.POST.get('text', ''))
        request.session[key] = q_data.get('served_at')
        done = True
    msg = ('Merci ! Un adulte va vérifier cette question.' if fr else 'Thank you! A grown-up will check this question.')
    return HttpResponse(f'<p class="text-xs font-bold text-lime-dark text-center py-1">✅ {msg}</p>' if done else '')


@login_required
@require_POST
def practice_check(request, topic):
    """htmx POST — validate answer, return feedback partial."""
    lang   = resolve_lang(request)
    locked = _skill_locked(request, topic, lang)
    if locked:
        return locked
    q_data = request.session.get(f'pq_{topic}')
    if not q_data:
        from django.http import Http404
        raise Http404
    level  = request.POST.get('level', 'medium')
    answer = request.POST.get('answer', '').strip()

    correct = _check_practice(q_data, answer)

    # ── Extended session stats ────────────────────────────────────────────────
    key   = f'ps_{topic}'
    stats = request.session.get(key, {
        'streak': 0, 'total': 0, 'correct': 0, 'wrong_streak': 0,
        'level_correct': 0, 'level_total': 0,
    })
    # Migrate old sessions that only had streak/total
    stats.setdefault('wrong_streak', 0)
    stats.setdefault('correct', 0)
    stats.setdefault('level_correct', 0)
    stats.setdefault('level_total', 0)

    if correct:
        stats['correct']       += 1
        stats['streak']        += 1
        stats['wrong_streak']   = 0
        stats['level_correct'] += 1
    else:
        stats['streak']       = 0
        stats['wrong_streak'] += 1
    stats['total']       += 1
    stats['level_total'] += 1
    request.session[key]  = stats

    # ── Misconception feedback from tagged distractor ─────────────────────────
    misconception_feedback = ''
    error_type = ''
    answer_data = None   # structured data for ordering / mix_match feedback
    try:
        answer_index = int(answer)
    except (ValueError, TypeError):
        answer_index = None

    q_type = q_data.get('q_type')

    if q_type == 'multiple_choice' and not correct and answer_index is not None:
        try:
            chosen = q_data['choices'][answer_index]
            error_type = chosen.get('error_type', '')
            fb_key = f'feedback_{lang}' if lang == 'fr' else 'feedback_en'
            misconception_feedback = chosen.get(fb_key) or chosen.get('feedback_fr') or chosen.get('feedback_en', '')
            if not misconception_feedback and q_data.get('content_lang') != 'fr':
                # Generator left this distractor untagged: diagnose it from the numbers.
                right = next((c for c in q_data['choices'] if c.get('correct')), None)
                d = right and diagnose(chosen.get('label', ''), right.get('label', ''),
                                       prompt_numbers(q_data.get(f'prompt_{lang}') or q_data.get('prompt_en', '')))
                if d:
                    misconception_feedback = d[f'feedback_{lang}'] if lang == 'fr' else d['feedback_en']
                    if error_type in ('', 'distractor'):
                        error_type = d['error_type']
        except (IndexError, KeyError, TypeError):
            pass

    elif q_type == 'text_input' and not correct and answer:
        keys = q_data.get('correct_answers') or []
        # a story template knows its classic mistakes exactly: check those before guessing
        d = applications.match_mistake(q_data, answer)
        if not d and q_data.get('content_lang') != 'fr' and keys:
            d = diagnose(answer, keys[0],
                         prompt_numbers(q_data.get(f'prompt_{lang}') or q_data.get('prompt_en', '')))
        if d:
            error_type = d['error_type']
            misconception_feedback = d[f'feedback_{lang}'] if lang == 'fr' else d['feedback_en']

    elif q_type in ('ordering', 'sorting', 'mix_match', 'select_tokens'):
        answer_data = _answer_data(q_data, answer)
        if q_type == 'mix_match' and not error_type:
            error_type = next((a['error_type'] for a in answer_data if not a['is_correct'] and a['error_type']), '')
        elif q_type == 'select_tokens' and not correct and not error_type:
            error_type = q_data.get('error_type', 'class_confusion')

    # ── Star + interaction tracking ───────────────────────────────────────────
    LEVEL_STARS  = {'easy': 1, 'medium': 2, 'hard': 3}
    stars_earned = 0
    stars_value  = LEVEL_STARS.get(level, 1)
    import time as _time
    served_at = q_data.get('served_at')
    # Seconds spent on this question, capped so a forgotten tab doesn't count as an hour.
    time_taken = int(min(MAX_QUESTION_SECONDS, max(0, _time.time() - served_at))) if served_at else 0
    # homework time counts the feedback reading too, like the journal (quiz/activity.py)
    spent = activity.seconds_since_last(request.user) or time_taken
    widget_shape = [widgets.feedback_shape(q_data, answer, lang)] if q_type in ('build_bars', 'place_point') else None
    accommodation = request.POST.get('accommodation', '').strip()
    if accommodation not in ('slow', 'read_aloud'):
        accommodation = ''
    ProblemInteraction.objects.create(
        user=request.user, topic=topic, level=level,
        is_correct=correct,
        points_earned=stars_value if correct else 0,
        error_type=error_type,
        time_taken_seconds=time_taken,
        item=q_data.get('fact') or (q_data.get('template') or '')[:20],
        review=_review_snapshot(q_data, lang, answer, answer_index, answer_data, widget_shape,
                                misconception_feedback, accommodation=accommodation),
    )
    for pa in ParentAssignment.objects.filter(student=request.user, topic_slug=topic, completed_at__isnull=True):
        pa.record_answer(correct, spent)
    resolution_just_unlocked = False
    if correct and level == 'hard' and 'resolution' in (skill_map().get(topic, {}).get('level_sequence') or []):
        hard_correct = ProblemInteraction.objects.filter(user=request.user, topic=topic, level='hard', is_correct=True).count()
        resolution_just_unlocked = hard_correct == RESOLUTION_UNLOCK_AT
    from django.db.models import F
    if correct:
        stars_earned = stars_value
        _student_of(request.user)
        Student.objects.filter(user=request.user).update(total_stars=F('total_stars') + stars_value)
        student = Student.objects.get(user=request.user)
        sr = student.skill_ratings
        entry = sr.get(topic, {'correct': 0, 'total': 0})
        entry['total']   += 1
        entry['correct'] += 1
        sr[topic] = entry
        student.skill_ratings = sr
        student.save(update_fields=['skill_ratings'])
    else:
        student = _student_of(request.user)
        sr = student.skill_ratings
        entry = sr.get(topic, {'correct': 0, 'total': 0})
        entry['total'] += 1
        sr[topic] = entry
        student.skill_ratings = sr
        student.save(update_fields=['skill_ratings'])

    # ── Adaptive progression suggestion ──────────────────────────────────────
    skill_info = skill_map().get(topic, {})
    suggested_action  = None
    suggested_level   = level
    suggested_topic   = None
    level_seq = skill_info.get('level_sequence', ['easy', 'medium', 'hard'])

    # Respect snooze: student already dismissed a suggestion, don't nag for N more questions
    snooze = stats.get('snooze', 0)
    if snooze > 0:
        stats['snooze'] = snooze - 1
        request.session[key] = stats
    else:
        # too easy: 4 right in a row, or 85 % right over 6+ questions at this level
        too_easy = stats['streak'] >= 4 or (stats['level_total'] >= 6 and stats['level_correct'] >= .85 * stats['level_total'])
        if correct and too_easy:
            idx = level_seq.index(level) if level in level_seq else -1
            if idx < len(level_seq) - 1:
                suggested_action = 'level_up'
                suggested_level  = level_seq[idx + 1]
            elif skill_info.get('mastery_next'):
                suggested_action = 'mastery'
                suggested_topic  = skill_info['mastery_next']

        elif not correct and stats['wrong_streak'] >= 3:
            idx = level_seq.index(level) if level in level_seq else 1
            if idx > 0:
                suggested_action = 'level_down'
                suggested_level  = level_seq[idx - 1]
            elif skill_info.get('downgrade'):
                suggested_action = 'prerequisite'
                suggested_topic  = skill_info['downgrade']

    expl_key = 'explanation_en' if lang != 'fr' else 'explanation_fr'
    _updated_student = Student.objects.filter(user=request.user).values('total_stars').first()
    total_stars_now  = _updated_student['total_stars'] if _updated_student else 0
    from qastudio.services import REPORT_REASONS
    from . import plans
    return render(request, 'partials/practice_feedback.html', {
        'free_left':             plans.questions_left(request.user) if plans.counts_toward_limit(topic) else None,
        'report_reasons':        [(k, v[0] if lang == 'fr' else v[1]) for k, v in REPORT_REASONS.items()],
        'correct':               correct,
        'streak':                stats['streak'],
        'total':                 stats['total'],
        'correct_count':         stats['correct'],
        'resolution_just_unlocked': resolution_just_unlocked,
        'wrong_streak':          stats['wrong_streak'],
        'stars_earned':          stars_earned,
        'total_stars':           total_stars_now,
        'explanation':           q_data.get(expl_key) or q_data.get('explanation_fr') or q_data.get('explanation_en', ''),
        'misconception_feedback': misconception_feedback,
        'error_type':            error_type,
        'question':              q_data,
        'answer':                answer,
        'answer_index':          answer_index,
        'answer_data':           answer_data,
        'topic':                 topic,
        'level':                 level,
        'lang':                  lang,
        'suggested_action':      suggested_action,
        'suggested_level':       suggested_level,
        'suggested_level_name':  LEVEL_NAMES.get(suggested_level, (suggested_level, suggested_level))[1 if lang == 'fr' else 0],
        'level_name':            LEVEL_NAMES.get(level, (level, level))[1 if lang == 'fr' else 0],
        'suggested_topic':       suggested_topic,
        'widget_shape':          widget_shape,
        'facts_to_review':       [facts.label(k) for k in facts.weak_facts(request.user, topic)[:8]]
                                 if topic in facts.FACT_SKILLS else [],
    })


def _parse_day(day):
    from datetime import date
    try:
        return date.fromisoformat(day)
    except ValueError:
        from django.http import Http404
        raise Http404


def _day_page(request, child, day, back_url, is_parent):
    lang = resolve_lang(request)
    d = _parse_day(day)
    detail = activity.day_detail(child, d, lang, _topic_label)
    from datetime import timedelta
    return render(request, 'quiz/day_review.html', {
        'lang': lang, 'child': child, 'is_parent': is_parent, 'detail': detail,
        'back_url': back_url,
        'prev_day': (d - timedelta(days=1)).isoformat(),
        'next_day': (d + timedelta(days=1)).isoformat() if d < timezone.localdate() else '',
        'page_title': (f'Journée de {child.username}' if lang == 'fr' else f"{child.username}'s day") if is_parent
                      else ('Ma journée' if lang == 'fr' else 'My day'),
    })


@login_required
def my_day_view(request, day):
    return _day_page(request, request.user, day, '/progress/?tab=session', False)


@login_required
def child_day_view(request, child_id, day):
    try:
        parent = request.user.parent_profile
    except Exception:
        return redirect('quiz:index')
    child = get_object_or_404(parent.children, pk=child_id)
    return _day_page(request, child, day, '/parent/', True)


@login_required
def answer_review_view(request, pk):
    """One saved answer, for its own child or that child's parent."""
    p = get_object_or_404(ProblemInteraction, pk=pk, review__isnull=False)
    if p.user_id != request.user.pk and not ParentProfile.objects.filter(user=request.user, children=p.user_id).exists():
        from django.http import Http404
        raise Http404
    if p.entry_id and p.entry.competition.status() != 'closed':     # no right answers while others compete
        from django.http import Http404
        raise Http404
    lang = resolve_lang(request)
    return render(request, 'partials/answer_review.html', {
        'r': p.review, 'is_correct': p.is_correct, 'explanation': activity.explanation(p.review),
        'who': '' if p.user_id == request.user.pk else
               (f'Réponse de {p.user.username}' if lang == 'fr' else f"{p.user.username}'s answer"),
    })


# ---------- helpers ----------

def _answer_data(q_data, answer):
    """Row by row result of an ordering / sorting / mix_match / select_tokens answer, for the answered card."""
    q_type = q_data.get('q_type')
    try:
        if q_type in ('ordering', 'sorting'):
            submitted_labels = json.loads(answer) if answer else []
            correct_seq = [item['label'] for item in sorted(q_data.get('items', []), key=lambda x: x['order'])]
            accepted = [correct_seq] + [list(a) for a in (q_data.get('accepted_orders') or [])]
            if submitted_labels in accepted:
                return [{'label': label, 'submitted_pos': i + 1, 'correct_pos': i + 1, 'is_correct': True}
                        for i, label in enumerate(submitted_labels)]
            label_to_order = {item['label']: item['order'] for item in q_data.get('items', [])}
            return [{'label': label, 'submitted_pos': i + 1, 'correct_pos': label_to_order.get(label, 0),
                     'is_correct': label_to_order.get(label, 0) == i + 1}
                    for i, label in enumerate(submitted_labels)]
        if q_type == 'select_tokens':
            submitted_ids = set(str(x) for x in (json.loads(answer) if answer else []))
            correct_ids = set(str(x) for x in (q_data.get('correct_token_ids') or []))
            rows = []
            for tok in q_data.get('tokens') or []:
                tid = str(tok['id'])
                picked = tid in submitted_ids
                want = tid in correct_ids
                rows.append({
                    'id': tid, 'text': tok['text'],
                    'picked': picked, 'want': want,
                    'status': ('hit' if (picked and want) else
                               'wrong' if (picked and not want) else
                               'missed' if (not picked and want) else 'neutral'),
                })
            return rows
        if q_type == 'mix_match':
            submitted = json.loads(answer) if answer else {}
            rows = []
            for p in q_data.get('pairs', []):
                why = (p.get('why') or {}).get(submitted.get(p['left'], '')) or ['', '']
                rows.append({'left': p['left'], 'right_correct': p['right'],
                             'right_submitted': submitted.get(p['left'], ''),
                             'is_correct': submitted.get(p['left']) == p['right'],
                             # the reason for a known slip (row-specific options), and its error type
                             'why': why[1], 'error_type': why[0]})
            return rows
    except (ValueError, TypeError, AttributeError, KeyError):
        return []
    return None


REVIEW_DROP = ('served_at', 'seed', 'input', 'fact', 'hint_en', 'hint_fr')


def _review_snapshot(q_data, lang, answer, answer_index, answer_data, widget_shape, feedback, accommodation=''):
    """What the day review needs to show this answer again exactly as the child saw it."""
    q = {k: v for k, v in q_data.items() if k not in REVIEW_DROP}
    snap = {'q': q, 'lang': lang, 'answer': answer[:500], 'answer_index': answer_index,
            'answer_data': answer_data, 'widget_shape': widget_shape, 'feedback': feedback}
    if accommodation:
        snap['accommodation'] = accommodation
    return snap


def _check_practice(q_data, answer):
    qt = q_data.get('q_type')
    if qt == 'multiple_choice':
        try:
            return q_data['choices'][int(answer)]['correct']
        except (ValueError, IndexError, KeyError, TypeError):
            return False
    elif qt == 'text_input':
        return check_answer(answer, q_data.get('correct_answers', []), q_data.get('answer_type'))
    elif qt in ('ordering', 'sorting'):
        try:
            submitted = json.loads(answer)
            correct   = [item['label'] for item in
                         sorted(q_data['items'], key=lambda x: x['order'])]
            accepted  = [correct] + [list(a) for a in (q_data.get('accepted_orders') or [])]
            return submitted in accepted
        except (ValueError, KeyError, TypeError):
            return False
    elif qt == 'select_tokens':
        try:
            submitted = set(str(x) for x in (json.loads(answer) if answer else []))
            expected = set(str(x) for x in (q_data.get('correct_token_ids') or []))
            return bool(expected) and submitted == expected
        except (ValueError, TypeError):
            return False
    elif qt in ('build_bars', 'place_point'):
        return widgets.check(q_data, answer)
    elif qt == 'mix_match':
        try:
            submitted = json.loads(answer)
            return all(
                submitted.get(p['left']) == p['right']
                for p in q_data.get('pairs', [])
            )
        except (ValueError, TypeError, AttributeError):   # e.g. "1" instead of a JSON object
            return False
    return False


def _check_answer(question, answer):
    qt = question.q_type
    if qt == 'multiple_choice':
        correct_ids = set(
            str(c.pk) for c in question.choices.filter(is_correct=True)
        )
        if isinstance(answer, list):
            return set(str(a) for a in answer) == correct_ids
        return str(answer) in correct_ids

    elif qt == 'text_input':
        correct_labels = []
        for c in question.choices.filter(is_correct=True):
            correct_labels += [c.label_en, c.label_fr]
        return check_answer(answer, correct_labels)

    elif qt == 'drag_drop':
        # answer = [{id, pos}, ...] — check each item's submitted pos matches its correct order
        if not isinstance(answer, list):
            return False
        choices = {str(c.pk): c.order for c in question.choices.all()}
        submitted = {str(item['id']): item['pos'] for item in answer if 'id' in item and 'pos' in item}
        return all(submitted.get(cid, -1) == order for cid, order in choices.items())

    elif qt in ('connect', 'mix_match'):
        if not isinstance(answer, dict):
            return False
        pairs = {str(p.pk): str(p.right_en) for p in question.pairs.all()}
        return all(answer.get(k, '').strip().lower() == v.strip().lower()
                   for k, v in pairs.items())
    return False


# ── Profile / Avatar (Phase 6) ────────────────────────────────────────────────

@login_required
def profile_view(request):
    lang    = resolve_lang(request)
    student = _student_of(request.user)
    if request.method == 'POST':
        slug = request.POST.get('avatar', '')
        if slug in AVATAR_SLUGS:
            student.avatar_slug = slug
            student.save(update_fields=['avatar_slug'])
        return redirect(f"{request.path}?lang={lang}")
    avatars = [{'slug': s, 'emoji': AVATAR_EMOJIS[s]} for s in AVATAR_SLUGS]
    return render(request, 'quiz/profile.html', {
        'lang':    lang,
        'student': student,
        'avatars': avatars,
    })


@login_required
def dashboard(request):
    from datetime import date, timedelta
    from django.conf import settings as dj

    lang = resolve_lang(request)
    french_on = french_available()
    dash_subject = request.GET.get('subject', 'all')
    if not french_on or dash_subject not in ('all', 'math', 'fr'):
        dash_subject = 'all'
    tab = request.GET.get('tab', 'session')
    tabs = [
        ('session', 'My days', 'Mes journées'),
        ('skills', 'My skills', 'Mes compétences'),
        ('play', 'Games & missions', 'Jeux et missions'),
        ('trends', 'Weekly', 'Semaine'),
        ('insights', 'Strengths', 'Forces'),
        ('misconceptions', 'Mistakes', 'Erreurs'),
    ]
    interactions_qs = ProblemInteraction.objects.filter(user=request.user)
    if dash_subject == 'fr':
        interactions_qs = interactions_qs.filter(topic__in=french_slugs())
    elif dash_subject == 'math':
        fr_set = french_slugs()
        if fr_set:
            interactions_qs = interactions_qs.exclude(topic__in=fr_set)
    solved = interactions_qs.count()
    correct = interactions_qs.filter(is_correct=True).count()
    best_streak = 0
    current_streak = 0
    for result in interactions_qs.values_list('is_correct', flat=True).order_by('created_at'):
        if result:
            current_streak += 1
            best_streak = max(best_streak, current_streak)
        else:
            current_streak = 0

    subtitle_fr = "Ton parcours d'apprentissage." if french_on else "Ton parcours d'apprentissage en maths."
    subtitle_en = 'Your learning journey.' if french_on else 'Your maths learning journey.'
    ctx = {
        'lang': lang,
        'tab': tab,
        'tabs': tabs,
        'dash_subject': dash_subject,
        'page_title': 'Progrès' if lang == 'fr' else 'Progress',
        'page_subtitle': subtitle_fr if lang == 'fr' else subtitle_en,
        'summary_cards': [
            {'label_en': 'Stars', 'label_fr': 'Étoiles', 'value': _student_of(request.user).total_stars, 'tone': 'amber', 'icon': '⭐'},
            {'label_en': 'Solved', 'label_fr': 'Réponses', 'value': solved, 'tone': 'indigo', 'icon': '🎯'},
            {'label_en': 'Accuracy', 'label_fr': 'Précision', 'value': f"{round(correct / solved * 100) if solved else 0}%", 'tone': 'emerald', 'icon': '📈'},
            {'label_en': 'Best Streak', 'label_fr': 'Meilleure série', 'value': best_streak, 'tone': 'sky', 'icon': '🔥'},
        ],
    }

    if tab == 'skills':
        subj_arg = None if dash_subject == 'all' else dash_subject
        ctx['skills'] = progress.skill_summaries(request.user, lang, error_label=_error_label, subject=subj_arg)

    elif tab == 'play':
        ctx['play'] = scorecards.play_card(request.user, lang)

    elif tab == 'session':
        # the same view a parent gets for this child: this week, 7-day bars, then the journal
        ctx['week'] = activity.week_activity(request.user, lang, _topic_label, days=30)
        ctx['daily_log'] = ctx['week']['daily_log']
        ctx['day_url_base'] = '/progress/day/'

    elif tab == 'trends':
        today = timezone.localdate()
        days = [today - timedelta(days=i) for i in range(6, -1, -1)]
        qs = (
            interactions_qs
            .filter(created_at__date__gte=days[0])
            .values('created_at__date')
            .annotate(total=Count('id'), correct=Count('id', filter=Q(is_correct=True)))
        )
        by_date = {row['created_at__date']: row for row in qs}
        bars = []
        for d in days:
            row = by_date.get(d, {'total': 0, 'correct': 0})
            total = row['total']
            pct = round(row['correct'] / total * 100) if total else 0
            bars.append({'date': d, 'total': total, 'pct': pct})
        ctx['bars'] = bars

    elif tab == 'insights':
        qs = (
            interactions_qs
            .values('topic')
            .annotate(total=Count('id'), correct=Count('id', filter=Q(is_correct=True)))
        )
        strengths = []
        opportunities = []
        for row in qs:
            if row['total'] < 5:
                continue
            pct = round(row['correct'] / row['total'] * 100)
            entry = {'topic': _topic_label(row['topic'], lang), 'pct': pct, 'total': row['total'], 'slug': row['topic']}
            if pct >= 70:
                strengths.append(entry)
            elif pct < 60:
                opportunities.append(entry)
        ctx['strengths'] = sorted(strengths, key=lambda x: -x['pct'])
        ctx['opportunities'] = sorted(opportunities, key=lambda x: x['pct'])

    elif tab == 'misconceptions':
        raw_errors = (
            interactions_qs
            .filter(is_correct=False)
            .exclude(error_type='')
            .values('error_type')
            .annotate(count=Count('id'))
            .order_by('-count')[:10]
        )
        ctx['error_types'] = [
            {'error_type': _error_label(r['error_type'], lang), 'count': r['count']}
            for r in raw_errors
        ]
        topic_errors = {}
        qs2 = (
            interactions_qs
            .filter(is_correct=False)
            .exclude(error_type='')
            .values('topic', 'error_type')
            .annotate(count=Count('id'))
            .order_by('topic', '-count')
        )
        for row in qs2:
            label = _topic_label(row['topic'], lang)
            if label not in topic_errors:
                topic_errors[label] = []
            if len(topic_errors[label]) < 3:
                topic_errors[label].append({
                    'error_type': _error_label(row['error_type'], lang),
                    'count': row['count'],
                    'slug': row['topic'],
                })
        ctx['topic_errors'] = topic_errors

    if request.headers.get('HX-Request'):
        return render(request, 'partials/dashboard_body.html', ctx)
    return render(request, 'quiz/dashboard.html', ctx)


@login_required
def prizes_view(request):
    lang = resolve_lang(request)
    student = _student_of(request.user)
    unlocked = set(student.unlocked_avatars or [])
    unlocked.add('rocket')
    unlocked.add(student.avatar_slug)

    if request.method == 'POST':
        action = request.POST.get('action')
        slug = request.POST.get('slug', '')
        catalog = {item['slug']: item for item in PRIZE_CATALOG}
        if slug in catalog:
            prize = catalog[slug]
            if action == 'unlock':
                if slug not in unlocked and student.total_stars >= prize['cost']:
                    unlocked.add(slug)
                    student.unlocked_avatars = sorted(unlocked)
                    student.total_stars = max(0, student.total_stars - prize['cost'])
                    student.save(update_fields=['unlocked_avatars', 'total_stars'])
            elif action == 'select' and slug in unlocked:
                student.avatar_slug = slug
                student.unlocked_avatars = sorted(unlocked)
                student.save(update_fields=['avatar_slug', 'unlocked_avatars'])
        return redirect(f"{request.path}?lang={lang}")

    cards = _prize_cards(student, lang)
    unlocked_count = len([item for item in cards if item['is_unlocked']])
    latest_unlocked = None
    unlocked_cards = [item for item in cards if item['is_unlocked'] and item['cost'] > 0]
    if unlocked_cards:
        latest_unlocked = sorted(unlocked_cards, key=lambda item: (item['cost'], item['slug']))[-1]
    return render(request, 'quiz/prizes.html', {
        'lang': lang,
        'student': student,
        'prizes': cards,
        'latest_unlocked': latest_unlocked,
        'unlocked_count': unlocked_count,
    })


@login_required
def profile_view(request):
    lang = resolve_lang(request)
    student = _student_of(request.user)
    unlocked = set(student.unlocked_avatars or [])
    unlocked.add('rocket')
    unlocked.add(student.avatar_slug)
    if request.method == 'POST':
        if 'grade' in request.POST:
            student.grade = _parse_grade(request.POST.get('grade'))
            student.save(update_fields=['grade'])
            fr = lang == 'fr'
            if student.grade:
                messages.success(request, (f'Tu es maintenant en {student.grade}e année. Tes exercices s\'affichent en premier !' if fr
                                           else f'You are now in grade {student.grade}. Your exercises show up first!'))
            else:
                messages.success(request, ('Tu vois maintenant toutes les années.' if fr else 'You now see every grade.'))
            return redirect(f"{request.path}?lang={lang}")
        slug = request.POST.get('avatar', '')
        if slug in AVATAR_SLUGS and slug in unlocked:
            student.avatar_slug = slug
            student.unlocked_avatars = sorted(unlocked)
            student.save(update_fields=['avatar_slug', 'unlocked_avatars'])
        return redirect(f"{request.path}?lang={lang}")
    interactions = ProblemInteraction.objects.filter(user=request.user)
    avatars = [
        {'slug': s, 'emoji': AVATAR_EMOJIS[s], 'is_unlocked': s in unlocked}
        for s in AVATAR_SLUGS
    ]
    return render(request, 'quiz/profile.html', {
        'lang': lang,
        'student': student,
        'avatars': avatars,
        'solved_count': interactions.count(),
        'accuracy_pct': round(interactions.filter(is_correct=True).count() / interactions.count() * 100) if interactions.exists() else 0,
        'available_grades': available_grades(),
        'followed_by': list(request.user.parents.values_list('user__username', flat=True)),
    })


def _feedback(question, correct, lang):
    if correct:
        return "Correct! Great job." if lang == 'en' else "Correct ! Bravo."
    hints = {'en': question.hint_en, 'fr': question.hint_fr}
    h = hints.get(lang, '') or hints['en']
    base = ("Not quite. " if lang == 'en' else "Pas tout à fait. ")
    return base + h if h else (
        "Try again!" if lang == 'en' else "Réessaie !"
    )


# ── Parent / Guardian views ───────────────────────────────────────────────────

class ParentRegisterForm(forms.Form):
    username  = forms.CharField(min_length=2, max_length=30)
    email     = forms.EmailField()
    password1 = forms.CharField(widget=forms.PasswordInput, min_length=6)
    password2 = forms.CharField(widget=forms.PasswordInput, min_length=6)

    def clean_email(self):
        e = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=e, parent_profile__isnull=False).exists():
            raise forms.ValidationError('A parent account already uses this email.')
        return e

    def __init__(self, *args, lang='en', **kwargs):
        super().__init__(*args, **kwargs)
        self.lang = lang

    def clean_username(self):
        u = self.cleaned_data['username'].strip()
        if accounts.username_clash(u):
            # also refuses look-alikes ("Léa B" vs "lea-b"): see quiz/accounts.py
            raise forms.ValidationError("Ce nom est déjà pris ou ressemble trop à un compte existant. Choisis-en un autre."
                                        if self.lang == 'fr' else
                                        'This name is taken or too close to an existing account. Pick another one.')
        return u

    def clean(self):
        cd = super().clean()
        if cd.get('password1') != cd.get('password2'):
            self.add_error('password2', 'Passwords do not match.')
        return cd


def parent_register_view(request):
    lang = resolve_lang(request)
    if request.method == 'POST':
        form = ParentRegisterForm(request.POST, lang=lang)
        if form.is_valid():
            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                password=form.cleaned_data['password1'],
                email=form.cleaned_data['email'],
            )
            ParentProfile.objects.create(user=user)
            auth_login(request, user)
            _send_parent_verification(request, user, lang)
            from django.urls import reverse
            return redirect(f"{reverse('quiz:parent_dashboard')}?lang={lang}")
    else:
        form = ParentRegisterForm(lang=lang)
    return render(request, 'quiz/parent_register.html', {'form': form, 'lang': lang})


def _assign_groups_for_grade(grade):
    """Skill groups for the assign picker: the child's grade first, then the other
    grades in order, then the cross-grade groups."""
    def rank(g):
        gg = g.get('grade')
        if grade and gg == grade:
            return (0, 0)
        if gg:
            return (1, gg)
        return (2, 0)
    return sorted(topic_groups(), key=rank)


def _assignment_suggestions(child, assignments, topic_by_slug, limit=6):
    """Suggest what to assign next, from what the parent already assigned and how the
    child is doing: follow-ups of finished homework, weak skills, and untouched skills
    of the child's grade."""
    assigned = {a.topic_slug for a in assignments}
    acc = child.get('topic_acc') or {}
    out, seen = [], set()

    def add(slug, reason_fr, reason_en, icon):
        if slug in seen or slug in assigned or slug not in topic_by_slug:
            return
        seen.add(slug)
        t = topic_by_slug[slug]
        out.append({'slug': slug, 'name_fr': t['name_fr'], 'name_en': t['name_en'],
                    'grade': t['grade'], 'reason_fr': reason_fr, 'reason_en': reason_en, 'icon': icon})

    smap = skill_map()
    for a in assignments:
        if a.completed_at:
            info = smap.get(a.topic_slug, {})
            done_name = topic_by_slug.get(a.topic_slug, {})
            for key, fr, en in (('next', 'Suite de', 'Follows'), ('mastery_next', 'Après maîtrise de', 'After mastering')):
                slug = info.get(key)
                if slug:
                    add(slug, f"{fr} « {done_name.get('name_fr', a.topic_slug)} »",
                        f"{en} '{done_name.get('name_en', a.topic_slug)}'", '➡️')
    for slug, pct in sorted(acc.items(), key=lambda kv: kv[1]):
        if pct < 70:
            add(slug, f'À renforcer ({pct} % de réussite)', f'Needs practice ({pct}% accuracy)', '💪')
    for slug, pct in sorted(acc.items(), key=lambda kv: -kv[1]):
        if pct >= 85:
            nxt = smap.get(slug, {}).get('next')
            if nxt:
                name = topic_by_slug.get(slug, {})
                add(nxt, f"Prêt après « {name.get('name_fr', slug)} » ({pct} %)",
                    f"Ready after '{name.get('name_en', slug)}' ({pct}%)", '🚀')
    if child.get('grade'):
        for t in topic_by_slug.values():
            if t['grade'] == child['grade'] and t['slug'] not in acc:
                add(t['slug'], f"{child['grade']}e année, jamais pratiqué", f"Grade {child['grade']}, not tried yet", '🌱')
    return out[:limit]


# ── Parent email confirmation ────────────────────────────────────────────────

VERIFY_SALT = 'sofyana.parent-email'
VERIFY_MAX_AGE = 60 * 60 * 24 * 3   # the link works for 3 days


def _verification_token(user):
    from django.core import signing
    return signing.dumps({'u': user.pk, 'e': user.email}, salt=VERIFY_SALT)


def _send_parent_verification(request, user, lang):
    """Email the confirmation link. Returns True when a message was handed to the backend."""
    from django.conf import settings as dj
    from django.core.mail import send_mail
    from django.urls import reverse
    if not user.email:
        return False
    link = f"{dj.SITE_URL}{reverse('quiz:parent_verify_email', args=[_verification_token(user)])}?lang={lang}"
    fr = lang == 'fr'
    subject = 'Confirmez votre compte parent Sofyana' if fr else 'Confirm your Sofyana parent account'
    body = ((f"Bonjour {user.username},\n\nMerci d'avoir créé un compte parent sur Sofyana. "
             f"Cliquez sur ce lien pour confirmer votre adresse courriel :\n\n{link}\n\n"
             f"Le lien est valide 3 jours. Si vous n'êtes pas à l'origine de cette demande, ignorez ce message.\n\n"
             f"L'équipe Sofyana")
            if fr else
            (f"Hello {user.username},\n\nThanks for creating a parent account on Sofyana. "
             f"Click this link to confirm your email address:\n\n{link}\n\n"
             f"The link works for 3 days. If you did not request this, just ignore this message.\n\n"
             f"The Sofyana team"))
    try:
        send_mail(subject, body, dj.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)
        return True
    except Exception:
        return False


def parent_verify_email_view(request, token):
    from django.core import signing
    lang = resolve_lang(request)
    fr = lang == 'fr'
    try:
        data = signing.loads(token, salt=VERIFY_SALT, max_age=VERIFY_MAX_AGE)
        user = User.objects.get(pk=data['u'], email=data['e'])
        profile = user.parent_profile
    except (signing.BadSignature, User.DoesNotExist, ParentProfile.DoesNotExist, KeyError):
        messages.error(request, ('Ce lien de confirmation est invalide ou expiré. Demandez-en un nouveau depuis votre tableau de bord.' if fr
                                 else 'This confirmation link is invalid or has expired. Request a new one from your dashboard.'))
        return redirect(f'/login/?lang={lang}')
    if not profile.email_verified_at:
        profile.email_verified_at = timezone.now()
        profile.save(update_fields=['email_verified_at'])
    messages.success(request, ('Adresse courriel confirmée. Merci !' if fr else 'Email address confirmed. Thank you!'))
    if not request.user.is_authenticated:
        return redirect(f'/login/?lang={lang}&next=/parent/')
    return redirect(f'/parent/?lang={lang}')


@require_POST
@login_required
def parent_email_view(request):
    """Set / change the parent's email and (re)send the confirmation link."""
    lang = resolve_lang(request)
    fr = lang == 'fr'
    try:
        parent = request.user.parent_profile
    except Exception:
        return redirect('quiz:index')
    email = request.POST.get('email', '').strip().lower()
    if email and email != (request.user.email or '').lower():
        try:
            forms.EmailField().clean(email)
        except forms.ValidationError:
            messages.error(request, 'Adresse courriel invalide.' if fr else 'Invalid email address.')
            return redirect(f'/parent/?lang={lang}')
        request.user.email = email
        request.user.save(update_fields=['email'])
        parent.email_verified_at = None
        parent.save(update_fields=['email_verified_at'])
    if _send_parent_verification(request, request.user, lang):
        messages.success(request, (f'Courriel de confirmation envoyé à {request.user.email}.' if fr
                                   else f'Confirmation email sent to {request.user.email}.'))
    else:
        messages.error(request, ("Impossible d'envoyer le courriel pour le moment." if fr else 'Could not send the email right now.'))
    return redirect(f'/parent/?lang={lang}')


# ── Account deletion (data minimisation: one click, everything goes) ─────────

@require_POST
@login_required
def delete_account_view(request):
    lang = resolve_lang(request)
    fr = lang == 'fr'
    if request.POST.get('confirm') != 'DELETE':
        messages.error(request, ('Écrivez DELETE pour confirmer la suppression.' if fr else 'Type DELETE to confirm.'))
        return redirect(f"{'/parent/' if hasattr(request.user, 'parent_profile') else '/profile/'}?lang={lang}")
    user = request.user
    parent = getattr(user, 'parent_profile', None)
    if parent is not None:
        # Children linked only to this parent go too (they were created by / for this parent).
        for child in list(parent.children.all()):
            if child.parents.count() == 1:
                child.delete()
    auth_logout(request)
    user.delete()
    return redirect(f'/?lang={lang}&deleted=1')


def legal_view(request):
    from django.conf import settings as dj
    lang = resolve_lang(request)
    base = 'quiz/base.html' if request.user.is_authenticated else 'quiz/base_landing.html'
    return render(request, 'quiz/legal.html', {'lang': lang, 'base_template': base, 'contact_email': dj.CONTACT_EMAIL})


@login_required
def parent_dashboard_view(request):
    from datetime import date, timedelta
    from django.conf import settings as dj
    lang = resolve_lang(request)
    try:
        parent = request.user.parent_profile
    except Exception:
        return redirect('quiz:index')

    french_on = french_available()
    parent_subject = request.GET.get('subject', 'all')
    if not french_on or parent_subject not in ('all', 'math', 'fr'):
        parent_subject = 'all'
    skill_subj_arg = None if parent_subject == 'all' else parent_subject

    children_data = []
    today = timezone.localdate()
    week_start = today - timedelta(days=today.weekday())  # Monday

    for child_user in parent.children.select_related('student').all():
        interactions = ProblemInteraction.objects.filter(user=child_user)
        # This week + 7-day bars + 14-day journal; the child sees the same on Progress → My days
        week = activity.week_activity(child_user, lang, _topic_label, days=14)

        # Topics practiced this week
        topics_week = list(
            interactions.filter(created_at__date__gte=week_start)
            .order_by().values('topic').distinct().values_list('topic', flat=True)
        )
        topic_labels = [_topic_label(t, lang) for t in topics_week[:5]]

        # Per-topic accuracy for this child
        topic_acc = {}
        for row in (interactions.values('topic')
                    .annotate(total=Count('id'), correct=Count('id', filter=Q(is_correct=True)))
                    .filter(total__gte=5)):
            topic_acc[row['topic']] = round(row['correct']/row['total']*100)

        # Global averages for comparison
        global_topic_acc = {}
        for row in (ProblemInteraction.objects.values('topic')
                    .annotate(total=Count('id'), correct=Count('id', filter=Q(is_correct=True)))
                    .filter(total__gte=20)):
            global_topic_acc[row['topic']] = round(row['correct']/row['total']*100)

        # Build comparison list (topics with enough data)
        comparison = []
        for topic, child_pct in topic_acc.items():
            global_pct = global_topic_acc.get(topic)
            if global_pct is not None:
                comparison.append({
                    'topic': _topic_label(topic, lang),
                    'child_pct': child_pct,
                    'global_pct': global_pct,
                    'diff': child_pct - global_pct,
                })
        comparison.sort(key=lambda x: -abs(x['diff']))

        try:
            student = child_user.student
            avatar = student.avatar_emoji()
            total_stars = student.total_stars
            child_grade = student.grade
        except Exception:
            avatar = '🧒'
            total_stars = 0
            child_grade = None

        children_data.append({
            **week,
            'username':       child_user.username,
            'user_id':        child_user.pk,
            'grade':          child_grade,
            'avatar':         avatar,
            'total_stars':    total_stars,
            'topics_week':    topic_labels,
            'day_url_base':   f'/parent/child/{child_user.pk}/day/',
            'comparison':     comparison[:5],
            'skills':         progress.skill_summaries(child_user, lang, error_label=_error_label, limit=6, subject=skill_subj_arg),
            'play':           scorecards.play_card(child_user, lang),
            'all_time_total': interactions.count(),
            'topic_acc':      topic_acc,
        })

    # Handle child linking
    link_error = ''
    link_success = ''
    if request.method == 'POST':
        # Linking an existing child account needs that account's password; a child who already has a parent
        # only gets a request that parent must approve (quiz/accounts.py).
        fr = lang == 'fr'
        outcome, child = accounts.link_child(request, parent, request.POST.get('child_username', '').strip(),
                                             request.POST.get('child_password', ''))
        name = child.username if child else ''
        text = {
            accounts.BLOCKED: ("Trop d'essais. Réessayez dans 15 minutes.", 'Too many attempts. Try again in 15 minutes.'),
            # Same message whether the username exists or not: no account discovery.
            accounts.BAD: ("Nom d'utilisateur ou mot de passe de l'enfant incorrect.", "Child's username or password is incorrect."),
            accounts.LINKED: (f'Compte de {name} lié.', f'Linked to {name}.'),
            accounts.ALREADY: (f'{name} est déjà lié à votre compte.', f'{name} is already linked to you.'),
            accounts.REQUESTED: (f"{name} est déjà suivi par un autre parent. Nous lui avons demandé son accord : {name} apparaîtra ici dès qu'il aura accepté.",
                                 f'{name} already has a parent on Sofyana. We asked them to approve: {name} will show up here as soon as they accept.'),
            accounts.PENDING: (f"Votre demande pour {name} attend encore l'accord de l'autre parent.",
                               f"Your request for {name} is still waiting for the other parent's approval."),
            accounts.REFUSED: (f"L'autre parent de {name} a refusé votre demande. Parlez-en avec lui directement.",
                               f"{name}'s other parent refused your request. Please talk to them directly."),
        }[outcome]
        ok = outcome in (accounts.LINKED, accounts.ALREADY, accounts.REQUESTED, accounts.PENDING)
        (messages.success if ok else messages.error)(request, text[0] if fr else text[1])
        return redirect(f'/parent/?lang={lang}')

    # Per-child assignments, skill picker (child's grade first) and suggestions
    all_topics = [
        {'slug': t['slug'], 'name_en': t['name_en'], 'name_fr': t['name_fr'], 'icon': g['icon'],
         'grade': g.get('grade'), 'subject': g.get('subject', 'math'),
         'group_en': g['name_en'], 'group_fr': g['name_fr']}
        for g in topic_groups() for t in g['topics']
    ]
    topic_by_slug = {t['slug']: t for t in all_topics}
    child_assignments = {}
    for child in children_data:
        rows = []
        for a in ParentAssignment.objects.filter(parent=parent, student_id=child['user_id']).order_by('-assigned_at'):
            a.topic = topic_by_slug.get(a.topic_slug)
            rows.append(a)
        rows.sort(key=lambda a: (a.completed_at is not None, -a.assigned_at.timestamp()))
        child_assignments[child['username']] = rows
        child['assign_groups'] = _assign_groups_for_grade(child['grade'])
        child['suggestions'] = _assignment_suggestions(child, rows, topic_by_slug)
        child['open_count'] = sum(1 for a in rows if not a.completed_at)
        child['done_count'] = len(rows) - child['open_count']

    return render(request, 'quiz/parent_dashboard.html', {
        'lang':             lang,
        'parent_subject':   parent_subject,
        'competition':      competitions.current(),
        'children_data':    children_data,
        'child_assignments': child_assignments,
        'default_goal':       ParentAssignment.DEFAULT_GOAL,
        'all_topics':       all_topics,
        'topic_groups':     topic_groups(),
        'available_grades': available_grades(),
        'link_error':       request.GET.get('link_error', ''),
        'link_requests_in':  ParentLinkRequest.objects.filter(approved__isnull=True, child__parents=parent)
                                 .exclude(parent=parent).select_related('parent__user', 'child').distinct(),
        'link_requests_out': ParentLinkRequest.objects.filter(parent=parent).filter(
                                 Q(approved__isnull=True) | Q(approved=False, decided_at__gte=timezone.now() - timezone.timedelta(days=accounts.REFUSED_COOLDOWN_DAYS)))
                                 .select_related('child'),
        'add_mode':          request.GET.get('add', ''),
        'link_success':     request.GET.get('link_success', ''),
    })


def _goal_from(raw, default=None):
    """The parent's minimum (questions or missions to do), 1–100; ParentAssignment.DEFAULT_GOAL otherwise."""
    try:
        g = int(raw)
    except (TypeError, ValueError):
        return default or ParentAssignment.DEFAULT_GOAL
    return max(1, min(100, g))


def _assign_topics(parent, child, slugs, goal=None):
    """Assign each slug to the child. An open assignment is left as is; a completed
    one gets a fresh row so its history (dates, time spent) is preserved."""
    goal = goal or ParentAssignment.DEFAULT_GOAL
    created = []
    valid = topic_meta()
    for slug in slugs:
        if slug not in valid:
            continue
        if ParentAssignment.objects.filter(parent=parent, student=child, topic_slug=slug,
                                           completed_at__isnull=True).exists():
            continue
        created.append(ParentAssignment.objects.create(parent=parent, student=child, topic_slug=slug, goal=goal))
    return created


@require_POST
@login_required
def assign_topic_view(request):
    lang = resolve_lang(request)
    try:
        parent = request.user.parent_profile
    except Exception:
        return redirect('quiz:index')
    slugs = [x.strip() for x in request.POST.getlist('topic_slugs') if x.strip()]
    single = request.POST.get('topic_slug', '').strip()
    if single:
        slugs.append(single)
    child_id = request.POST.get('child_id', '')
    child = parent.children.filter(pk=child_id).first() if child_id else None
    created = _assign_topics(parent, child, slugs, _goal_from(request.POST.get('goal'))) if child and slugs else []
    ok = child is not None and bool(slugs) and all(
        ParentAssignment.objects.filter(parent=parent, student=child, topic_slug=x, completed_at__isnull=True).exists()
        for x in slugs if x in topic_meta())
    if request.headers.get('HX-Request'):
        # Inline confirmation (used by the AI search results page).
        from django.http import HttpResponse
        if ok:
            label = (f'✓ Assigné à {child.username}' if lang == 'fr'
                     else f'✓ Assigned to {child.username}')
            cls = 'bg-lime-light text-lime-dark border border-lime/50'
        else:
            label = "Impossible d'assigner" if lang == 'fr' else 'Could not assign'
            cls = 'bg-coral-light text-coral-dark border border-coral/30'
        return HttpResponse(
            f'<div class="w-full rounded-xl px-3 py-2.5 text-center text-xs font-black min-h-[40px] '
            f'flex items-center justify-center {cls}">{label}</div>'
        )
    if child and slugs:
        n = len(created)
        fr = lang == 'fr'
        if n:
            messages.success(request, (f"{n} compétence{'s' if n > 1 else ''} assignée{'s' if n > 1 else ''} à {child.username}." if fr
                                       else f"{n} skill{'s' if n > 1 else ''} assigned to {child.username}."))
        else:
            messages.info(request, (f"{child.username} a déjà ces devoirs en cours." if fr
                                    else f"{child.username} already has this homework in progress."))
    return redirect(f'/parent/?lang={lang}#child-{child.pk if child else ""}')


@require_POST
@login_required
def parent_create_child_view(request):
    """Parent creates the child's student account; it is linked to the parent immediately."""
    lang = resolve_lang(request)
    try:
        parent = request.user.parent_profile
    except Exception:
        return redirect('quiz:index')
    username = request.POST.get('child_username', '').strip()
    password = request.POST.get('child_password', '').strip()
    grade_raw = request.POST.get('child_grade', '').strip()
    fr = lang == 'fr'
    if len(username) < 2:
        messages.error(request, "Le nom d'utilisateur doit avoir au moins 2 caractères." if fr else 'Username must be at least 2 characters.')
        return redirect(f'/parent/?lang={lang}')
    if accounts.username_clash(username):
        # Taken, or only differs by spaces / dashes / capitals / accents: maybe the child's own account.
        messages.error(request, ("Ce nom est déjà pris ou ressemble trop à un compte existant. Si votre enfant a déjà un compte, "
                                 "liez-le avec son nom d'utilisateur et son mot de passe (Ajouter un enfant → Il a déjà un compte). "
                                 "Sinon, choisissez un autre nom." if fr else
                                 "This name is taken or too close to an existing account. If your child already has an account, "
                                 "link it with their username and password (Add child → They already have one). "
                                 "Otherwise pick another name."))
        return redirect(f'/parent/?lang={lang}&add=link')
    if len(password) < 4:
        messages.error(request, 'Le mot de passe doit avoir au moins 4 caractères.' if fr else 'Password must be at least 4 characters.')
        return redirect(f'/parent/?lang={lang}')
    try:
        grade = int(grade_raw)
        if grade not in available_grades():
            grade = None
    except (ValueError, TypeError):
        grade = None
    user = User.objects.create_user(username=username, password=password)
    Student.objects.create(user=user, grade=grade)
    parent.children.add(user)
    messages.success(request, (f"Compte de {username} créé et lié à votre profil." if fr
                               else f"{username}'s account was created and linked to you."))
    return redirect(f'/parent/?lang={lang}')


@require_POST
@login_required
def parent_link_decide_view(request, pk):
    """A parent already linked to the child approves or refuses another adult's request."""
    lang = resolve_lang(request)
    fr = lang == 'fr'
    try:
        parent = request.user.parent_profile
    except Exception:
        return redirect('quiz:index')
    approve = request.POST.get('decision') == 'approve'
    req = accounts.decide(parent, pk, approve)
    if req is None:
        messages.error(request, 'Cette demande a déjà été traitée.' if fr else 'This request was already handled.')
    elif approve:
        messages.success(request, (f'{req.parent.user.username} suit maintenant les progrès de {req.child.username}.' if fr
                                   else f'{req.parent.user.username} now follows {req.child.username}.'))
    else:
        messages.success(request, (f'Demande refusée. Si vous ne connaissez pas {req.parent.user.username}, changez le mot de passe de {req.child.username} (🔑 Réinitialiser).' if fr
                                   else f"Request refused. If you don't know {req.parent.user.username}, change {req.child.username}'s password (🔑 Reset password)."))
    return redirect(f'/parent/?lang={lang}')


@require_POST
@login_required
def parent_set_child_grade_view(request):
    lang = resolve_lang(request)
    try:
        parent = request.user.parent_profile
    except Exception:
        return redirect('quiz:index')
    child = parent.children.filter(pk=request.POST.get('child_id', '')).first()
    if child and hasattr(child, 'student'):
        try:
            grade = int(request.POST.get('child_grade', ''))
            grade = grade if grade in available_grades() else None
        except (ValueError, TypeError):
            grade = None
        child.student.grade = grade
        child.student.save(update_fields=['grade'])
    return redirect(f'/parent/?lang={lang}')


@require_POST
@login_required
def unassign_topic_view(request):
    lang = resolve_lang(request)
    try:
        parent = request.user.parent_profile
    except Exception:
        return redirect('quiz:index')
    assignment_id = request.POST.get('assignment_id', '')
    if assignment_id:
        ParentAssignment.objects.filter(pk=assignment_id, parent=parent).delete()
    return redirect(f'/parent/?lang={lang}')


@require_POST
@login_required
def parent_reset_child_password_view(request):
    lang = resolve_lang(request)
    try:
        parent = request.user.parent_profile
    except Exception:
        return redirect('quiz:index')

    child_username = request.POST.get('child_username', '').strip()
    new_password   = request.POST.get('new_password', '').strip()
    confirm        = request.POST.get('confirm_password', '').strip()

    # Verify the child belongs to this parent
    child_user = parent.children.filter(username__iexact=child_username).first()
    if not child_user:
        messages.error(request, "Cet enfant n'est pas lié à votre compte." if lang == 'fr' else 'Child not found or not linked to your account.')
        return redirect(f'/parent/?lang={lang}')
    if len(new_password) < 4:
        messages.error(request, 'Le mot de passe doit avoir au moins 4 caractères.' if lang == 'fr' else 'Password must be at least 4 characters.')
        return redirect(f'/parent/?lang={lang}')
    if new_password != confirm:
        messages.error(request, 'Les mots de passe ne correspondent pas.' if lang == 'fr' else 'Passwords do not match.')
        return redirect(f'/parent/?lang={lang}')

    child_user.set_password(new_password)
    child_user.save()
    messages.success(request, f"Mot de passe de {child_user.username} changé." if lang == 'fr' else f"Password for {child_user.username} has been reset.")
    return redirect(f'/parent/?lang={lang}')


@require_POST
@login_required
def assignment_goal_view(request):
    """A parent changes the minimum of an open assignment; at or below what is already done, it is complete."""
    from django.utils import timezone
    lang = resolve_lang(request)
    try:
        parent = request.user.parent_profile
    except Exception:
        return redirect('quiz:index')
    a = ParentAssignment.objects.filter(pk=request.POST.get('assignment_id') or 0, parent=parent,
                                        completed_at__isnull=True).first()
    if a:
        a.goal = _goal_from(request.POST.get('goal'), a.goal)
        fields = ['goal']
        if a.questions_done >= a.goal:
            a.completed_at = timezone.now()
            fields.append('completed_at')
        a.save(update_fields=fields)
        messages.success(request, (f'Minimum mis à jour : {a.goal}.' if lang == 'fr' else f'Minimum updated: {a.goal}.'))
    return redirect(f'/parent/?lang={lang}#child-{a.student_id if a else ""}')


@require_POST
@login_required
def complete_assignment_view(request):
    from django.utils import timezone
    lang = resolve_lang(request)
    assignment_id = request.POST.get('assignment_id', '')
    if assignment_id:
        # the parent's minimum counts: a child cannot close homework before reaching its goal
        from django.db.models import F
        ParentAssignment.objects.filter(
            pk=assignment_id, student=request.user, completed_at__isnull=True, questions_done__gte=F('goal'),
        ).update(completed_at=timezone.now())
    return redirect(f'/?lang={lang}')


# ── AI problem search (Phase 2) ──────────────────────────────────────────────

SEARCH_EXAMPLES = {
    'fr': ['le nombre qui manque dans 12 + ___ = 20', 'des fractions avec des pizzas',
           'lire l\'heure sur une horloge', 'combien de côtés a la forme', 'arrondir à la centaine'],
    'en': ['the missing number in 12 + ___ = 20', 'fractions with pizzas',
           'reading the time on a clock', 'how many sides does the shape have', 'rounding to the nearest hundred'],
}


SEARCH_EXAMPLES_FR = {
    'fr': ['conjuguer à l’imparfait', 'homophones a ou à', 'accorder l’adjectif', 'trouver le sujet de la phrase', 'ponctuation et virgules'],
    'en': ['imperfect tense conjugation', 'homophones a vs à', 'adjective agreement', 'find the subject of a sentence', 'punctuation and commas'],
}


def _search_context(request, lang):
    parent = getattr(request.user, 'parent_profile', None) if request.user.is_authenticated else None
    children = list(parent.children.all().order_by('username')) if parent else []
    return {'lang': lang, 'children': children, 'parent_profile': parent}


@login_required
def search_page(request):
    from django.conf import settings as _dj
    lang = resolve_lang(request)
    ctx = _search_context(request, lang)
    search_subject = resolve_subject(request) if getattr(_dj, 'FRENCH_ENABLED', False) else 'math'
    ctx['search_subject'] = search_subject
    examples_map = SEARCH_EXAMPLES_FR if search_subject == 'fr' else SEARCH_EXAMPLES
    ctx['examples'] = examples_map.get(lang, examples_map['en'])
    return render(request, 'quiz/search.html', ctx)


@login_required
@require_POST
def search_run(request):
    """htmx POST — text and/or photo → ranked skills partial."""
    from django.conf import settings as _dj
    from .ai.search import search_skills
    from .models import SearchQuery
    import base64

    lang  = resolve_lang(request)
    query = request.POST.get('q', '').strip()[:600]
    raw_subj = request.POST.get('subject', '').strip()
    search_subject = ('fr' if (getattr(_dj, 'FRENCH_ENABLED', False) and raw_subj == 'fr') else 'math')
    ctx   = _search_context(request, lang)
    ctx['search_subject'] = search_subject

    from .ai.upload import UploadError, read_upload
    image, doc_text = None, ''
    upload = request.FILES.get('photo') or request.FILES.get('doc')
    if upload:
        try:
            doc_text, image = read_upload(upload)
        except UploadError as e:
            fr = lang == 'fr'
            ctx['error'] = {
                'type': ('Format non pris en charge : une image (JPEG, PNG, WebP), un PDF ou un document Word.' if fr
                         else 'Unsupported file: use an image (JPEG, PNG, WebP), a PDF or a Word document.'),
                'size': 'Le fichier est trop gros (max 10 Mo).' if fr else 'The file is too large (max 10 MB).',
                'empty': ("Je n'arrive pas à lire ce document. Essaie une photo de l'exercice." if fr
                          else "I can't read this document. Try a photo of the exercise."),
            }[e.code]
            return render(request, 'partials/search_results.html', ctx)

    if not query and not image and not doc_text:
        ctx['error'] = ("Décris l'exercice ou ajoute une photo." if lang == 'fr'
                        else 'Describe the exercise or add a photo.')
        return render(request, 'partials/search_results.html', ctx)

    if doc_text:
        label = 'Texte du document' if lang == 'fr' else 'Document text'
        query = f'{query}\n\n{label} : {doc_text}' if query else doc_text

    results, engine = search_skills(query, lang, image=image, subject=search_subject)

    SearchQuery.objects.create(
        user=request.user, lang=lang, query=query[:2000], has_image=bool(image or upload),
        engine=engine, results=results,
    )

    meta = topic_meta()
    enriched = []
    for r in results:
        m = meta.get(r['slug'])
        if not m:
            continue
        sample = ''
        gen = GENERATORS.get(r['slug'])
        if gen:
            try:
                q = gen('medium')
                if m.get('subject') == 'fr':
                    sample = q.get('prompt_fr', '') or ''
                else:
                    sample = q.get('prompt_fr' if lang == 'fr' else 'prompt_en', '') or ''
            except Exception:
                sample = ''
        enriched.append({
            **r,
            'name':  m['name_fr'] if lang == 'fr' else m['name_en'],
            'group': m['group_fr'] if lang == 'fr' else m['group_en'],
            'icon':  m['group_icon'],
            'grade': m.get('grade'),
            'sample': sample,
        })
    student = getattr(request.user, 'student', None)
    my_grade = student.grade if student else None
    if my_grade:
        # Stable: keeps the engine's relevance order inside each bucket.
        enriched.sort(key=lambda r: 0 if r.get('grade') == my_grade else 1)
    ctx.update({'results': enriched, 'engine': engine, 'my_grade': my_grade})
    return render(request, 'partials/search_results.html', ctx)
