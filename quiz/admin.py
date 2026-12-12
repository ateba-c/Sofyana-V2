from django.contrib import admin
from .models import (QuizSet, Question, Choice, Pair, StudentSession, Student, ProblemInteraction,
                     SkillDomain, Skill, SearchQuery)


@admin.register(SearchQuery)
class SearchQueryAdmin(admin.ModelAdmin):
    """What kids and parents look for — spot content gaps here."""
    list_display  = ['created_at', 'user', 'lang', 'short_query', 'has_image', 'engine', 'top_slugs']
    list_filter   = ['engine', 'lang', 'has_image']
    search_fields = ['query', 'user__username']
    readonly_fields = ['user', 'lang', 'query', 'has_image', 'engine', 'results', 'created_at']
    date_hierarchy = 'created_at'

    @admin.display(description='Query')
    def short_query(self, obj):
        return (obj.query[:70] + '…') if len(obj.query) > 70 else obj.query

    @admin.display(description='Top results')
    def top_slugs(self, obj):
        return ', '.join(r.get('slug', '') for r in obj.results[:3]) or '—'


# ── Skill taxonomy ───────────────────────────────────────────────────────────

class SkillInline(admin.TabularInline):
    model = Skill
    fields = ['order', 'slug', 'name_en', 'name_fr', 'answer_type', 'is_active']
    extra = 0
    show_change_link = True
    ordering = ['order', 'id']


@admin.register(SkillDomain)
class SkillDomainAdmin(admin.ModelAdmin):
    list_display  = ['icon', 'name_en', 'name_fr', 'subject', 'grade', 'order', 'skill_count']
    list_display_links = ['name_en']
    list_editable = ['order']
    list_filter   = ['subject', 'grade']
    search_fields = ['name_en', 'name_fr', 'slug']
    inlines       = [SkillInline]

    @admin.display(description='Skills')
    def skill_count(self, obj):
        return obj.skills.count()


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display  = ['slug', 'name_en', 'name_fr', 'domain', 'answer_type', 'has_description', 'is_active']
    list_filter   = ['domain__subject', 'domain__grade', 'domain', 'answer_type', 'is_active']
    search_fields = ['slug', 'name_en', 'name_fr', 'description_en', 'description_fr', 'keywords_en', 'keywords_fr']
    autocomplete_fields = ['prereq', 'next_skill', 'mastery_next', 'downgrade']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        (None, {'fields': ['slug', 'domain', 'order', 'is_active', ('name_en', 'name_fr')]}),
        ('What the exercise looks like (used by AI search & classification)', {
            'fields': ['description_en', 'description_fr', 'keywords_en', 'keywords_fr', 'curriculum_ref']}),
        ('Answers & generation', {'fields': ['answer_type', 'generator_slug']}),
        ('Learning path', {'fields': ['prereq', 'next_skill', 'mastery_next', 'downgrade', 'level_sequence']}),
        ('Timestamps', {'fields': ['created_at', 'updated_at'], 'classes': ['collapse']}),
    ]

    @admin.display(boolean=True, description='Described')
    def has_description(self, obj):
        return bool(obj.description_en or obj.description_fr)


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 3


class PairInline(admin.TabularInline):
    model = Pair
    extra = 2


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display  = ['order', 'q_type', 'prompt_en', 'points', 'time_limit']
    list_filter   = ['q_type', 'quiz_set']
    inlines       = [ChoiceInline, PairInline]


class QuestionInline(admin.StackedInline):
    model  = Question
    extra  = 1
    show_change_link = True


@admin.register(QuizSet)
class QuizSetAdmin(admin.ModelAdmin):
    list_display = ['title_en', 'created_at']
    inlines      = [QuestionInline]


@admin.register(StudentSession)
class StudentSessionAdmin(admin.ModelAdmin):
    list_display = ['quiz_set', 'started_at', 'score', 'max_score', 'language']
    readonly_fields = ['answers']


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display  = ['user', 'avatar_slug', 'total_stars', 'free_until', 'created_at']
    readonly_fields = ['skill_ratings', 'created_at']


@admin.register(ProblemInteraction)
class ProblemInteractionAdmin(admin.ModelAdmin):
    list_display  = ['user', 'topic', 'level', 'is_correct', 'points_earned', 'created_at']
    list_filter   = ['topic', 'level', 'is_correct']
    readonly_fields = ['created_at']


