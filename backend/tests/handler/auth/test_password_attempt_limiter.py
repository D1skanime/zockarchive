import pytest
from fastapi import status
from fastapi.exceptions import HTTPException

from handler.auth.password_attempt_limiter import (
    MAX_ACCOUNT_FAILURES,
    MAX_SOURCE_FAILURES,
    PasswordAttemptIdentity,
    clear_failures,
    record_failure,
    reject_if_limited,
)
from handler.redis_handler import sync_cache


def _clear(identity: PasswordAttemptIdentity) -> None:
    sync_cache.delete(identity.account_key(), identity.source_key())


def test_account_limit_applies_across_rotating_sources():
    identities = [
        PasswordAttemptIdentity("target", f"192.0.2.{index}")
        for index in range(MAX_ACCOUNT_FAILURES)
    ]
    try:
        for identity in identities:
            record_failure(identity)

        with pytest.raises(HTTPException) as exc_info:
            reject_if_limited(PasswordAttemptIdentity("target", "198.51.100.1"))

        assert exc_info.value.status_code == status.HTTP_429_TOO_MANY_REQUESTS
    finally:
        for identity in identities:
            _clear(identity)


def test_source_limit_applies_across_many_accounts():
    identities = [
        PasswordAttemptIdentity(f"account-{index}", "192.0.2.10")
        for index in range(MAX_SOURCE_FAILURES)
    ]
    try:
        for identity in identities:
            record_failure(identity)

        with pytest.raises(HTTPException) as exc_info:
            reject_if_limited(PasswordAttemptIdentity("new-account", "192.0.2.10"))

        assert exc_info.value.status_code == status.HTTP_429_TOO_MANY_REQUESTS
    finally:
        for identity in identities:
            _clear(identity)


def test_success_only_clears_the_account_counter():
    identity = PasswordAttemptIdentity("target", "192.0.2.11")
    try:
        record_failure(identity)
        clear_failures(identity)

        assert sync_cache.get(identity.account_key()) is None
        assert int(sync_cache.get(identity.source_key())) == 1
    finally:
        _clear(identity)
