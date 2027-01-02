from typing import TYPE_CHECKING

from .catalog_source_lock import catalog_source_locks as catalog_source_locks
from .intelligence_review import (
    IntelligenceReviewCase,
    IntelligenceReviewCaseEvidence,
    IntelligenceReviewGeneration,
    IntelligenceReviewObservation,
    IntelligenceReviewObservationDay,
    IntelligenceReviewOutbox,
    IntelligenceReviewRecovery,
)
from .intelligence_review_selection import (
    IntelligenceReviewSelection,
    IntelligenceReviewSelectionItem,
)
from .metadata_catalog import (
    CatalogEntry,
    CatalogGeneration,
    CatalogIdentifier,
    CatalogLocalizedText,
    CatalogLocalLink,
    CatalogRelease,
)
from .metadata_catalog_coverage import CatalogCoverageBuild, CatalogCoveragePlatform
from .metadata_catalog_editorial import (
    CatalogContributionConflict,
    CatalogCurationEvent,
)
from .metadata_catalog_editorial_job import (
    CatalogEditorialJob,
    CatalogEditorialJobEvent,
    CatalogEditorialJobResult,
    CatalogEditorialTask,
)
from .metadata_catalog_evidence_editorial import (
    CatalogEvidenceGroup,
    CatalogEvidenceIndependentSource,
    CatalogEvidenceIndex,
    CatalogEvidenceIndexBuild,
    CatalogEvidenceReview,
    CatalogEvidenceReviewEvent,
)
from .metadata_catalog_history import CatalogGenerationEvent
from .metadata_catalog_identifier_review import CatalogIdentifierContributionDecision
from .metadata_catalog_identity_conflicts import (
    CatalogIdentityConflictBuild,
    CatalogIdentityConflictDecision,
    CatalogIdentityConflictGroup,
    CatalogIdentityConflictMember,
)
from .metadata_catalog_provider_projection import (
    CatalogContributionProvider,
    CatalogContributionProviderBuild,
)
from .metadata_catalog_publication import (
    CatalogPublication,
    CatalogPublicationChange,
    CatalogPublicationShard,
)
from .metadata_catalog_revision import CatalogEditorialNamespaceRevision
from .metadata_catalog_search_index import (
    CatalogSearchTitle,
    CatalogTitleGram,
    CatalogTitleIndexBuild,
)
from .metadata_catalog_selection import (
    CatalogEditorialConflictSelectionItem,
    CatalogEditorialSelection,
    CatalogEditorialSelectionItem,
)
from .metadata_learning import (
    MetadataLearningCandidate,
    MetadataLearningCandidateToken,
    MetadataLearningEvent,
    MetadataLearningLink,
    MetadataLearningModelState,
)
from .pc_automation import PcAutomationQueue
from .scan_collection import ScanCollectionFolder
from .scan_folder_decision import ScanFolderDecision, ScanFolderDecisionEvent
from .scan_folder_inventory import (
    FolderInventoryObservation,
    FolderInventoryRun,
    FolderInventoryWork,
)
from .scan_folder_review_request import ScanFolderReviewRequest
from .scan_inventory import ScanInventoryBaseline, ScanMetadataRetry
from .scan_operation import ScanExecutionSlot, ScanOperation, ScanOperationItem
from .setup_folder_exclusion import SetupFolderExclusion

if TYPE_CHECKING:
    from .rom_version_transition import RomVersionTransition


def __getattr__(name: str):
    """Defer transition provenance until model-package initialization finishes."""
    if name == "RomVersionTransition":
        from .rom_version_transition import RomVersionTransition

        return RomVersionTransition
    raise AttributeError(name)


__all__ = [
    "CatalogPublicationChange",
    "CatalogPublication",
    "CatalogPublicationShard",
    "CatalogEditorialNamespaceRevision",
    "CatalogIdentifierContributionDecision",
    "CatalogGenerationEvent",
    "CatalogIdentityConflictBuild",
    "CatalogIdentityConflictDecision",
    "CatalogIdentityConflictGroup",
    "CatalogIdentityConflictMember",
    "CatalogContributionProvider",
    "CatalogContributionProviderBuild",
    "CatalogEditorialSelection",
    "CatalogEditorialConflictSelectionItem",
    "CatalogEditorialSelectionItem",
    "CatalogSearchTitle",
    "CatalogTitleGram",
    "CatalogTitleIndexBuild",
    "CatalogCurationEvent",
    "CatalogEditorialJob",
    "CatalogEditorialJobEvent",
    "CatalogEditorialJobResult",
    "CatalogEvidenceGroup",
    "CatalogEvidenceIndependentSource",
    "CatalogEvidenceIndex",
    "CatalogEvidenceIndexBuild",
    "CatalogEvidenceReview",
    "CatalogEvidenceReviewEvent",
    "CatalogEditorialTask",
    "CatalogContributionConflict",
    "CatalogCoverageBuild",
    "CatalogCoveragePlatform",
    "IntelligenceReviewCase",
    "IntelligenceReviewCaseEvidence",
    "IntelligenceReviewGeneration",
    "IntelligenceReviewObservation",
    "IntelligenceReviewObservationDay",
    "IntelligenceReviewOutbox",
    "IntelligenceReviewRecovery",
    "IntelligenceReviewSelection",
    "IntelligenceReviewSelectionItem",
    "PcAutomationQueue",
    "MetadataLearningEvent",
    "MetadataLearningCandidate",
    "MetadataLearningCandidateToken",
    "MetadataLearningLink",
    "MetadataLearningModelState",
    "ScanCollectionFolder",
    "ScanFolderDecision",
    "ScanFolderDecisionEvent",
    "ScanFolderReviewRequest",
    "FolderInventoryRun",
    "FolderInventoryWork",
    "FolderInventoryObservation",
    "ScanExecutionSlot",
    "ScanInventoryBaseline",
    "ScanMetadataRetry",
    "ScanOperation",
    "ScanOperationItem",
    "SetupFolderExclusion",
    "CatalogEntry",
    "CatalogGeneration",
    "CatalogIdentifier",
    "CatalogLocalLink",
    "CatalogLocalizedText",
    "CatalogRelease",
    "RomVersionTransition",
]
