"""HTTP protocol observations for the isolated deterministic ZIP64 harness."""

from __future__ import annotations

import shutil
import time
import zipfile
from pathlib import Path
from typing import TypedDict, cast

from deterministic_zip64_d11_observations import observe
from deterministic_zip64_harness_runtime import archive_interval, expire_manifest
from deterministic_zip64_harness_support import (
    CHUNK,
    LARGE_SIZE,
    assert_no_retained_archive,
    cache_inventory,
    digest_tree,
    receipt_detail,
)


class IfRangeInitialReceipt(TypedDict):
    status: int
    accept_ranges_bytes: bool
    etag_present: bool
    content_range_present: bool
    requested_bytes_received: bool


class IfRangeMatchReceipt(TypedDict):
    sent: bool
    status: int | None
    content_range_present: bool
    etag_matches_initial: bool
    requested_bytes_received: bool


class IfRangeDiagnosticReceipt(TypedDict):
    initial: IfRangeInitialReceipt
    match: IfRangeMatchReceipt


def download_extract(
    client, url: str, root: Path, inventory: list[dict[str, int | str]]
) -> dict[str, object]:
    client_root, archive, extracted = (
        root / "client",
        root / "client" / "attachment.zip",
        root / "client" / "extracted",
    )
    client_root.mkdir()
    before, started, first = shutil.disk_usage(root).used, time.monotonic(), None
    with client.stream("GET", url) as response:
        if not response.is_success:
            raise RuntimeError("attachment-status-" + str(response.status_code))
        with archive.open("wb") as output:
            for chunk in response.iter_bytes(CHUNK):
                first = first or time.monotonic()
                output.write(chunk)
    with zipfile.ZipFile(archive) as bundle:
        bundle.extractall(extracted)
    actual = digest_tree(extracted)
    expected = [
        {**row, "relative_path": "SyntheticPS3/" + str(row["relative_path"])}
        for row in inventory
    ]
    if actual != expected:
        raise RuntimeError("extracted-inventory-mismatch")
    large_source = next(row for row in inventory if row["size_bytes"] == LARGE_SIZE)
    large_extracted = next(row for row in actual if row["size_bytes"] == LARGE_SIZE)
    metrics: dict[str, object] = {
        "ttfb_ms": round(((first or time.monotonic()) - started) * 1000, 2),
        "client_attachment_bytes": archive.stat().st_size,
        "temporary_disk_growth": shutil.disk_usage(root).used - before,
        "extraction_hash_match": True,
        "source_large_sha256": large_source["sha256"],
        "extracted_large_sha256": large_extracted["sha256"],
    }
    shutil.rmtree(client_root)
    metrics["client_attachment_removed"] = not client_root.exists()
    return metrics


def _if_range_diagnostic(client, url: str) -> IfRangeDiagnosticReceipt:
    with client.stream("GET", url, headers={"Range": "bytes=0-31"}) as initial:
        etag = initial.headers.get("etag")
        initial_record: IfRangeInitialReceipt = {
            "status": initial.status_code,
            "accept_ranges_bytes": initial.headers.get("accept-ranges") == "bytes",
            "etag_present": etag is not None,
            "content_range_present": "content-range" in initial.headers,
            "requested_bytes_received": len(b"".join(initial.iter_bytes())) == 32,
        }
    if etag is None:
        return {
            "initial": initial_record,
            "match": {
                "sent": False,
                "status": None,
                "content_range_present": False,
                "etag_matches_initial": False,
                "requested_bytes_received": False,
            },
        }
    with client.stream(
        "GET", url, headers={"Range": "bytes=0-31", "If-Range": etag}
    ) as matching:
        match_record: IfRangeMatchReceipt = {
            "sent": True,
            "status": matching.status_code,
            "content_range_present": "content-range" in matching.headers,
            "etag_matches_initial": matching.headers.get("etag") == etag,
            "requested_bytes_received": len(b"".join(matching.iter_bytes())) == 32,
        }
    return {"initial": initial_record, "match": match_record}


