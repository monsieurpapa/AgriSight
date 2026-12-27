"""
Limit failed sign-ins per account, wherever a password is checked.

Counting per account, not per address, stops guessing spread over many
addresses and leaves colleagues who share one office connection alone. After
LOGIN_FAILURE_LIMIT failures the account refuses new sign-ins, even with the
right password, until LOGIN_FAILURE_WINDOW_SECONDS after the first failure.

- Open sessions are not affected.
- Signing in, or changing the password (a reset included), clears the count.
- Unknown accounts are counted the same way, so the answer does not reveal
  which accounts exist.
- If the cache is down, sign-ins are allowed, as in RateLimitMiddleware.
"""
import hashlib
import logging
import math
import time

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.core.cache import cache
from django.core.exceptions import PermissionDenied

logger = logging.getLogger(__name__)


def _keys(identifiers):
    """One cache key per account named by the given e-mails or usernames."""
    User = get_user_model()
    keys = set()
    for identifier in identifiers:
        # NUL cannot be stored, so no account has it, and PostgreSQL rejects it.
        name = str(identifier or '').replace('\x00', '').strip().lower()
        if not name:
            continue
        user = (User.objects.filter(email__iexact=name).first()
                or User.objects.filter(username__iexact=name).first())
        keys.add(_user_key(user) if user else _hashed(f'unknown:{name}'))
    return keys


def _user_key(user):
    # The password hash is part of the key: a new password starts a new count.
    return _hashed(f'user:{user.pk}:{user.password}')


def _hashed(value):
    return 'login-failures:' + hashlib.sha256(value.encode()).hexdigest()


def seconds_until_allowed(*identifiers):
    """0 when a sign-in may be tried, else how long the account stays locked."""
    wait = 0
    keys = _keys(identifiers)
    try:
        for key in keys:
            if cache.get(key, 0) >= settings.LOGIN_FAILURE_LIMIT:
                wait = max(wait, math.ceil(cache.get(f'{key}:until', 0) - time.time()))
    except Exception as exc:  # cache unavailable: never block users
        logger.warning('Sign-in limit unavailable, allowing attempt: %s', exc)
    return wait


def record_failure(*identifiers):
    window = settings.LOGIN_FAILURE_WINDOW_SECONDS
    keys = _keys(identifiers)
    try:
        for key in keys:
            # add() keeps an existing count and its expiry; incr() is atomic.
            if cache.add(key, 0, timeout=window):
                cache.set(f'{key}:until', time.time() + window, timeout=window)
            try:
                count = cache.incr(key)
            except ValueError:  # expired between the two calls
                continue
            if count == settings.LOGIN_FAILURE_LIMIT:
                logger.warning('Account locked after %s failed sign-ins', count)
    except Exception as exc:  # cache unavailable: never block users
        logger.warning('Sign-in limit unavailable, failure not counted: %s', exc)


class LoginLimitBackend(ModelBackend):
    """
    First in AUTHENTICATION_BACKENDS: stops authenticate() for a locked account.

    It never accepts anyone itself; the backends after it check the password.
    This covers HTTP Basic, Django admin and the allauth pages.
    """

    def authenticate(self, request, username=None, password=None, **credentials):
        if password is not None and seconds_until_allowed(username, *_names(credentials)):
            raise PermissionDenied
        return None


def _names(credentials):
    return [credentials.get(field) for field in ('username', 'email', 'login')]


def count_failed_login(sender, credentials, **kwargs):
    """user_login_failed: every authenticate() that no backend accepted."""
    names = _names(credentials)
    if not seconds_until_allowed(*names):
        record_failure(*names)


def clear_failures(sender, user, **kwargs):
    """user_logged_in"""
    key = _user_key(user)
    try:
        cache.delete_many([key, f'{key}:until'])
    except Exception as exc:  # cache unavailable: never block users
        logger.warning('Sign-in limit unavailable, count not cleared: %s', exc)
