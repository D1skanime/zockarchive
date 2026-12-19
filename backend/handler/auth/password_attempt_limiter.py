"""Shared Redis-backed throttling for failed local password authentication."""

import hashlib
from dataclasses import dataclass

from fastapi import HTTPException, status
from redis.exceptions import RedisError

from handler.redis_handler import sync_cache

MAX_FAILURES = 8
WINDOW_SECONDS = 300
_KEY_PREFIX = "password-auth-fail"


@dataclass(frozen=True)
class PasswordAttemptIdentity:
    """Non-secret identity dimensions used for a bounded failed-login counter."""

    username: str
    client_address: str

    def cache_key(self) -> str:
        material = f"{self.username.casefold()}\x00{self.client_address}".encode()
        return f"{_KEY_PREFIX}:{hashlib.sha256(material).hexdigest()}"


def _limited(retry_after: int) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail="Too many authentication attempts. Try again later.",
        headers={"Retry-After": str(max(retry_after, 1))},
    )


def reject_if_limited(identity: PasswordAttemptIdentity) -> None:
    """Reject before password verification once this source/account pair is bounded."""
    try:
        count = sync_cache.get(identity.cache_key())
        if count is not None and int(count) >= MAX_FAILURES:
            raise _limited(sync_cache.ttl(identity.cache_key()))
    except HTTPException:
        raise
    except RedisError:
        # Redis is also the browser-session authority; fail closed for password guesses.
        raise _limited(WINDOW_SECONDS) from None


def record_failure(identity: PasswordAttemptIdentity) -> None:
    """Atomically record a failed check with a finite recovery window."""
    try:
        key = identity.cache_key()
        count = sync_cache.incr(key)
        if count == 1:
            sync_cache.expire(key, WINDOW_SECONDS)
    except RedisError:
        raise _limited(WINDOW_SECONDS) from None


def clear_failures(identity: PasswordAttemptIdentity) -> None:
    """A successful password login clears only its matching bounded counter."""
    try:
        sync_cache.delete(identity.cache_key())
    except RedisError:
        # Login itself remains available when the best-effort cleanup cannot run.
        return
