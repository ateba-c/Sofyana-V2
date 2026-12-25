import datetime
from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User
from django.utils.translation import gettext_lazy as _


class QuizSet(models.Model):
    title_en = models.CharField(max_length=200)
    title_fr = models.CharField(max_length=200, blank=True)
    description_en = models.TextField(blank=True)
    description_fr = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title_en


QUESTION_TYPES = [
    ('multiple_choice', _('Multiple Choice')),
    ('drag_drop',       _('Drag & Drop')),
    ('connect',         _('Connect Many-to-Many')),
    ('mix_match',       _('Mix & Match')),
    ('text_input',      _('Text Input')),
]


class Question(models.Model):
    quiz_set         = models.ForeignKey(QuizSet, related_name='questions', on_delete=models.CASCADE)
    order            = models.PositiveIntegerField(default=0)
    q_type           = models.CharField(max_length=30, choices=QUESTION_TYPES, default='multiple_choice')
    prompt_en        = models.TextField()
    prompt_fr        = models.TextField(blank=True)
    hint_en          = models.TextField(blank=True)
    hint_fr          = models.TextField(blank=True)
    explanation_en   = models.TextField(blank=True,
                           help_text='Step-by-step worked solution (English). One step per line.')
    explanation_fr   = models.TextField(blank=True,
                           help_text='Step-by-step worked solution (French). One step per line.')
    illustration_url = models.URLField(blank=True)
    shape_data       = models.JSONField(default=list, blank=True,
                           help_text='List of shape dicts rendered as SVG canvas')
    time_limit       = models.PositiveIntegerField(default=30, help_text='seconds')
    points           = models.PositiveIntegerField(default=10)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"[{self.q_type}] {self.prompt_en[:60]}"


class Choice(models.Model):
    """Used by multiple_choice, drag_drop, mix_match"""
    question   = models.ForeignKey(Question, related_name='choices', on_delete=models.CASCADE)
    label_en   = models.CharField(max_length=300)
    label_fr   = models.CharField(max_length=300, blank=True)
    is_correct = models.BooleanField(default=False)
    group      = models.CharField(max_length=50, blank=True)
    order      = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.label_en


class Pair(models.Model):
    """Left <-> Right pairs for connect / mix-match"""
    question = models.ForeignKey(Question, related_name='pairs', on_delete=models.CASCADE)
    left_en  = models.CharField(max_length=300)
    left_fr  = models.CharField(max_length=300, blank=True)
    right_en = models.CharField(max_length=300)
    right_fr = models.CharField(max_length=300, blank=True)
    order    = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']


class StudentSession(models.Model):
    quiz_set    = models.ForeignKey(QuizSet, on_delete=models.CASCADE)
    started_at  = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    score       = models.PositiveIntegerField(default=0)
    max_score   = models.PositiveIntegerField(default=0)
    answers     = models.JSONField(default=dict)
    language    = models.CharField(max_length=5, default='en')

    def percentage(self):
        if self.max_score == 0:
            return 0
        return round(self.score / self.max_score * 100)


# ── User profile & progress tracking ─────────────────────────────────────────

AVATAR_SLUGS = ['cat', 'dog', 'fox', 'lion', 'bear', 'panda',
                'frog', 'butterfly', 'octopus', 'unicorn', 'dino', 'rocket']

AVATAR_EMOJIS = {
    'cat': '🐱', 'dog': '🐶', 'fox': '🦊', 'lion': '🦁',
    'bear': '🐻', 'panda': '🐼', 'frog': '🐸', 'butterfly': '🦋',
    'octopus': '🐙', 'unicorn': '🦄', 'dino': '🦖', 'rocket': '🚀',
}


