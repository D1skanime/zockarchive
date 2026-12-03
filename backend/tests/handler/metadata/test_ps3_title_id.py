import struct

from handler.metadata.ps3_title_id import (
    extract_title_id_from_sfo,
    resolve_ps3_title_id,
)


def _sfo_with_title_id(title_id: str) -> bytes:
    key = b"TITLE_ID\0"
    value = title_id.encode("ascii") + b"\0"
    key_start = 20 + 16
    data_start = key_start + len(key)
    return b"".join(
        (
            struct.pack("<4sIIII", b"\0PSF", 0x101, key_start, data_start, 1),
            struct.pack("<HHIII", 0, 0, len(value), len(value), 0),
            key,
            value,
        )
    )


def test_sfo_title_id_normalizes_a_valid_ps3_serial():
    assert extract_title_id_from_sfo(_sfo_with_title_id("BCES-01693")) == "BCES01693"


def test_sfo_evidence_wins_only_when_the_path_agrees():
    evidence = resolve_ps3_title_id(
        _sfo_with_title_id("BCES-01693"), "The Last of Us (BCES01693)"
    )

    assert evidence.serial == "BCES01693"
    assert evidence.conflict is False


def test_conflicting_sfo_and_path_ids_do_not_select_a_release():
    evidence = resolve_ps3_title_id(
        _sfo_with_title_id("BCES-01693"), "The Last of Us (BCUS98174)"
    )

    assert evidence.serial is None
    assert evidence.conflict is True


def test_malformed_sfo_has_no_title_id_evidence():
    assert extract_title_id_from_sfo(b"\0PSF") is None
