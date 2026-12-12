"""
QA Studio operations: scope / permissions, ingestion, votes, generator-change
detection, queues and export.  Views and management commands go through here.
"""
from django.db.models import Count, Q
from django.db.models import F as models_F
from django.utils import timezone

from quiz.models import Skill

from . import certification, sampling, taxonomy
from .lint import checklist_from_lint, lint_payload
from .models import CRITERIA_KEYS, AuditEntry, QuestionSample, ReviewerProfile

APPROVE, REWORK, REJECT, REOPEN = 'approve', 'rework', 'reject', 'reopen'


class QAError(Exception):
    """A refused action, with a message for the reviewer."""


# ── permissions & scope ───────────────────────────────────────────────────────

def profile_for(user):
    if not user.is_authenticated:
        return None
    prof = getattr(user, 'qa_profile', None)
    if prof is None and user.is_superuser:
        prof, _ = ReviewerProfile.objects.get_or_create(
            user=user, defaults={'role': ReviewerProfile.MASTER, 'all_skills': True})
    return prof


def is_master(user):
    prof = profile_for(user)
    return bool(prof and prof.is_master)


def scoped_skills(prof):
    """Skills a reviewer may act on."""
    qs = Skill.objects.select_related('domain')
    if prof is None:
        return qs.none()
    if prof.is_master or prof.all_skills:
        return qs
    cond = Q(pk__in=prof.skills.values('pk')) | Q(domain__in=prof.domains.all())
    if prof.grades:
        cond |= Q(domain__grade__in=prof.grades)
    return qs.filter(cond)


def can_act(prof, sample):
    return prof is not None and scoped_skills(prof).filter(pk=sample.skill_id).exists()


# ── ingestion ─────────────────────────────────────────────────────────────────

def ingest(skill, count, user=None):
    """Create ``count`` new samples for a skill, spread over its levels. Returns the new samples."""
    from quiz import applications
    if applications.is_template_skill(skill.slug):
        return ingest_templates(skill, per_template=max(1, count), user=user)
    levels = sampling.levels_for(skill)
    known = set(QuestionSample.objects.filter(skill=skill).values_list('fingerprint', flat=True))
    created, attempts = [], 0
    while len(created) < count and attempts < count * 6:
        level = levels[(len(created) + attempts) % len(levels)]
        attempts += 1
        seed = sampling.new_seed()
        payload = sampling.generate(skill.slug, level, seed)
        fp = sampling.fingerprint(payload)
        if fp in known:                       # same problem already in the bank
            continue
        known.add(fp)
        created.append(_store(skill, level, seed, payload, fp, user))
    certification.cert_for(skill)
    return created


def ingest_templates(skill, per_template=3, template_ids=None, user=None):
    """Applications: ``per_template`` new samples for every checked template whose *home* grade
    (its first grade) is the skill's grade, or only ``template_ids``. A template is reviewed once,
    on its own samples, and its approval counts for every grade it serves (quiz.applications.live_ids)."""
    from quiz import applications
    grade, kind = applications.ALL_SKILLS[skill.slug], applications.kind_of(skill.slug)
    if template_ids:
        pool = [t for t in applications.for_grade(grade, kind=kind) if t.id in set(template_ids)]
    else:
        pool = [t for t in applications.for_grade(grade, kind=kind) if t.grades[0] == grade]
    known = set(QuestionSample.objects.filter(skill=skill).values_list('fingerprint', flat=True))
    created = []
    for t in pool:
        made, attempts = 0, 0
        while made < per_template and attempts < per_template * 6:
            attempts += 1
            seed = sampling.new_seed()
            payload = sampling.generate(skill.slug, t.level, seed, template=t.id)
            fp = sampling.fingerprint(payload)
            if fp in known:
                continue
            known.add(fp)
            created.append(_store(skill, t.level, seed, payload, fp, user))
            made += 1
    certification.cert_for(skill)
    applications.invalidate()
    return created


