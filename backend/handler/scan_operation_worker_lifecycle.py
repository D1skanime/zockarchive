"""Lease heartbeat, socket progress, and terminal state for scan attempts."""

from handler.database.scan_write_fence import ScanWriteRejected


class AttemptSocketManager:
    def __init__(self, manager):
        self.manager = manager

    async def emit(self, event, data=None, *args, **kwargs):
        from handler.scan_operation_worker import check_worker_boundary

        check_worker_boundary()
        if event == "scan:scanning_rom" and isinstance(data, dict):
            from utils.scan_provider_observation import current_provider_observation

            observed = current_provider_observation()
            data = data | {
                "is_identifying": bool(
                    data.get("is_identifying")
                    and observed is not None
                    and observed.invoked
                    and observed.requests > 0
                )
            }
        if event in {"scan:done", "scan:done_ko"}:
            return
        return await self.manager.emit(event, data, *args, **kwargs)


def _heartbeat(repository, context, stop, failures):
    while not stop.wait(10):
        try:
            repository.renew_worker_lease(context, seconds=60)
        except ScanWriteRejected:
            return
        except Exception as error:
            failures.append(error)
            return


def _finish(repository, identity, context, state, **kwargs):
    current = repository.execution(identity)
    if current["attempt_id"] != context.attempt_id:
        return None
    if current["state"] == "stopping":
        from handler.filesystem.owned_content_proof import owned_verifier_idle

        if not owned_verifier_idle():
            repository.note_execution_cause(
                identity, current["version"], "worker_stop_unconfirmed", "check_worker"
            )
            return None
        return repository.confirm_stopped(
            identity, current["version"], context.attempt_id
        )
    if current["state"] != "running":
        return None
    return repository.transition(
        identity, current["version"], context.attempt_id, state, **kwargs
    )


def _failure_outcome(error):
    from handler.scan_operation_checkpoint import SourceEvidenceRejected

    if isinstance(error, SourceEvidenceRejected):
        return "blocked", error.code, "new_scan"
    from exceptions.storage_read import (
        MissingMappedContentError,
        StaleMappedReadError,
        UnreachableMappedStorageError,
    )
    from handler.filesystem.owned_content_proof import owned_content_proof_timed_out
    from handler.filesystem.storage_access import IndeterminateOwnedPublicationError

    if owned_content_proof_timed_out(error):
        return "failed", "owned_content_verification_timeout", "check_storage"

    if isinstance(error, StaleMappedReadError):
        return "blocked", "mapping_changed", "new_scan"
    if isinstance(error, UnreachableMappedStorageError):
        return "blocked", "source_unavailable", "check_storage"
    if isinstance(error, MissingMappedContentError):
        return "blocked", "source_changed", "new_scan"
    if isinstance(error, IndeterminateOwnedPublicationError):
        return "blocked", "indeterminate_owned_publication", "check_storage"
    return "failed", "worker_failed", "retry"


def persist_active_platform(platform):
    """Persist the worker's current platform only while its attempt owns the lease."""
    from handler.scan_operation_worker import (
        DBScanOperationsHandler,
        active_scan_worker,
        current_scan_write_context,
    )

    context = current_scan_write_context()
    if context is None or not active_scan_worker():
        return
    from endpoints.responses.scan_operations import ScanOperationPlatform

    descriptor = ScanOperationPlatform(
        id=platform.id, name=platform.custom_name or platform.name
    )
    repository = DBScanOperationsHandler()
    checkpoint = repository.execution(context.operation_id)["checkpoint"]
    repository.worker_update(
        context,
        checkpoint=checkpoint
        | {
            "active_platform": {
                "attempt_id": context.attempt_id,
                **descriptor.model_dump(),
            }
        },
    )
