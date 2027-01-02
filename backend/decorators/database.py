import functools
from contextlib import nullcontext

from fastapi import HTTPException, status
from sqlalchemy import event
from sqlalchemy.exc import ProgrammingError

from logger.logger import log


def owned_writer_domain(*, shared=False):
    from handler.filesystem.owned_writer_domain import owned_writer_domain as domain

    return domain(shared=True) if shared else domain()


def join_shared_writer(func):
    """Join an existing shared domain without weakening standalone calls."""

    def shared(_args, _kwargs):
        from handler.filesystem.owned_writer_domain import shared_writer_is_current

        return shared_writer_is_current()

    func._owned_writer_shared_when = shared
    return func


def scan_shared_writer(func):
    """Share local reservation for scan-owned inventory transactions."""

    def shared(_args, _kwargs):
        from handler.database.scan_write_fence import current_scan_write_context
        from handler.filesystem.owned_writer_domain import shared_writer_is_current

        return current_scan_write_context() is not None or shared_writer_is_current()

    func._owned_writer_shared_when = shared
    return func


def begin_session(func):
    # Operation transitions own their locks and must also work after revocation.
    operation_repository = func.__module__ in {
        "handler.database.scan_operations_handler",
        "handler.database.scan_operation_lifecycle",
    }

    read_only = func.__name__.startswith(
        ("get_", "list_", "count_", "find_", "search_", "has_", "exists_")
    ) and not func.__name__.startswith("get_or_create")
    serialize = not operation_repository and not read_only

    def fence(session):
        from handler.database.scan_write_fence import fence_bound_session

        return nullcontext() if operation_repository else fence_bound_session(session)

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        shared_selector = getattr(func, "_owned_writer_shared_when", None)
        shared = bool(shared_selector and shared_selector(args, kwargs))
        if serialize:
            from handler.database.scan_write_fence import current_scan_write_context
            from handler.filesystem.owned_writer_domain import (
                exclusive_writer_is_current,
            )
            from handler.scan_folder_write_guard import has_folder_write_guard

            if current_scan_write_context() is not None and has_folder_write_guard():
                shared = not exclusive_writer_is_current()
        # Reuse a caller-provided session so the handler can join an existing unit of work
        if kwargs.get("session") is not None:
            session = kwargs["session"]
            if serialize and "_owned_writer_domain" not in session.info:
                domain = (
                    owned_writer_domain(shared=True)
                    if shared
                    else owned_writer_domain()
                )
                domain.__enter__()
                session.info["_owned_writer_domain"] = domain
                session.info["_owned_writer_shared"] = shared
                if not session.in_transaction():
                    session.begin()
                if not session.info.get("_owned_writer_listener"):

                    def release_domain(current, transaction):
                        if transaction.parent is None:
                            held = current.info.pop("_owned_writer_domain", None)
                            current.info.pop("_owned_writer_shared", None)
                            if held is not None:
                                held.__exit__(None, None, None)

                    event.listen(session, "after_transaction_end", release_domain)
                    session.info["_owned_writer_listener"] = True
            elif serialize and session.info.get("_owned_writer_shared") and not shared:
                from exceptions.storage_exceptions import OwnedWriterBusyError

                raise OwnedWriterBusyError()
            with fence(session):
                return func(*args, **kwargs)

        try:
            from handler.database.base_handler import sync_session

            with (
                (owned_writer_domain(shared=True) if shared else owned_writer_domain())
                if serialize
                else nullcontext()
            ):
                with sync_session.begin() as s:
                    from handler.database.scan_write_fence import (
                        configure_owned_scan_session,
                    )

                    configure_owned_scan_session(s)
                    isolation_selector = getattr(func, "_read_committed_when", None)
                    if isolation_selector is not None and isolation_selector(
                        args, kwargs
                    ):
                        s.connection(
                            execution_options={"isolation_level": "READ COMMITTED"}
                        )
                    kwargs["session"] = s
                    with fence(s):
                        return func(*args, **kwargs)
        except ProgrammingError as exc:
            log.critical(str(exc))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)
            ) from exc

    return wrapper