def _store(skill, level, seed, payload, fp, user):
    findings = lint_payload(payload, skill.slug)
    errors = [f for f in findings if f['severity'] == 'error']
    s = QuestionSample.objects.create(
        skill=skill, level=level, seed=seed, payload=payload, fingerprint=fp,
        status=QuestionSample.FLAGGED if errors else QuestionSample.UNREVIEWED,
        lint=findings, checklist=checklist_from_lint(findings),
    )
    AuditEntry.objects.create(sample=s, user=user, action='created', note=f'{skill.slug} · {level} · seed {seed}')
    if errors:
        AuditEntry.objects.create(sample=s, user=None, action='lint_flagged',
                                  note='; '.join(f"{f['rule']}: {f['message']}" for f in errors)[:2000])
    return s


# ── generator-change detection ────────────────────────────────────────────────

def refresh(sample):
    """Re-run the generator with the sample's seed. If the output changed, the review no longer applies."""
    if sample.seed < 0:                   # a student report we could not reproduce: keep what the child saw
        return False
    try:
        payload = sampling.generate(sample.skill.slug, sample.level, sample.seed,
                                    template=sampling.template_of(sample.payload))
    except KeyError:
        return False
    fp = sampling.fingerprint(payload)
    if fp == sample.fingerprint:
        return False
    previous = sample.status
    was_ai_approved = sample.ai_approved
    findings = lint_payload(payload, sample.skill.slug)
    sample.payload, sample.fingerprint, sample.lint = payload, fp, findings
    sample.stale = True
    sample.ai_approved = False
    sample.checklist = checklist_from_lint(findings)
    if any(f['severity'] == 'error' for f in findings):
        sample.status = QuestionSample.FLAGGED
    else:
        sample.status = QuestionSample.UNREVIEWED
    sample.save()
    AuditEntry.objects.create(sample=sample, user=None, action='generator_changed',
                              note=f'Le générateur a changé : la question a été régénérée (statut précédent : {previous}).')
    if previous == QuestionSample.APPROVED or was_ai_approved:
        certification.recompute(sample.skill)
    return True


def refresh_all(skills=None):
    qs = QuestionSample.objects.select_related('skill')
    if skills is not None:
        qs = qs.filter(skill__in=skills)
    changed = 0
    touched = set()
    for s in qs.iterator():
        if refresh(s):
            changed += 1
            touched.add(s.skill_id)
    for skill in Skill.objects.filter(pk__in=touched):
        certification.recompute(skill)
    return changed


# ── votes & edits ─────────────────────────────────────────────────────────────

def clean_checklist(raw):
    return {k: bool(raw.get(k)) for k in CRITERIA_KEYS if k in raw}


def vote(sample, user, action, checklist=None, note=''):
    prof = profile_for(user)
    if not can_act(prof, sample):
        raise QAError("Cette compétence n'est pas dans votre périmètre.")
    checklist = clean_checklist(checklist or {})
    note = (note or '').strip()
    if action == APPROVE:
        missing = [k for k in CRITERIA_KEYS if not checklist.get(k)]
        if missing:
            raise QAError('Cochez les 6 critères avant d’approuver (manquants : ' + ', '.join(missing) + ').')
        if sample.proposal:
            raise QAError('Une correction est proposée pour cette question : envoyez-la en retouche, '
                          'ou annulez la correction avant d’approuver.')
        sample.status = QuestionSample.APPROVED
    elif action == REWORK:
        if not note and not sample.proposal:
            raise QAError('Expliquez la retouche demandée (commentaire ou correction proposée).')
        sample.status = QuestionSample.FLAGGED
    elif action == REJECT:
        if not note:
            raise QAError('Indiquez pourquoi la question est rejetée.')
        sample.status = QuestionSample.REJECTED
    elif action == REOPEN:
        sample.status = QuestionSample.UNREVIEWED
    else:
        raise QAError(f'Action inconnue : {action}')
    sample.checklist = checklist
    sample.stale = False
    sample.ai_approved = False
    sample.reviewed_by, sample.reviewed_at = user, timezone.now()
    sample.save()
    AuditEntry.objects.create(sample=sample, user=user, action=action, note=note)
    from quiz import applications
    if applications.is_template_skill(sample.skill.slug):
        applications.invalidate()          # a template may have just gone live (or been blocked)
    return certification.recompute(sample.skill)


