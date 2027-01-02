"""Controlled RQ scan race for the disposable catalog UAT runner."""


def inspect_collection_inventory(admin_user, command):
    import json

    from tests.handler.scan_regression_support import use_reviewable_cartridge_mapping

    from handler.database.base_handler import sync_session
    from handler.scan_folder_inventory import (
        begin_folder_inventory,
        continue_folder_inventory,
    )
    from handler.scan_folder_review import get_review_inventory
    from models.storage import PlatformStorageMapping

    use_reviewable_cartridge_mapping(command)
    with sync_session.begin() as session:
        mapping = session.get(
            PlatformStorageMapping, command["commands"][0]["mapping_id"]
        )
        mapping.platform.slug = mapping.platform.fs_slug = "gb"
        mapping_id, revision = mapping.id, mapping.version
    run = begin_folder_inventory(mapping_id, revision, admin_user.id, "DE - Version")
    for _ in range(20):
        run = continue_folder_inventory(
            mapping_id, revision, admin_user.id, run.run_id, run.generation
        )
        if run.complete or run.status not in {"pending", "revalidating"}:
            break
    page = get_review_inventory(
        mapping_id,
        revision,
        admin_user.id,
        run.run_id,
        run.generation,
        "DE - Version",
        None,
    )
    print(
        "ZA_UAT "
        + json.dumps(
            {
                "event": "collection_inventory",
                "status": page["status"],
                "complete": page["complete"],
                "cases": page["cases"],
                "candidates": page["candidates"],
            }
        ),
        flush=True,
    )
    assert page["complete"] and not page["cases"]


