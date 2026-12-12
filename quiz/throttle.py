"""
Tiny failure throttle for password checks (login, linking a child account).

Counts failures per (action, username) in the cache for WINDOW seconds; after
LIMIT failures the action is refused until the window expires.  Nothing is
written to the database and no IP address is kept: the key is the username.
"""
from django.core.cache import cache

LIMIT = 5
WINDOW = 15 * 60


def _key(action, username):
    return f'throttle:{action}:{(username or "").strip().lower()}'


def blocked(action, username, limit=LIMIT):
    return cache.get(_key(action, username), 0) >= limit


def fail(action, username):
    key = _key(action, username)
    if cache.add(key, 1, WINDOW):
        return
    try:
        cache.incr(key)
    except ValueError:
        cache.set(key, 1, WINDOW)


def reset(action, username):
    cache.delete(_key(action, username))
