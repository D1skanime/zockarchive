"""Bounded file evidence for local inventory checkpoints.

Descriptor bytes are hashed locally and never retained. File identity is
checked against the directory observation before and after the read.
"""

import hashlib
import json
import os
from pathlib import PurePosixPath

from handler.filesystem.storage_access import directory_signature
from handler.filesystem.storage_policy import StorageOperation

DESCRIPTOR_LIMIT = 64 * 1024
DESCRIPTORS = frozenset({".m3u", ".cue", ".gdi"})


def entry_evidence(context, path, metadata):
    signature = directory_signature(metadata)
    descriptor_digest = None
    if PurePosixPath(path).suffix.lower() in DESCRIPTORS:
        with context.open(StorageOperation.READ, path) as capability:
            with capability.binary_file() as source:
                if directory_signature(os.fstat(source.fileno())) != signature:
                    raise ValueError("descriptor_changed")
                content = source.read(DESCRIPTOR_LIMIT + 1)
                if len(content) > DESCRIPTOR_LIMIT:
                    raise ValueError("descriptor_too_large")
                if directory_signature(os.fstat(source.fileno())) != signature:
                    raise ValueError("descriptor_changed")
                descriptor_digest = hashlib.sha256(content).hexdigest()
    return json.dumps([*signature, descriptor_digest], separators=(",", ":"))