# ── Competitions (quiz/competitions.py) ──────────────────────────────────────

import datetime  # noqa: E402

from django.contrib import messages  # noqa: E402

from .models import Competition, CompetitionEntry, CompetitionSignup  # noqa: E402


@admin.register(Competition)
class CompetitionAdmin(admin.ModelAdmin):
    """Set the date and save: hours, length, questions and winners have defaults.
    Actions: repeat a competition on the next 4 weekends; give the free month to the winners
    (after the competition closed and suspicious entries were disqualified)."""
    list_display = ['date', '__str__', 'state', 'days', 'opens_at_time', 'closes_at_time', 'signups', 'entry_count',
                    'rewards_given_at', 'published']
    list_editable = ['published']
    actions = ['repeat_weekends', 'give_rewards']
    fieldsets = [
        (None, {'fields': ['date', 'days', 'published']}),
        ('Optional', {'classes': ['collapse'], 'fields': [
            'title_fr', 'title_en', 'opens_at_time', 'closes_at_time', 'duration_minutes', 'questions', 'grades', 'winners']}),
    ]

    @admin.display(description='Status')
    def state(self, obj):
        return obj.status()

    @admin.display(description='Signed up')
    def signups(self, obj):
        from .competitions import signup_count
        return signup_count(obj)

    @admin.display(description='Entries')
    def entry_count(self, obj):
        return obj.entries.count()

    def view_on_site(self, obj):
        return f'/competitions/{obj.pk}/'

    @admin.action(description='Repeat on the next 4 weekends (same settings, Saturdays)')
    def repeat_weekends(self, request, queryset):
        made = []
        for comp in queryset:
            day = comp.date + datetime.timedelta(days=(5 - comp.date.weekday()) % 7 or 7)
            for _ in range(4):
                if not Competition.objects.filter(date=day).exists():
                    Competition.objects.create(
                        date=day, days=comp.days, opens_at_time=comp.opens_at_time, closes_at_time=comp.closes_at_time,
                        duration_minutes=comp.duration_minutes, questions=comp.questions, grades=comp.grades,
                        winners=comp.winners, published=comp.published)
                    made.append(day.isoformat())
                day += datetime.timedelta(days=7)
        messages.info(request, f'Created: {", ".join(made)}' if made else 'Those weekends already have a competition.')

    @admin.action(description='Give the free month to the winners (closed competitions)')
    def give_rewards(self, request, queryset):
        from .competitions import give_rewards
        for comp in queryset:
            if comp.status() != 'closed':
                messages.warning(request, f'{comp}: not closed yet.')
                continue
            names = give_rewards(comp)
            messages.info(request, f'{comp}: free month for {", ".join(names) or "nobody new"}.')


@admin.register(CompetitionEntry)
class CompetitionEntryAdmin(admin.ModelAdmin):
    """Results, ranked like the leaderboard (score, then time). Tick 'disqualified' to remove an entry
    (before giving the rewards)."""
    list_display = ['competition', 'grade', 'user', 'score', 'correct', 'next_slot', 'minutes', 'rewarded', 'disqualified']
    list_editable = ['disqualified']
    list_filter = ['competition', 'grade', 'disqualified', 'rewarded']
    search_fields = ['user__username']
    ordering = ['competition', 'grade', '-score', 'last_answer_at']
    readonly_fields = ['competition', 'user', 'grade', 'started_at', 'deadline', 'finished_at', 'last_answer_at',
                       'next_slot', 'score', 'correct', 'rewarded']

    @admin.display(description='Min')
    def minutes(self, obj):
        return round(obj.seconds_used / 60)


@admin.register(CompetitionSignup)
class CompetitionSignupAdmin(admin.ModelAdmin):
    list_display = ['competition', 'user', 'created_at']
    list_filter = ['competition']
    search_fields = ['user__username']


from .models import ParentLinkRequest


@admin.register(ParentLinkRequest)
class ParentLinkRequestAdmin(admin.ModelAdmin):
    list_display = ('parent', 'child', 'created_at', 'approved', 'decided_by', 'decided_at')
    list_filter = ('approved',)
    raw_id_fields = ('parent', 'child', 'decided_by')
