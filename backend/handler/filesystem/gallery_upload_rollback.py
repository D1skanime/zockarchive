"""Compensate a failed gallery metadata write using owned file capabilities."""

import os
import shutil
import tempfile
from contextlib import contextmanager

from exceptions.storage_exceptions import MissingStorageTargetError
from handler.filesystem.storage_access import (
    OwnedDelete,
    OwnedRead,
    OwnedReplace,
    open_owned_access,
)
from handler.filesystem.storage_policy import StorageOperation


def _version(stat):
    return (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)


class GalleryCommitIndeterminateError(RuntimeError):
    """The database commit may have succeeded; retain the published image."""


class GalleryUploadRollback:
    def __init__(self, storage, path, backup, had_file):
        self.storage = storage
        self.path = path
        self.backup = backup
        self.had_file = had_file
        self.published_version = None
        self.published_attempted = False
        self.commit_attempted = False

    def commit_started(self):
        self.commit_attempted = True

    def published(self):
        self.published_attempted = True
        with open_owned_access(
            self.storage, StorageOperation.READ, self.path
        ) as source:
            assert isinstance(source, OwnedRead)
            self.published_version = _version(os.fstat(source.fileno()))

    def restore(self):
        if not self.published_attempted:
            return
        if self.published_version is None:
            raise RuntimeError("Gallery publication identity could not be recorded")
        with open_owned_access(
            self.storage, StorageOperation.READ, self.path
        ) as source:
            assert isinstance(source, OwnedRead)
            if _version(os.fstat(source.fileno())) != self.published_version:
                raise RuntimeError("Gallery upload was replaced before rollback")
        if self.had_file:
            self.backup.seek(0)
            with open_owned_access(
                self.storage, StorageOperation.OVERWRITE, self.path
            ) as target:
                assert isinstance(target, OwnedReplace)
                with target.binary_file(unique=True) as destination:
                    shutil.copyfileobj(self.backup, destination)
        else:
            try:
                with open_owned_access(
                    self.storage, StorageOperation.DELETE, self.path
                ) as target:
                    assert isinstance(target, OwnedDelete)
                    target.delete()
            except MissingStorageTargetError:
                pass


@contextmanager
def protect_gallery_upload(storage, path):
    """Capture existing bytes before publication; caller owns writer domain."""
    with tempfile.TemporaryFile(dir=os.environ.get("TMPDIR")) as backup:
        had_file = False
        try:
            with open_owned_access(storage, StorageOperation.READ, path) as source:
                assert isinstance(source, OwnedRead)
                before = _version(os.fstat(source.fileno()))
                with source.binary_file() as source_file:
                    shutil.copyfileobj(source_file, backup)
                if _version(os.fstat(source.fileno())) != before:
                    raise RuntimeError("Gallery file changed during backup")
                had_file = True
        except MissingStorageTargetError:
            pass
        protection = GalleryUploadRollback(storage, path, backup, had_file)
        try:
            yield protection
        except BaseException as error:
            if protection.commit_attempted:
                raise GalleryCommitIndeterminateError(
                    "Gallery database commit outcome is unknown; image retained"
                ) from error
            protection.restore()
            raise