class Student(models.Model):
    user          = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student')
    avatar_slug   = models.CharField(max_length=20, default='rocket')
    total_stars   = models.PositiveIntegerField(default=0)
    unlocked_avatars = models.JSONField(default=list, blank=True)
    skill_ratings = models.JSONField(default=dict, blank=True)  # {topic: {correct: int, total: int}}
    grade         = models.PositiveSmallIntegerField(null=True, blank=True,
                        help_text='School grade the child is in; the home page opens on it by default.')
    created_at    = models.DateTimeField(auto_now_add=True)
    free_until    = models.DateField(null=True, blank=True,
                        help_text='Free access until this day included (competition reward). See quiz/plans.py.')

    def avatar_emoji(self):
        return AVATAR_EMOJIS.get(self.avatar_slug, '🚀')

    def __str__(self):
        return f'{self.user.username} ({self.avatar_emoji()})'


class ProblemInteraction(models.Model):
    user               = models.ForeignKey(User, on_delete=models.CASCADE, related_name='interactions')
    topic              = models.CharField(max_length=50, db_index=True)
    level              = models.CharField(max_length=10, default='medium')
    is_correct         = models.BooleanField()
    points_earned      = models.PositiveSmallIntegerField(default=0)
    time_taken_seconds = models.PositiveSmallIntegerField(default=0)
    error_type         = models.CharField(max_length=60, blank=True, default='',
                             help_text='Misconception category for wrong answers')
    item               = models.CharField(max_length=20, blank=True, default='',
                             help_text='The basic fact answered, for fact-fluency skills (e.g. "7×8"); see quiz/facts.py')
    review             = models.JSONField(null=True, blank=True, default=None,
                             help_text='The question as shown and the answer given, for the day review (quiz/activity.py)')
    entry              = models.ForeignKey('CompetitionEntry', null=True, blank=True, on_delete=models.CASCADE,
                             related_name='answers', help_text='Set when answered in a competition')
    slot               = models.PositiveSmallIntegerField(null=True, blank=True, help_text='Question number in the competition paper')
    source             = models.CharField(max_length=12, blank=True, default='', db_index=True,
                             help_text="Where it was answered: 'game', 'mission', 'competition'; blank = practice/other")
    game_run           = models.ForeignKey('GameRun', null=True, blank=True, on_delete=models.SET_NULL,
                             related_name='answers', help_text='The game run this answer belongs to')
    created_at         = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        mark = '✓' if self.is_correct else '✗'
        return f'{self.user.username} {mark} {self.topic} ({self.level})'


class GameRun(models.Model):
    """One run of an arcade game (quiz/game_views.py): what was played, how far, how well. Its answers are
    ProblemInteraction rows (source='game', game_run=this), so they also count in Progress like practice."""
    MODES = (('challenge', 'Challenge'), ('explore', 'Explore'))
    user        = models.ForeignKey(User, on_delete=models.CASCADE, related_name='game_runs')
    game        = models.CharField(max_length=20, default='leap')
    topic       = models.CharField(max_length=50, db_index=True)
    mode        = models.CharField(max_length=10, choices=MODES, default='challenge')
    level_start = models.CharField(max_length=10)
    level_end   = models.CharField(max_length=10, help_text='Level reached (the game adapts during the run)')
    answered    = models.PositiveSmallIntegerField(default=0)
    correct     = models.PositiveSmallIntegerField(default=0)
    stars       = models.PositiveSmallIntegerField(default=0, help_text='The run score: stars earned')
    best_streak = models.PositiveSmallIntegerField(default=0)
    seconds     = models.PositiveIntegerField(default=0, help_text='Time spent answering')
    outcome     = models.CharField(max_length=10, blank=True, default='',
                      help_text="crossed / hearts / limit; blank while running or when the child left")
    started_at  = models.DateTimeField(auto_now_add=True, db_index=True)
    ended_at    = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        return f'{self.user.username} {self.game}/{self.topic} {self.correct}/{self.answered}'


