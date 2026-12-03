"""Neutral persisted-evidence contract shared by manifest database and I/O code."""

from dataclasses import dataclass

DOWNLOAD_MANIFEST_BLOCK_HASH_ALGORITHM = "sha256"
DOWNLOAD_MANIFEST_BLOCK_HASH_REVISION = "za-block-sha256-v1"
DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES = 4 * 1024 * 1024


@dataclass(frozen=True)
class DownloadManifestBlockEvidence:
    ordinal: int
    byte_length: int
    sha256: str


@dataclass(frozen=True)
class DownloadManifestMemberEvidence:
    destination: str
    size_bytes: int
    sha256: str
    snapshot: str
    mtime_ns: int
    device: int | None
    inode: int | None
    crc32: int
    block_digests: tuple[DownloadManifestBlockEvidence, ...]
    immutable_generation: str | None = None
