"""Shared Redis-backed throttling for failed local password authentication."""

import hashlib
from dataclasses import dataclass

from fastapi import HTTPException, status
from redis.exceptions import RedisError

from handler.redis_handler import sync_cache

MAX_ACCOUNT_FAILURES = 8
MAX_SOURCE_FAILURES = 40
WINDOW_SECONDS = 300
_KEY_PREFIX = "password-auth-fail"


@dataclass(frozen=True)
class PasswordAttemptIdentity:
    """Non-secret identity dimensions used for a bounded failed-login counter."""

    username: str
    client_address: str

    def _key(self, dimension: str, value: str) -> str:
        return f"{_KEY_PREFIX}:{dimension}:{hashlib.sha256(value.encode()).hexdigest()}"

    def account_key(self) -> str:
        return self._key("account", self.username.casefold())

    def source_key(self) -> str:
        return self._key("source", self.client_address)


def _limited(retry_after: int) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail="Too many authentication attempts. Try again later.",
        headers={"Retry-After": str(max(retry_after, 1))},
    )


def _reject_if_limit_reached(key: str, maximum: int) -> None:
    count = sync_cache.get(key)
    if count is not None and int(count) >= maximum:
        raise _limited(sync_cache.ttl(key))


def reject_if_limited(identity: PasswordAttemptIdentity) -> None:
    """Reject when either bounded account or source counter is exhausted."""
    try:
        _reject_if_limit_reached(identity.account_key(), MAX_ACCOUNT_FAILURES)
        _reject_if_limit_reached(identity.source_key(), MAX_SOURCE_FAILURES)
    except HTTPException:
        raise
    except RedisError:
        # Redis is also the browser-session authority; fail closed for password guesses.
        raise _limited(WINDOW_SECONDS) from None


def _increment_with_window(key: str) -> None:
    count = sync_cache.incr(key)
    if count == 1:
        sync_cache.expire(key, WINDOW_SECONDS)


def record_failure(identity: PasswordAttemptIdentity) -> None:
    """Record every failed check in independent account and source windows."""
    try:
        _increment_with_window(identity.account_key())
        _increment_with_window(identity.source_key())
    except RedisError:
        raise _limited(WINDOW_SECONDS) from None


def clear_failures(identity: PasswordAttemptIdentity) -> None:
    """A valid login clears its account counter, never a shared source counter."""
    try:
        sync_cache.delete(identity.account_key())
    except RedisError:
        # Login itself remains available when the best-effort cleanup cannot run.
        return
