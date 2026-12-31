"""Linux directory cookies for bounded descriptor-backed listings."""

import ctypes
import os
import sys


class _Dirent(ctypes.Structure):
    _fields_ = [
        ("inode", ctypes.c_uint64),
        ("offset", ctypes.c_int64),
        ("length", ctypes.c_ushort),
        ("kind", ctypes.c_ubyte),
        ("name", ctypes.c_char * 256),
    ]


def directory_entry(descriptor, cookie):
    # fdopendir/readdir/seekdir are provided by both supported Linux C libraries.
    if sys.platform != "linux" or ctypes.sizeof(ctypes.c_long) != 8:
        raise OSError("directory_platform")
    libc = ctypes.CDLL(None, use_errno=True)
    libc.fdopendir.argtypes = (ctypes.c_int,)
    libc.fdopendir.restype = ctypes.c_void_p
    libc.seekdir.argtypes = (ctypes.c_void_p, ctypes.c_long)
    libc.readdir.argtypes = (ctypes.c_void_p,)
    libc.readdir.restype = ctypes.POINTER(_Dirent)
    libc.telldir.argtypes = (ctypes.c_void_p,)
    libc.telldir.restype = ctypes.c_long
    libc.closedir.argtypes = (ctypes.c_void_p,)
    duplicate = os.dup(descriptor)
    stream = libc.fdopendir(duplicate)
    if not stream:
        os.close(duplicate)
        raise OSError(ctypes.get_errno(), "directory_listing")
    try:
        libc.seekdir(stream, cookie)
        ctypes.set_errno(0)
        entry = libc.readdir(stream)
        if not entry:
            code = ctypes.get_errno()
            if code:
                raise OSError(code, "directory_listing")
            return None
        following = libc.telldir(stream)
        if following < 0 or following == cookie:
            raise OSError("directory_cookie")
        return following, os.fsdecode(bytes(entry.contents.name))
    finally:
        libc.closedir(stream)
