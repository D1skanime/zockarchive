"""Diagnose the exact InnoDB source lock observed by the isolated fixture."""

import json


def verify_wait(wait, case, logical_digest, physical_digest):
    (
        scan_trx,
        holder_trx,
        table,
        index,
        requested,
        requested_mode,
        held_table,
        held_index,
        held,
        held_mode,
    ) = wait
    requested = requested.strip("'")
    held = held.strip("'")
    print(
        "ZA_UAT "
        + json.dumps(
            {
                "case": case,
                "event": "lock_diagnostic",
                "expected_logical": logical_digest,
                "expected_physical": physical_digest,
                "requested": requested,
                "held": held,
                "requested_mode": requested_mode,
                "held_mode": held_mode,
                "table": table,
                "index": index,
            }
        ),
        flush=True,
    )
    expected = (
        min(logical_digest, physical_digest) if physical_digest else logical_digest
    )
    assert table.endswith(".`catalog_source_locks`") and index == "PRIMARY"
    assert held_table == table and held_index == index
    assert requested == expected == held
    assert requested_mode == held_mode == "X"
    return scan_trx, holder_trx, index, expected
