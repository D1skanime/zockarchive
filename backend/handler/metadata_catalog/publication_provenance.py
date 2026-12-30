"""Conservative allow-list for source labels transported in a public package."""

import ipaddress
import re
from urllib.parse import urlsplit

_SAFE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._:+-]{0,159}$")
_ALLOWED = {
    "kind",
    "license",
    "source",
    "source_namespace",
    "source_release",
    "review_reference",
}


def public_reference(value: str) -> bool:
    """Allow simple labels or public HTTPS references without credentials or query."""
    if not isinstance(value, str):
        return False
    if _SAFE.fullmatch(value):
        return True
    if len(value) > 2048:
        return False
    try:
        parsed = urlsplit(value)
        host = parsed.hostname
        if (
            parsed.scheme != "https"
            or not host
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or parsed.port not in {None, 443}
            or host == "localhost"
            or host.endswith((".local", ".internal"))
        ):
            return False
        try:
            return ipaddress.ip_address(host).is_global
        except ValueError:
            return "." in host and all(
                part and re.fullmatch(r"[A-Za-z0-9-]+", part)
                for part in host.split(".")
            )
    except ValueError:
        return False


def public_provenance(value: dict) -> bool:
    """Reject unknown keys, private endpoints and nonportable source values."""
    return bool(value) and all(
        isinstance(key, str) and key in _ALLOWED and public_reference(item)
        for key, item in value.items()
    )


def public_label(value: str, *, allow_empty: bool = False) -> bool:
    return isinstance(value, str) and (
        (allow_empty and not value) or bool(_SAFE.fullmatch(value))
    )
