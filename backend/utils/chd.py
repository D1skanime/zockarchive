from pathlib import Path
from typing import Final

from utils.archive_classification import detect_mime_type

CHD_SIGNATURE: Final = b"MComprHD"
CHD_SIGNATURE_LENGTH: Final = 8
CHD_MIN_HEADER_LENGTH: Final = 16
CHD_V5_HEADER_LENGTH: Final = 124
CHD_VERSION_OFFSET: Final = 12
CHD_VERSION_LENGTH: Final = 4
CHD_V5_SHA1_OFFSET: Final = 84
CHD_V5_SHA1_LENGTH: Final = 20
CHD_V5_VERSION: Final = 5
CHD_MIME_TYPE: Final = "application/x-mame-chd"


def is_chd_file(file_path: Path) -> bool:
    """Return whether a path is a CHD by extension or libmagic MIME type."""
    return (
        file_path.suffix.lower() == ".chd"
        or detect_mime_type(file_path) == CHD_MIME_TYPE
    )


def extract_chd_hash(file_path: Path) -> str:
    """Return the embedded combined SHA1 from a valid CHD v5 header."""
    try:
        with open(file_path, "rb") as file:
            header = file.read(CHD_V5_HEADER_LENGTH)
    except OSError:
        return ""

    if (
        len(header) < CHD_MIN_HEADER_LENGTH
        or header[:CHD_SIGNATURE_LENGTH] != CHD_SIGNATURE
    ):
        return ""

    version_end = CHD_VERSION_OFFSET + CHD_VERSION_LENGTH
    version = int.from_bytes(header[CHD_VERSION_OFFSET:version_end], "big")
    if version != CHD_V5_VERSION:
        return ""

    sha1_end = CHD_V5_SHA1_OFFSET + CHD_V5_SHA1_LENGTH
    if len(header) < sha1_end:
        return ""
    return header[CHD_V5_SHA1_OFFSET:sha1_end].hex()