def save_proposal(sample, user, proposal, note=''):
    prof = profile_for(user)
    if not can_act(prof, sample):
        raise QAError("Cette compétence n'est pas dans votre périmètre.")
    sample.proposal = proposal or None
    sample.save(update_fields=['proposal', 'updated_at'])
    AuditEntry.objects.create(sample=sample, user=user, action='proposal_saved' if proposal else 'proposal_cleared',
                              note=note)


def comment(sample, user, text):
    text = (text or '').strip()
    if not text:
        raise QAError('Commentaire vide.')
    if profile_for(user) is None:
        raise QAError('Accès refusé.')
    AuditEntry.objects.create(sample=sample, user=user, action='comment', note=text[:4000])


# ── queues ────────────────────────────────────────────────────────────────────

TABS = {
    'todo':     [QuestionSample.UNREVIEWED],
    'flagged':  [QuestionSample.FLAGGED],
    'approved': [QuestionSample.APPROVED],
    'all':      None,
    'students': None,          # filtered on student_reports below
}

REPORT_REASONS = {
    'wrong_answer': ('La bonne réponse est fausse', 'The right answer is wrong'),
    'unclear':      ("La question n'est pas claire", 'The question is not clear'),
    'picture':      ('Le dessin est bizarre ou ne s’affiche pas', 'The picture looks wrong or does not show'),
    'other':        ('Autre chose', 'Something else'),
}


def _same_question(raw, seen):
    """Is ``seen`` (as localized for the child) the question ``raw`` produces? Compares what the child saw."""
    import copy
    from quiz.labels import localize_problem
    lang = 'fr' if seen.get('prompt_fr') else 'en'
    loc = localize_problem(copy.deepcopy(raw), lang)
    view = lambda q: (q.get('prompt_fr'), q.get('prompt_en'), q.get('correct_answers'),
                      [c.get('label') for c in q.get('choices') or []], q.get('shape_data'))
    return view(loc) == view(seen)


def student_report(slug, level, seed, payload, user, reason, text=''):
    """A student tester flags the question they just answered. Never changes approvals or
    certification (one tap must not hide a skill): it queues the exact question for a human."""
    skill = Skill.objects.filter(slug=slug).first()
    if skill is None:
        return None
    exact = None
    if seed is not None:
        try:
            regenerated = sampling.generate(slug, level, int(seed), template=sampling.template_of(payload))
            if _same_question(regenerated, payload):
                exact = regenerated
        except Exception:
            exact = None
    stored = exact if exact is not None else payload
    fp = sampling.fingerprint(stored)
    sample = QuestionSample.objects.filter(skill=skill, fingerprint=fp).first()
    if sample is None:
        sample = _store(skill, level, int(seed) if exact is not None else -1, stored, fp, None)
    QuestionSample.objects.filter(pk=sample.pk).update(student_reports=models_F('student_reports') + 1)
    label = REPORT_REASONS.get(reason, REPORT_REASONS['other'])[0]
    AuditEntry.objects.create(sample=sample, user=user, action='student_report',
                              note=(label + (f' — « {text.strip()[:300]} »' if text and text.strip() else '')))
    # §5.7.4: Student 🚩 report on a French question sends the sample back to human review
    # and degrades the skill if it drops below threshold (never auto-dismissed by AI).
    if getattr(skill.domain, 'subject', 'math') == 'fr':
        sample.refresh_from_db()
        changed_fields = []
        if sample.ai_approved:
            sample.ai_approved = False
            changed_fields.append('ai_approved')
        if sample.status in (QuestionSample.UNREVIEWED, QuestionSample.APPROVED):
            sample.status = QuestionSample.FLAGGED
            changed_fields.append('status')
        if changed_fields:
            sample.save(update_fields=changed_fields + ['updated_at'])
        certification.recompute(skill)
    return sample