class ParentProfile(models.Model):
    """Guardian/parent account linked to one or more student children."""
    user     = models.OneToOneField(User, on_delete=models.CASCADE, related_name='parent_profile')
    children = models.ManyToManyField(User, related_name='parents', blank=True,
                   help_text='Student accounts this parent is linked to')
    created_at = models.DateTimeField(auto_now_add=True)
    email_verified_at = models.DateTimeField(null=True, blank=True,
                   help_text='When the parent clicked the confirmation link sent to user.email')

    @property
    def email_verified(self):
        return self.email_verified_at is not None

    def __str__(self):
        return f'Parent: {self.user.username}'


class ParentLinkRequest(models.Model):
    """An adult who knows a child's password asks to follow a child who already has a parent (quiz/accounts.py).
    Nothing is shared until a parent already linked approves it."""
    parent     = models.ForeignKey(ParentProfile, on_delete=models.CASCADE, related_name='link_requests')
    child      = models.ForeignKey(User, on_delete=models.CASCADE, related_name='parent_link_requests')
    created_at = models.DateTimeField(auto_now_add=True)
    approved   = models.BooleanField(null=True, blank=True, help_text='None while waiting')
    decided_at = models.DateTimeField(null=True, blank=True)
    decided_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='+')

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        state = 'pending' if self.approved is None else ('approved' if self.approved else 'refused')
        return f'{self.parent.user.username} → {self.child.username} ({state})'


class ParentAssignment(models.Model):
    """A skill topic assigned by a parent to a specific child student.

    One row per assignment *event*: re-assigning a completed topic creates a
    new row so the history (when it was assigned, started, finished, how long
    it took) stays visible to both the parent and the child.
    """
    DEFAULT_GOAL = 10

    parent     = models.ForeignKey(ParentProfile, on_delete=models.CASCADE, related_name='assignments')
    student    = models.ForeignKey(User, on_delete=models.CASCADE, related_name='parent_assignments')
    topic_slug = models.CharField(max_length=50, db_index=True)
    note       = models.CharField(max_length=200, blank=True)
    goal       = models.PositiveSmallIntegerField(default=DEFAULT_GOAL,
                     help_text='Questions the child must answer for the assignment to count as done')
    assigned_at  = models.DateTimeField(auto_now_add=True)
    started_at   = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    questions_done     = models.PositiveSmallIntegerField(default=0)
    correct_done       = models.PositiveSmallIntegerField(default=0)
    time_spent_seconds = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-assigned_at']

    def __str__(self):
        done = '✓' if self.completed_at else '○'
        return f'{done} {self.parent.user.username} → {self.student.username}: {self.topic_slug}'

    @property
    def is_done(self):
        return self.completed_at is not None

    @property
    def progress_pct(self):
        if self.completed_at:
            return 100
        if not self.goal:
            return 0
        return min(100, round(self.questions_done / self.goal * 100))

    @property
    def accuracy_pct(self):
        return round(self.correct_done / self.questions_done * 100) if self.questions_done else None

    @property
    def minutes_spent(self):
        return round(self.time_spent_seconds / 60)

    def record_answer(self, is_correct, seconds, now=None):
        """Fold one answered question into this assignment; auto-completes at the goal."""
        now = now or timezone.now()
        if self.started_at is None:
            self.started_at = now
        self.questions_done += 1
        if is_correct:
            self.correct_done += 1
        self.time_spent_seconds += max(0, int(seconds or 0))
        if self.completed_at is None and self.goal and self.questions_done >= self.goal:
            self.completed_at = now
        self.save(update_fields=['started_at', 'questions_done', 'correct_done',
                                 'time_spent_seconds', 'completed_at'])


# ── Skill taxonomy (Grade → Domain → Skill) ──────────────────────────────────
# Editable in the admin; replaces the hardcoded TOPIC_GROUPS / SKILL_MAP lists.
# The AI editorial studio assigns new problems to a Skill, and AI search
# matches a kid's or parent's description against Skill descriptions/keywords.

from .answers import ANSWER_TYPES  # noqa: E402

SUBJECT_MATH = 'math'
SUBJECT_FR   = 'fr'
SUBJECTS = [
    (SUBJECT_MATH, 'Mathématiques'),
    (SUBJECT_FR,   'Français'),
]


