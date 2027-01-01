from .base_handler import DBBaseHandler
from .legacy_detection_mixin import LegacyDetectionMixin
from .legacy_detection_result_mixin import LegacyDetectionResultMixin
from .legacy_impact_identity_mixin import LegacyImpactIdentityMixin
from .legacy_impact_preview_mixin import LegacyImpactPreviewMixin
from .legacy_migrate_mixin import LegacyMigrateMixin
from .legacy_migration_common import (
    LEGACY_DETECTION_TTL_HOURS as LEGACY_DETECTION_TTL_HOURS,
)
from .legacy_migration_common import LegacyDetectionContext as LegacyDetectionContext
from .legacy_migration_common import (
    LegacyDetectionResultError as LegacyDetectionResultError,
)
from .legacy_migration_common import LegacyMigrationOutcome as LegacyMigrationOutcome
from .legacy_migration_common import LegacyRollbackError as LegacyRollbackError
from .legacy_migration_common import LegacyRollbackStatus as LegacyRollbackStatus
from .legacy_migration_common import _LegacyCatalogSelection as _LegacyCatalogSelection
from .legacy_rollback_guard_mixin import LegacyRollbackGuardMixin
from .legacy_rollback_mixin import LegacyRollbackMixin


class DBLegacyMigrationHandler(
    LegacyDetectionMixin,
    LegacyImpactIdentityMixin,
    LegacyImpactPreviewMixin,
    LegacyMigrateMixin,
    LegacyRollbackGuardMixin,
    LegacyRollbackMixin,
    LegacyDetectionResultMixin,
    DBBaseHandler,
):
    @staticmethod
    def _after_migration_flush(_stage: str) -> None:
        pass