def run_race(
    admin_user, command, real_queue, *, missing, collection=False, rollback=False
):
    import json
    import subprocess  # nosec B404, fixed local worker command
    import sys
    import time
    from pathlib import Path

    from sqlalchemy import func, select, text
    from tests.handler.scan_regression_support import (
        PREFIX,
        use_reviewable_cartridge_mapping,
    )

    from handler.database.base_handler import sync_session
    from handler.database.catalog_platform_fence import (
        lock_catalog_platforms,
        lock_catalog_storage_roots,
    )
    from handler.database.catalog_source_fence import (
        lock_catalog_sources,
        logical_source_identity,
        physical_source_identity,
    )
    from handler.database.catalog_source_mutation import lock_source_mutation
    from handler.database.scan_operations_handler import DBScanOperationsHandler
    from models.rom import Rom, RomSourceDirectoryIdentity
    from models.storage import PlatformStorageMapping
    from tasks.scan_operation_dispatch import dispatch_operation
    from utils.rom_source_key import rom_source_key

    use_reviewable_cartridge_mapping(command)
    target = "DE - Version" if collection else "Phase34-Synthetic.bin"
    if collection:
        command["commands"][0]["options"] = [["relative_path", target]]
        physical_stat = Path("/phase34/owned/library/GB GameBoy/DE - Version").stat()
    with sync_session.begin() as s:
        mapping = s.get(PlatformStorageMapping, command["commands"][0]["mapping_id"])
        if collection:
            mapping.platform.slug = "gb"
            mapping.platform.fs_slug = "gb"
        platform_id = mapping.platform_id
        rom_id = None
        if collection:
            single = Rom(
                platform_id=platform_id,
                fs_path="GB GameBoy",
                fs_name="Individual.gb",
                name="Existing individual game",
            )
            s.add(single)
        if not missing:
            row = Rom(
                platform_id=platform_id,
                fs_path="GB GameBoy",
                fs_name=target,
                name="Before correction",
            )
            s.add(row)
            s.flush()
            rom_id = row.id
        mapping_id, root_id = mapping.id, mapping.storage_root_id
        if not missing and collection:
            s.add(
                RomSourceDirectoryIdentity(
                    rom_id=rom_id,
                    storage_root_id=root_id,
                    device=physical_stat.st_dev,
                    inode=physical_stat.st_ino,
                )
            )
    normalized = {
        **command,
        "request": {
            "apis": [],
            "type": "quick",
            "roms_ids": [],
            "metadata_only": False,
            "media_only": False,
            "launchbox_remote_enabled": False,
            "playmatch_enabled": False,
        },
    }
    repo = DBScanOperationsHandler()
    accepted = repo.accept(admin_user.id, "za96-controlled-race", normalized)
    assert dispatch_operation(accepted.id, repository=repo, queue=real_queue)
    marker = Path("/phase34/owned/za96-source-waiting")
    proceed = Path("/phase34/owned/za96-proceed")
    lock_attempt = Path("/phase34/owned/za96-lock-attempt")
    for path in (marker, proceed, lock_attempt):
        path.unlink(missing_ok=True)
    corrected = target if missing else "corrected.bin"
    mode = "rollback" if rollback else "missing" if missing else "overwrite"

    def observe(label):
        with sync_session() as session:
            rows = session.scalars(
                select(Rom).where(Rom.platform_id == platform_id).order_by(Rom.id)
            ).all()
            physical = session.scalars(
                select(RomSourceDirectoryIdentity).where(
                    RomSourceDirectoryIdentity.rom_id.in_([row.id for row in rows])
                )
            ).all()
            report = {
                "case": mode,
                "event": label,
                "mapping_id": mapping_id,
                "storage_root_id": root_id,
                "row_count": len(rows),
                "rows": [
                    {
                        "id": row.id,
                        "source_key": row.fs_source_key,
                        "path": row.fs_path,
                        "file": row.fs_name,
                        "name": row.name,
                    }
                    for row in rows
                ],
                "physical": [
                    {
                        "rom_id": row.rom_id,
                        "storage_root_id": row.storage_root_id,
                        "device": row.device,
                        "inode": row.inode,
                    }
                    for row in physical
                ],
            }
            print("ZA_UAT " + json.dumps(report, sort_keys=True), flush=True)

    observe("before")
    source = (
        # trunk-ignore(bandit/B608): Static worker code; no SQL interpolation.
        """
import os, socket
original_getaddrinfo = socket.getaddrinfo
def local_dns_only(host, *args, **kwargs):
 if host not in {'localhost', '127.0.0.1', '::1', os.environ.get('DB_HOST'), os.environ.get('REDIS_HOST')}:
  raise RuntimeError('external_dns_forbidden')
 return original_getaddrinfo(host, *args, **kwargs)
socket.getaddrinfo = local_dns_only
"""
        + PREFIX
        # trunk-ignore(bandit/B608): Static worker code; no SQL interpolation.
        + """
import json,sys,time
from pathlib import Path
from rq import Queue,Worker
from handler.redis_handler import redis_client
from handler import scan_folder_write_guard as guard
from handler import scan_catalog_evidence as evidence
from handler import metadata
from handler.metadata import meta_igdb_handler, igdb_handler
from adapters.services.igdb import IGDBService
from adapters.services.screenscraper import ScreenScraperService
from adapters.services.libretro_thumbnails import LibretroThumbnailsService
original=guard.prepare_folder_write_scope
def observed(session):
 if guard.has_folder_write_guard():
  Path('/phase34/owned/za96-source-waiting').touch()
  while not Path('/phase34/owned/za96-proceed').exists(): time.sleep(.01)
 return original(session)
guard.prepare_folder_write_scope=observed
original_source=evidence.lock_scan_source
def observed_source(session, *args, **kwargs):
 from sqlalchemy import text
 connection_id = session.scalar(text('SELECT CONNECTION_ID()'))
 temporary = Path('/phase34/owned/za96-lock-attempt.tmp')
 temporary.write_text(json.dumps({'connection_id':connection_id}))
 temporary.replace('/phase34/owned/za96-lock-attempt')
 return original_source(session, *args, **kwargs)
evidence.lock_scan_source=observed_source
meta_igdb_handler.get_platform=lambda slug:{'slug':slug,'igdb_id':4,'name':'Synthetic platform'}
async def forbidden(*args,**kwargs): raise AssertionError('external_provider_forbidden')
ScreenScraperService._request=forbidden
from handler.metadata import ss_scan_state
async def fixture_limits(): return None
ss_scan_state.prime_account_limits=fixture_limits
async def fixture_ss_id(*a,**k): return {'ss_id':10,'ss_metadata':{}}
async def fixture_ss_name(*a,**k): return {'ss_id':None}
async def fixture_ss_hash(*a,**k): return ({'ss_id':None},False)
metadata.meta_ss_handler.get_rom_by_id=fixture_ss_id
metadata.meta_ss_handler.get_rom_by_name=fixture_ss_name
metadata.meta_ss_handler.get_rom_by_hash=fixture_ss_hash
IGDBService._request=forbidden
igdb_handler.TwitchAuth._update_twitch_token=forbidden
LibretroThumbnailsService.fetch_listing=forbidden
payload=json.load(sys.stdin)
Worker([Queue(payload['queue'],connection=redis_client)],connection=redis_client).work(burst=True,max_jobs=1,logging_level='WARNING')
"""
    )
    proc = None
    try:
        proc = subprocess.Popen(  # nosec B603, fixed interpreter and fixture source
            [sys.executable, "-c", source],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        assert proc.stdin is not None
        proc.stdin.write(json.dumps({"queue": real_queue.name}))
        proc.stdin.close()
        deadline = time.monotonic() + 45
        while not marker.exists() and time.monotonic() < deadline:
            if proc.poll() is not None:
                state = repo.get_by_id(accepted.id, admin_user.id)
                print(
                    "ZA_UAT "
                    + json.dumps(
                        {
                            "case": mode,
                            "event": "early_exit",
                            "state": state.state,
                            "cause": state.cause_code,
                        }
                    ),
                    flush=True,
                )
                raise AssertionError("worker exited before barrier")
            time.sleep(0.05)
        assert marker.exists(), "scan did not reach source boundary"
        with sync_session() as session:
            session.begin()
            session.connection(execution_options={"isolation_level": "READ COMMITTED"})
            if missing:
                lock_catalog_platforms(session, (platform_id,), shared=True)
                identities = [
                    logical_source_identity(
                        platform_id, rom_source_key("GB GameBoy", target)
                    )
                ]
                if collection:
                    lock_catalog_storage_roots(session, (root_id,), shared=True)
                    identities.append(
                        physical_source_identity(
                            root_id, physical_stat.st_dev, physical_stat.st_ino
                        )
                    )
                lock_catalog_sources(session, identities)
            else:
                lock_source_mutation(session, rom_id, {"fs_name": corrected})
            holder_connection = session.scalar(text("SELECT CONNECTION_ID()"))
            proceed.touch()
            deadline = time.monotonic() + 45
            while not lock_attempt.exists() and time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise AssertionError("worker exited before source lock")
                time.sleep(0.05)
            assert lock_attempt.exists(), "scan did not attempt source lock"
            assert proc.poll() is None
            scan_connection = json.loads(lock_attempt.read_text())["connection_id"]
            digest = logical_source_identity(
                platform_id, rom_source_key("GB GameBoy", target)
            )
            wait_deadline = time.monotonic() + 20
            wait = None
            while time.monotonic() < wait_deadline:
                with sync_session() as observer:
                    wait = observer.execute(
                        text(
                            "SELECT rt.trx_id, bt.trx_id, rl.lock_table, "
                            "rl.lock_index, rl.lock_data, bl.lock_table, bl.lock_index, bl.lock_data "
                            "FROM information_schema.INNODB_LOCK_WAITS w "
                            "JOIN information_schema.INNODB_TRX rt ON rt.trx_id=w.requesting_trx_id "
                            "JOIN information_schema.INNODB_TRX bt ON bt.trx_id=w.blocking_trx_id "
                            "JOIN information_schema.INNODB_LOCKS rl ON rl.lock_id=w.requested_lock_id "
                            "JOIN information_schema.INNODB_LOCKS bl ON bl.lock_id=w.blocking_lock_id "
                            "WHERE rt.trx_mysql_thread_id=:scan AND bt.trx_mysql_thread_id=:holder"
                        ),
                        {"scan": scan_connection, "holder": holder_connection},
                    ).first()
                if wait:
                    break
                time.sleep(0.05)
            assert wait, "source lock wait was not observed"
            (
                scan_trx,
                holder_trx,
                table,
                index,
                requested_key,
                held_table,
                held_index,
                held_key,
            ) = wait
            assert table.endswith(".`catalog_source_locks`") and index == "PRIMARY"
            assert held_table == table and held_index == index
            assert requested_key.strip("'") == digest == held_key.strip("'")
            print(
                "ZA_UAT "
                + json.dumps(
                    {
                        "case": mode,
                        "event": "source_lock_wait_observed",
                        "scan_connection": scan_connection,
                        "holder_connection": holder_connection,
                        "scan_transaction": scan_trx,
                        "holder_transaction": holder_trx,
                        "lock_table": "catalog_source_locks",
                        "lock_index": index,
                        "identity_digest": digest,
                    }
                ),
                flush=True,
            )
            if missing:
                current = Rom(
                    platform_id=platform_id,
                    fs_path="GB GameBoy",
                    fs_name=target,
                    name="After correction",
                )
                session.add(current)
                if collection:
                    session.flush()
                    session.add(
                        RomSourceDirectoryIdentity(
                            rom_id=current.id,
                            storage_root_id=root_id,
                            device=physical_stat.st_dev,
                            inode=physical_stat.st_ino,
                        )
                    )
            else:
                current = session.get(Rom, rom_id)
                current.fs_name = corrected
                current.fs_source_key = rom_source_key(current.fs_path, current.fs_name)
                current.name = "After correction"
            session.flush()
            rom_id = current.id
            if rollback:
                session.rollback()
            else:
                session.commit()
            print(
                "ZA_UAT "
                + json.dumps(
                    {
                        "case": mode,
                        "event": (
                            "catalog_rolled_back" if rollback else "catalog_committed"
                        ),
                    }
                ),
                flush=True,
            )
        proc.wait(timeout=45)
        assert proc.returncode == 0
        result = repo.get_by_id(accepted.id, admin_user.id)
        if rollback:
            assert result.state == "completed" and result.cause_code is None
            print(
                "ZA_UAT "
                + json.dumps(
                    {
                        "case": mode,
                        "event": "scan_result",
                        "state": result.state,
                        "cause": result.cause_code,
                    }
                ),
                flush=True,
            )
            with sync_session() as session:
                current = session.get(Rom, rom_id)
                assert current and current.fs_name == target
                assert current.name == "Before correction"
                assert (
                    session.scalar(
                        select(func.count())
                        .select_from(Rom)
                        .where(
                            Rom.platform_id == platform_id,
                            Rom.fs_source_key == rom_source_key("GB GameBoy", target),
                        )
                    )
                    == 1
                )
                if collection:
                    identity = session.scalar(
                        select(RomSourceDirectoryIdentity).where(
                            RomSourceDirectoryIdentity.rom_id == rom_id
                        )
                    )
                    assert (
                        identity.storage_root_id,
                        identity.device,
                        identity.inode,
                    ) == (root_id, physical_stat.st_dev, physical_stat.st_ino)
            observe("after")
            return
        assert (
            result.state == "blocked"
            and result.cause_code == "inventory_conflict_unresolved"
        ), (result.state, result.cause_code)
        print(
            "ZA_UAT "
            + json.dumps(
                {"case": mode, "event": "scan_blocked", "cause": result.cause_code}
            ),
            flush=True,
        )
        with sync_session() as session:
            current = session.get(Rom, rom_id)
            assert (current.fs_name, current.name, current.platform_id) == (
                corrected,
                "After correction",
                platform_id,
            )
            assert session.scalar(
                select(func.count())
                .select_from(Rom)
                .where(
                    Rom.platform_id == platform_id,
                    Rom.fs_source_key == rom_source_key("GB GameBoy", target),
                )
            ) == (1 if missing else 0)
            if collection:
                identity = session.scalar(
                    select(RomSourceDirectoryIdentity).where(
                        RomSourceDirectoryIdentity.rom_id == rom_id
                    )
                )
                assert (identity.storage_root_id, identity.device, identity.inode) == (
                    root_id,
                    physical_stat.st_dev,
                    physical_stat.st_ino,
                )
        observe("after")
    finally:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)