class SkillDomain(models.Model):
    slug     = models.SlugField(max_length=60, unique=True)
    subject  = models.CharField(max_length=12, choices=SUBJECTS, default=SUBJECT_MATH, db_index=True)
    name_en  = models.CharField(max_length=120)
    name_fr  = models.CharField(max_length=120, blank=True)
    icon     = models.CharField(max_length=8, default='🧩')
    grade    = models.PositiveSmallIntegerField(null=True, blank=True,
                   help_text='School grade (3, 5…). Blank = general / any grade.')
    order    = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        g = f'G{self.grade} ' if self.grade else ''
        return f'{g}{self.name_en}'


class Skill(models.Model):
    slug            = models.SlugField(max_length=60, unique=True,
                          help_text='Stable id; matches the generator key for code-backed skills.')
    domain          = models.ForeignKey(SkillDomain, related_name='skills', on_delete=models.PROTECT)
    name_en         = models.CharField(max_length=120)
    name_fr         = models.CharField(max_length=120, blank=True)
    description_en  = models.TextField(blank=True,
                          help_text='What the exercise looks like to a child. Used by AI search & classification.')
    description_fr  = models.TextField(blank=True)
    keywords_en     = models.TextField(blank=True,
                          help_text='Comma-separated phrases a kid or parent might use to describe this skill.')
    keywords_fr     = models.TextField(blank=True)
    curriculum_ref  = models.CharField(max_length=120, blank=True,
                          help_text='e.g. PFEQ section / progression code')
    answer_type     = models.CharField(max_length=20, choices=ANSWER_TYPES, blank=True,
                          help_text='Default typed-answer format. Blank = infer from the problem.')
    generator_slug  = models.CharField(max_length=60, blank=True,
                          help_text='Key in quiz.generators.GENERATORS for code-backed skills.')
    prereq          = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    next_skill      = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    mastery_next    = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    downgrade       = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    level_sequence  = models.JSONField(default=list, blank=True,
                          help_text="e.g. ['easy', 'medium', 'hard']")
    is_active       = models.BooleanField(default=True)
    order           = models.PositiveIntegerField(default=0)
    created_at      = models.DateTimeField(auto_now_add=True)
    updated_at      = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['domain__order', 'order', 'id']

    def __str__(self):
        return f'{self.slug} — {self.name_en}'

    @property
    def grade(self):
        return self.domain.grade

    @property
    def subject(self):
        return self.domain.subject


class SearchQuery(models.Model):
    """
    Every AI search a kid or parent runs.  Kept for two reasons: the editorial
    team can see what people look for that we don't cover yet (content gaps),
    and we can measure whether search results get practised/assigned.
    """
    user       = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='searches')
    lang       = models.CharField(max_length=5, default='fr')
    query      = models.TextField(blank=True)
    has_image  = models.BooleanField(default=False)
    engine     = models.CharField(max_length=10, default='llm')       # 'llm' | 'keyword'
    results    = models.JSONField(default=list, blank=True)           # [{slug, score, why}]
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        who = self.user.username if self.user else 'anon'
        return f'{who}: {self.query[:50]!r} → {[r.get("slug") for r in self.results][:3]}'


# ── Competitions (quiz/competitions.py) ───────────────────────────────────────

