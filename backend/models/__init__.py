from typing import TYPE_CHECKING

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
from .metadata_learning import (
    MetadataLearningCandidate,
    MetadataLearningCandidateToken,
    MetadataLearningEvent,
    MetadataLearningLink,
    MetadataLearningModelState,
)
from .pc_automation import PcAutomationQueue
from .scan_collection import ScanCollectionFolder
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