def with_ai(qs):
    """Annotate samples with their current AI verdict / risk (latest finished review of the current output)."""
    from django.db.models import OuterRef, Subquery

    from .models import AIReview
    latest = (AIReview.objects.filter(sample=OuterRef('pk'), fingerprint=OuterRef('fingerprint'), pending=False)
              .order_by('-created_at', '-id'))
    return qs.annotate(ai_verdict=Subquery(latest.values('verdict')[:1]),
                       ai_risk=Subquery(latest.values('risk')[:1]))


def queue(skills, tab='todo'):
    qs = with_ai(QuestionSample.objects.filter(skill__in=skills).select_related('skill', 'skill__domain'))
    if tab == 'ai_issues':        # unreviewed, the AI found something: most risky first
        return (qs.filter(status=QuestionSample.UNREVIEWED, ai_verdict__in=['minor', 'major'])
                .order_by('-ai_risk', 'id'))
    if tab == 'ai_clean':         # unreviewed, the AI found nothing: quick human confirmation
        return qs.filter(status=QuestionSample.UNREVIEWED, ai_verdict='clean').order_by(
            'skill__domain__grade', 'skill__order', 'id')
    if tab == 'students':
        return qs.filter(student_reports__gt=0).order_by('-student_reports', '-updated_at')
    statuses = TABS.get(tab)
    if statuses:
        qs = qs.filter(status__in=statuses)
    if tab == 'todo':
        # review the riskiest first; samples the AI hasn't seen yet come after the risky ones
        from django.db.models import F
        return qs.order_by(F('ai_risk').desc(nulls_last=True), 'skill__domain__grade', 'skill__order', 'id')
    return qs.order_by('skill__domain__grade', 'skill__domain__order', 'skill__order', 'level', 'id')


def next_sample(skills, current=None, skill=None):
    """Spec §4.2: unreviewed first; once exhausted, fall back to re-reviewing approved samples."""
    base = QuestionSample.objects.filter(skill__in=skills)
    if skill is not None:
        base = base.filter(skill=skill)
    if current is not None:
        base = base.exclude(pk=current.pk)
    from django.db.models import F
    base = with_ai(base)
    for statuses in ([QuestionSample.UNREVIEWED], [QuestionSample.APPROVED]):
        qs = base.filter(status__in=statuses)
        if statuses == [QuestionSample.APPROVED]:
            qs = qs.order_by('reviewed_at', 'id')            # least recently reviewed first
        else:
            qs = qs.order_by(F('ai_risk').desc(nulls_last=True), 'skill__domain__grade', 'skill__order', 'id')
        s = qs.first()
        if s:
            return s
    return None


def skill_rows(skills):
    """Per-skill counts for the navigation panel."""
    counts = {}
    for row in (QuestionSample.objects.filter(skill__in=skills)
                .values('skill_id', 'status').annotate(n=Count('id'))):
        counts.setdefault(row['skill_id'], {})[row['status']] = row['n']
    certs = {c.skill_id: c for c in certification.SkillCertification.objects.filter(skill__in=skills)}
    rows = []
    for sk in skills.select_related('domain').order_by('domain__grade', 'domain__order', 'order', 'id'):
        c = counts.get(sk.pk, {})
        cert = certs.get(sk.pk)
        threshold = cert.threshold if cert else certification.SkillCertification._meta.get_field('threshold').get_default()
        approved = c.get(QuestionSample.APPROVED, 0)
        rows.append({
            'skill': sk,
            'path': taxonomy.path(sk),
            'approved': approved,
            'threshold': threshold,
            'pct': min(100, round(approved / threshold * 100)) if threshold else 100,
            'todo': c.get(QuestionSample.UNREVIEWED, 0),
            'flagged': c.get(QuestionSample.FLAGGED, 0),
            'rejected': c.get(QuestionSample.REJECTED, 0),
            'total': sum(c.values()),
            'state': cert.state if cert else 'LOCKED',
            'override': cert.override if cert else '',
            'live': cert.is_live if cert else False,
        })
    return rows


