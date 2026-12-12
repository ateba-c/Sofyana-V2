"""
accounts.py — who may be linked to whom, and names that are too close to tell apart.

Parent ↔ child links (decided with the owner, 2026-12-12):
* A parent links a child's existing account with that child's username and password; otherwise they create a
  new child account. A username alone, or a name that looks alike, never links anything.
* When the child already has a parent, the new adult only gets a *request*: a parent already linked must approve
  it on their dashboard before the new adult sees anything or can reset the child's password.
* A new username may not differ from an existing one only by capitals, accents, spaces, dashes, dots or
  underscores ("Gaiana intelligente" vs "Gaiana-intelligente"): such twins made a parent follow an empty
  duplicate account while the child worked on her own.
"""
import re
import unicodedata

from django.contrib.auth.models import User
from django.utils import timezone

from . import throttle

REFUSED_COOLDOWN_DAYS = 30      # a refused adult cannot ask again for the same child during this time
PARENT_LINK_LIMIT = 10          # wrong child passwords per parent account per throttle window

_SEPARATORS = re.compile(r'[\s\-_.]+')


def username_key(name):
    """'Gaïana-Intelligente ' → 'gaianaintelligente': what people see as 'the same name'."""
    s = unicodedata.normalize('NFKD', (name or '').strip())
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return _SEPARATORS.sub('', s.casefold())


def username_clash(name):
    """True when an account already has this name or one that only differs by spacing, case or accents."""
    key = username_key(name)
    if not key:
        return False
    if User.objects.filter(username__iexact=(name or '').strip()).exists():
        return True
    # Few thousand accounts at most: a scan is fine and catches accents too (SQLite has no unaccent).
    return any(username_key(u) == key for u in User.objects.values_list('username', flat=True).iterator())


# ── Linking an existing child account ─────────────────────────────────────────

LINKED, ALREADY, REQUESTED, PENDING, REFUSED, BAD, BLOCKED = (
    'linked', 'already', 'requested', 'pending', 'refused', 'bad', 'blocked')


def link_child(request, parent, child_username, child_password):
    """Try to link ``parent`` to the child account with these credentials. Returns (outcome, child or None)."""
    from django.contrib.auth import authenticate
    from .models import ParentLinkRequest

    parent_key = f'parent-{parent.pk}'
    if throttle.blocked('link', child_username) or throttle.blocked('link-parent', parent_key, PARENT_LINK_LIMIT):
        return BLOCKED, None
    match = User.objects.filter(username__iexact=child_username).first()
    child = match and authenticate(request, username=match.username, password=child_password)
    if not (child and hasattr(child, 'student') and not hasattr(child, 'parent_profile')):
        throttle.fail('link', child_username)
        throttle.fail('link-parent', parent_key)
        return BAD, None
    throttle.reset('link', child_username)
    if parent.children.filter(pk=child.pk).exists():
        return ALREADY, child
    if not child.parents.exclude(pk=parent.pk).exists():
        parent.children.add(child)
        return LINKED, child
    # The child already has a parent: ask them.
    reqs = ParentLinkRequest.objects.filter(parent=parent, child=child)
    if reqs.filter(approved__isnull=True).exists():
        return PENDING, child
    since = timezone.now() - timezone.timedelta(days=REFUSED_COOLDOWN_DAYS)
    if reqs.filter(approved=False, decided_at__gte=since).exists():
        return REFUSED, child
    req = ParentLinkRequest.objects.create(parent=parent, child=child)
    notify_parents(request, req)
    return REQUESTED, child


def notify_parents(request, req):
    """Email the parents already linked (confirmed addresses only) that someone asks to follow their child."""
    from django.conf import settings as dj
    from django.core.mail import send_mail
    for p in req.child.parents.exclude(pk=req.parent.pk).exclude(email_verified_at=None).select_related('user'):
        if not p.user.email:
            continue
        body = (f"Bonjour {p.user.username},\n\n"
                f"Le compte parent « {req.parent.user.username} » demande à suivre les progrès de "
                f"{req.child.username} sur Sofyana. Il a saisi le nom d'utilisateur et le mot de passe de l'enfant.\n\n"
                f"Acceptez ou refusez sur votre tableau de bord : {dj.SITE_URL}/parent/\n"
                f"Si vous ne connaissez pas cette personne, refusez et changez le mot de passe de {req.child.username}.\n\n"
                f"— — —\n\n"
                f"Hello {p.user.username},\n\nThe parent account \"{req.parent.user.username}\" asks to follow "
                f"{req.child.username}'s progress on Sofyana. They entered the child's username and password.\n\n"
                f"Approve or refuse on your dashboard: {dj.SITE_URL}/parent/\n"
                f"If you don't know this person, refuse and change {req.child.username}'s password.\n\nSofyana")
        try:
            send_mail('Sofyana : demande de suivi / follow request', body, dj.DEFAULT_FROM_EMAIL, [p.user.email])
        except Exception:
            pass


def decide(parent, request_id, approve):
    """A parent already linked to the child approves or refuses a request. Returns the request or None."""
    from .models import ParentLinkRequest
    req = (ParentLinkRequest.objects.select_related('parent', 'child')
           .filter(pk=request_id, approved__isnull=True, child__parents=parent).first())
    if req is None:
        return None
    req.approved = bool(approve)
    req.decided_at = timezone.now()
    req.decided_by = parent.user
    req.save(update_fields=['approved', 'decided_at', 'decided_by'])
    if approve:
        req.parent.children.add(req.child)
    return req