def protocol(
    root: Path,
    inventory: list[dict[str, int | str]],
    password: str,
    rom_id: str,
    env: dict[str, str],
    source: Path,
    fixture_storage: Path,
    api_pid: int,
    trace_marker: Path,
    trace_path: Path,
    cache_roots: dict[str, Path],
    if_range_diagnostic_only: bool = False,
) -> dict[str, object]:
    import httpx

    with httpx.Client(base_url="http://127.0.0.1:48156", timeout=120) as client:
        token_response = client.post(
            "/api/token",
            data={
                "grant_type": "password",
                "username": "phase56",
                "password": password,
                "scope": "roms.read",
            },
        )
        if not token_response.is_success:
            raise RuntimeError("protocol-auth")
        client.headers["Authorization"] = (
            "Bearer " + token_response.json()["access_token"]
        )
        manifest = client.post(
            "/api/roms/" + rom_id + "/download-manifests", json={"whole_folder": True}
        )
        if not manifest.is_success:
            detail = manifest.json().get("detail", {})
            code = detail.get("code") if isinstance(detail, dict) else None
            if code in {
                "manifest_folder_inventory_unavailable",
                "manifest_source_changed",
                "manifest_unavailable",
            }:
                raise RuntimeError("protocol-manifest-" + str(code))
            raise RuntimeError("protocol-manifest-" + str(manifest.status_code))
        _opaque, url = (
            manifest.json()["id"],
            "/api/download-manifests/" + manifest.json()["id"] + "/attachment",
        )
        if if_range_diagnostic_only:
            return cast(dict[str, object], _if_range_diagnostic(client, url))
        matrix, cache_before = {}, cache_inventory(cache_roots)
        with client.stream("GET", url, headers={"Range": "bytes=0-31"}) as first:
            if first.status_code == 416:
                cache_after = cache_inventory(cache_roots)
                assert_no_retained_archive(cache_after)
                return {
                    "manifest_created_via_authorized_route": True,
                    "immutable_generation": "unavailable_fail_closed",
                    "range_admission": {
                        "status": first.status_code,
                        "accept_ranges": first.headers.get("accept-ranges", "absent"),
                    },
                    "application_cache": {
                        "inspected_before": cache_before,
                        "inspected_after": cache_after,
                        "no_retained_archive_artifact": True,
                    },
                    "proxy_cache": "unmeasured_no_proxy_started",
                }
            if not first.is_success:
                raise RuntimeError("protocol-initial-range")
            etag = first.headers["etag"]
            next(first.iter_bytes())
        try:
            extraction = download_extract(client, url, root, inventory)
        except Exception as error:
            detail = str(error)
            if detail.startswith(
                ("attachment-status-", "extracted-inventory-mismatch")
            ):
                raise RuntimeError("protocol-extraction-" + detail) from error
            raise RuntimeError(
                "protocol-extraction-"
                + type(error).__name__.lower()
                + "-"
                + receipt_detail(error, root)
            ) from error
        for name, headers, expected in (
            ("full", {}, 200),
            ("range", {"Range": "bytes=4294967296-4294967551"}, 206),
            ("if-range-match", {"Range": "bytes=0-31", "If-Range": etag}, 206),
            ("if-range-mismatch", {"Range": "bytes=0-31", "If-Range": '"other"'}, 200),
            ("if-match-mismatch", {"If-Match": '"other"'}, 412),
            ("invalid-range", {"Range": "bytes=0-1,3-4"}, 416),
            ("unsatisfiable", {"Range": "bytes=999999999999-"}, 416),
        ):
            started = time.monotonic()
            with client.stream("GET", url, headers=headers) as response:
                matrix[name] = {
                    "status": response.status_code,
                    "expected": expected,
                    "ttfb_ms": round((time.monotonic() - started) * 1000, 2),
                }
                if response.status_code != expected:
                    raise RuntimeError("protocol-range-" + name)
                if response.is_success:
                    next(response.iter_bytes())
        disk_before, cache_before = shutil.disk_usage(root).used, cache_inventory(
            cache_roots
        )

        def mutate_source() -> None:
            fixture_storage.chmod(0o700)
            try:
                with (source / "PS3_DISC.SFB").open("ab") as output:
                    output.write(b"x")
            finally:
                fixture_storage.chmod(0o555)

        d11 = observe(
            client=client,
            rom_id=rom_id,
            api_pid=api_pid,
            expire_manifest=lambda manifest_id: expire_manifest(env, manifest_id),
            expected_interval=lambda attachment_url: archive_interval(
                env, attachment_url
            ),
            mutate_source=mutate_source,
            trace_marker=trace_marker,
            trace_path=trace_path,
        )
        cache_after = cache_inventory(cache_roots)
        assert_no_retained_archive(cache_after)
        return {
            "manifest_created_via_authorized_route": True,
            "matrix": matrix,
            "source_members": len(inventory),
            "client_extraction": extraction,
            "d11": {
                **d11,
                "disk": {
                    "temporary_root_growth_bytes": shutil.disk_usage(root).used
                    - disk_before,
                    "inspected_cache_before": cache_before,
                    "inspected_cache_after": cache_after,
                    "no_retained_archive_artifact": True,
                },
            },
        }