class Competition(models.Model):
    """A maths competition. The admin sets the date; everything else has a default.

    Each child gets one sitting of `duration_minutes`, started whenever they like between
    opens (on `date`) and closes (on the last of `days`). No cash prizes: a leaderboard, and the
    top `winners` of each grade get a free month. Same paper structure for every child of a grade
    (same skills and levels, slot by slot), different numbers for each child."""
    date             = models.DateField(help_text='Competition day')
    title_fr         = models.CharField(max_length=120, blank=True, help_text='Empty: « Compétition du <date> »')
    title_en         = models.CharField(max_length=120, blank=True)
    opens_at_time    = models.TimeField(default=datetime.time(9, 0), help_text='Children can start from this time (Toronto time)')
    closes_at_time   = models.TimeField(default=datetime.time(20, 0), help_text='Last moment to answer')
    days             = models.PositiveSmallIntegerField(default=1, help_text='2 = the whole weekend (closes on the second day)')
    duration_minutes = models.PositiveSmallIntegerField(default=60)
    questions        = models.PositiveSmallIntegerField(default=40, help_text='Questions per paper')
    grades           = models.JSONField(default=list, blank=True, help_text='Empty: every grade')
    winners          = models.PositiveSmallIntegerField(default=5, help_text='Top N of each grade get a free month')
    rewards_given_at = models.DateTimeField(null=True, blank=True, editable=False)
    published        = models.BooleanField(default=True, help_text='Shown on the announcements page')
    blueprint        = models.JSONField(default=dict, blank=True, editable=False,
                         help_text='{grade: [slot, ...]} built on the first entry of that grade')
    seed             = models.PositiveIntegerField(default=0, editable=False)
    created_at       = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return self.title('fr')

    def title(self, lang):
        t = self.title_fr if lang == 'fr' else (self.title_en or self.title_fr)
        if t:
            return t
        from django.utils import formats
        return (f'Compétition du {self.date.day} {formats.date_format(self.date, "F Y")}' if lang == 'fr'
                else f'Competition — {self.date:%B} {self.date.day}, {self.date.year}')

    def _at(self, day, t):
        from datetime import datetime
        from django.utils import timezone
        return timezone.make_aware(datetime.combine(day, t))

    @property
    def end_date(self):
        return self.date + datetime.timedelta(days=max(1, self.days) - 1)

    @property
    def opens_at(self):
        return self._at(self.date, self.opens_at_time)

    @property
    def closes_at(self):
        return self._at(self.end_date, self.closes_at_time)

    def status(self, now=None):
        from django.utils import timezone
        now = now or timezone.now()
        return 'upcoming' if now < self.opens_at else 'open' if now < self.closes_at else 'closed'

    def grade_list(self):
        from .taxonomy import available_grades
        return [g for g in available_grades() if not self.grades or g in self.grades]


class CompetitionEntry(models.Model):
    """One child's sitting. Answers are ProblemInteraction rows with entry set (related_name 'answers')."""
    competition   = models.ForeignKey(Competition, on_delete=models.CASCADE, related_name='entries')
    user          = models.ForeignKey(User, on_delete=models.CASCADE, related_name='competition_entries')
    grade         = models.PositiveSmallIntegerField()
    started_at    = models.DateTimeField(auto_now_add=True)
    deadline      = models.DateTimeField()
    finished_at   = models.DateTimeField(null=True, blank=True)
    last_answer_at = models.DateTimeField(null=True, blank=True)
    next_slot     = models.PositiveSmallIntegerField(default=0)
    score         = models.PositiveSmallIntegerField(default=0)
    correct       = models.PositiveSmallIntegerField(default=0)
    disqualified  = models.BooleanField(default=False, help_text='Hidden from the leaderboard, no reward')
    rewarded      = models.BooleanField(default=False, editable=False, help_text='Got the free month')

    class Meta:
        unique_together = [('competition', 'user')]
        ordering = ['-score', 'last_answer_at']

    def __str__(self):
        return f'{self.user.username} · {self.competition} · G{self.grade} · {self.score} pts'

    @property
    def seconds_used(self):
        end = self.last_answer_at or self.started_at
        return max(0, int((end - self.started_at).total_seconds()))


class CompetitionSignup(models.Model):
    """A child who signed up ahead of a competition (starting it signs up too)."""
    competition = models.ForeignKey(Competition, on_delete=models.CASCADE, related_name='signups')
    user        = models.ForeignKey(User, on_delete=models.CASCADE, related_name='competition_signups')
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('competition', 'user')]

    def __str__(self):
        return f'{self.user.username} · {self.competition}'