def global_metrics(skills):
    qs = QuestionSample.objects.filter(skill__in=skills)
    by = dict(qs.values_list('status').annotate(n=Count('id')))
    certs = certification.SkillCertification.objects.filter(skill__in=skills)
    return {
        'skills': skills.count(),
        'certified': certs.filter(state='CERTIFIED').count(),
        'degraded': certs.filter(state='DEGRADED').count(),
        'todo': by.get(QuestionSample.UNREVIEWED, 0),
        'flagged': by.get(QuestionSample.FLAGGED, 0),
        'approved': by.get(QuestionSample.APPROVED, 0),
        'rejected': by.get(QuestionSample.REJECTED, 0),
        'total': sum(by.values()),
    }


# ── export (spec §7.1 question schema) ────────────────────────────────────────

def export_item(sample, lang='fr'):
    q = sampling.render_question(sample.payload, sample.skill.slug, lang)
    table = q.get('table')
    if table:
        head = '| ' + ' | '.join(table['headers']) + ' |\n|' + '---|' * len(table['headers'])
        body = '\n'.join('| ' + ' | '.join(r) + ' |' for r in table['rows'])
        raw, fmt = q.get(f'prompt_{lang}', '') + '\n\n' + head + '\n' + body, 'MARKDOWN_TABLE'
    else:
        raw, fmt = q.get(f'prompt_{lang}', ''), ('IMAGE_PROMPT' if q.get('shape_data') else 'PLAIN_TEXT')
    options = [{'id': f'opt{i + 1}', 'label': str(c.get('label', '')),
                'distractor_rationale': c.get(f'feedback_{lang}') or c.get('error_type', '')}
               for i, c in enumerate(q.get('choices') or [])]
    level_tier = {'easy': 1, 'medium': 2, 'hard': 3, 'resolution': 3}
    return {
        'id': sample.code,
        'taxonomy': taxonomy.ids(sample.skill),
        'difficulty_tier': level_tier.get(sample.level, 1),
        'level': sample.level,
        'seed': sample.seed,
        'q_type': q.get('q_type'),
        'prompt': {'raw_text': raw, 'format_type': fmt},
        'options': options,
        'correct_option_index': sampling.correct_index(q),
        'correct_answers': q.get('correct_answers', []),
        'hint': q.get(f'hint_{lang}', ''),
        'status': sample.status,
        'quality_checklist': {k: bool(sample.checklist.get(k)) for k in CRITERIA_KEYS},
        'lint': sample.lint,
        'proposal': sample.proposal,
        'audit_trail': [
            {'reviewer_id': str(a.user_id or 'system'), 'reviewer_name': a.actor,
             'timestamp': a.created_at.isoformat(), 'action': a.action, 'note': a.note}
            for a in sample.audit.all()
        ],
    }


# ── Applications ──────────────────────────────────────────────────────────────

def application_info(sample):
    """What a reviewer needs to judge a story sample: its template, live status, blind solve, mistakes."""
    from quiz import applications
    from quiz.applications import engine

    from .models import AIReview
    tid = (sample.payload or {}).get('template')
    if not applications.is_template_skill(sample.skill.slug) or not tid:
        return None
    t = applications.templates().get(tid)
    st = applications.template_status().get(tid, {'human': 0, 'ai': 0, 'blocked': False})
    blind = (AIReview.objects.filter(sample=sample, fingerprint=sample.fingerprint, model__startswith='blind:')
             .order_by('-created_at', '-id').first())
    return {
        'id': tid,
        'title': t.title if t else '(modèle supprimé)',
        'schema_label': engine.SCHEMAS.get(t.schema, t.schema) if t else '',
        'level': t.level if t else sample.level,
        'grades': t.grades if t else [],
        'skills': t.skills if t else [],
        'approved': st['human'], 'ai_clean': st['ai'], 'blocked': st['blocked'],
        'ai_approval': applications.ai_approval(), 'threshold': applications.threshold(),
        'live': tid in applications.live_ids(),
        'mistakes': sample.payload.get('misconceptions') or [],
        'blind': blind,
    }
