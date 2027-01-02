"""Disposable natural RQ retry scenario for the catalog UAT."""


def run_natural_retry(admin_user, command, real_queue):
    import json

    from tests.handler.scan_regression_support import (
        child,
        use_reviewable_cartridge_mapping,
    )

    from handler.database import db_rom_handler
    from handler.database.base_handler import sync_session
    from handler.database.scan_operations_handler import DBScanOperationsHandler
    from handler.scan_operation_recovery import recover_operation
    from models.rom import Rom
    from models.scan_operation import ScanOperationItem
    from models.storage import PlatformStorageMapping
    from tasks.scan_operation_dispatch import dispatch_operation

    use_reviewable_cartridge_mapping(command)
    command["commands"][0]["options"] = [["relative_path", "Phase34-Synthetic.bin"]]
    with sync_session.begin() as s:
        mapping = s.get(PlatformStorageMapping, command["commands"][0]["mapping_id"])
        row = Rom(
            platform_id=mapping.platform_id,
            fs_path="GB GameBoy",
            fs_name="Phase34-Synthetic.bin",
            name="Fixture",
            ss_id=10,
        )
        s.add(row)
        s.flush()
        rom_id = row.id
    normalized = {
        **command,
        "policies": {**command.get("policies", {}), "apis": ["ss"]},
        "request": {
            "apis": ["ss"],
            "type": "quick",
            "roms_ids": [],
            "metadata_only": False,
            "media_only": False,
            "launchbox_remote_enabled": False,
            "playmatch_enabled": False,
            "metadata_locale": "fr",
            "description_languages": ["fr"],
        },
    }
    repo = DBScanOperationsHandler()
    accepted = repo.accept(admin_user.id, "za96-rq-resume", normalized)
    assert dispatch_operation(accepted.id, repository=repo, queue=real_queue)
    common = """
import json,sys
from rq import Queue,Worker
from handler.redis_handler import redis_client
from handler.metadata import meta_igdb_handler,igdb_handler
from handler import metadata
metadata.meta_ss_handler.is_enabled=lambda:True
from adapters.services.igdb import IGDBService
from adapters.services.screenscraper import ScreenScraperService
from adapters.services.libretro_thumbnails import LibretroThumbnailsService
meta_igdb_handler.get_platform=lambda slug:{'slug':slug,'igdb_id':4,'name':'Synthetic platform'}
async def forbidden(*a,**k): raise AssertionError('external_provider_forbidden')
ScreenScraperService._request=forbidden
from handler.metadata import ss_scan_state
async def fixture_limits(): return None
ss_scan_state.prime_account_limits=fixture_limits
import socket,os,ipaddress
original_getaddrinfo=socket.getaddrinfo
def local_dns_only(host,*a,**k):
 allowed={'localhost','sql','db','redis','127.0.0.1','::1',os.environ.get('DB_HOST'),os.environ.get('REDIS_HOST')}
 if host not in allowed:
  raise RuntimeError('external_dns_forbidden')
 return original_getaddrinfo(host,*a,**k)
socket.getaddrinfo=local_dns_only
async def fixture_ss_id(*a,**k): return {'ss_id':10,'ss_metadata':{}}
async def fixture_ss_name(*a,**k): return {'ss_id':None}
async def fixture_ss_hash(*a,**k): return ({'ss_id':None},False)
metadata.meta_ss_handler.get_rom_by_id=fixture_ss_id
metadata.meta_ss_handler.get_rom_by_name=fixture_ss_name
metadata.meta_ss_handler.get_rom_by_hash=fixture_ss_hash
IGDBService._request=forbidden
igdb_handler.TwitchAuth._update_twitch_token=forbidden
LibretroThumbnailsService.fetch_listing=forbidden
"""
    first = common + """
from handler.scan_retry_execution import RetryCoordinator
async def interrupted(self,*a,**k): raise RuntimeError('controlled_fixture_interruption')
RetryCoordinator.run=interrupted
payload=json.load(sys.stdin)
Worker([Queue(payload['queue'],connection=redis_client)],connection=redis_client).work(burst=True,max_jobs=1,logging_level='WARNING')
"""
    child(first, {"queue": real_queue.name}, timeout=55)
    state = repo.get_by_id(accepted.id, admin_user.id)
    assert state.state == "failed", (state.state, state.cause_code)
    print(
        "ZA_UAT " + json.dumps({"event": "retry_first_worker_failed_as_planned"}),
        flush=True,
    )
    from handler.scan_folder_inventory_results import get_folder_candidate_page

    checkpoint = repo.execution(accepted.id)["checkpoint"]
    ref = checkpoint["folder_inventories"][str(command["commands"][0]["mapping_id"])]
    page = get_folder_candidate_page(
        command["commands"][0]["mapping_id"],
        1,
        admin_user.id,
        ref["run_id"],
        ref["generation"],
    )
    assert page.complete and page.scope == "", (
        "before",
        page.complete,
        page.scope,
        page.pending_reason,
    )
    with sync_session() as s:
        item = (
            s.query(ScanOperationItem)
            .filter_by(operation_id=accepted.id, provider="")
            .filter(ScanOperationItem.relative_path == "Phase34-Synthetic.bin")
            .one()
        )
        assert item.checkpoint.get("retry_pending") is True, item.checkpoint
        assert item.checkpoint.get("rom_id") == rom_id
        assert (
            item.checkpoint.get("rom_incarnation")
            == s.get(Rom, rom_id).incarnation_token
        )
    print(
        "ZA_UAT " + json.dumps({"event": "natural_retry_checkpoint", "rom_id": rom_id}),
        flush=True,
    )
    page = get_folder_candidate_page(
        command["commands"][0]["mapping_id"],
        1,
        admin_user.id,
        ref["run_id"],
        ref["generation"],
    )
    assert page.complete and page.scope == "", (
        "after",
        page.complete,
        page.scope,
        page.pending_reason,
    )
    from handler.scan_folder_candidates import snapshot_entry_for_path
    from handler.scan_folder_execution import FolderScanSnapshot
    from handler.scan_folder_resume import remaining_folder_entries

    mapping_id = command["commands"][0]["mapping_id"]
    revision = command["commands"][0]["expected_revision"]
    snapshot = FolderScanSnapshot(
        mapping_id, revision, admin_user.id, ref["run_id"], ref["generation"], "", False
    )
    entry = snapshot_entry_for_path(snapshot, "Phase34-Synthetic.bin")
    remaining, counts = remaining_folder_entries(accepted.id, snapshot, [entry])
    assert not remaining and counts["scanned_roms"] == 1
    from handler.scan_operation_checkpoint import _can_resume_folder_batches

    assert _can_resume_folder_batches(
        repo.execution(accepted.id)
    ), "batch capability rejected before resume"
    state = repo.get_by_id(accepted.id, admin_user.id)
    repo.request_resume(accepted.id, admin_user.id, state.version, "za96-resume")
    recover_operation(accepted.id, repository=repo)
    state = repo.execution(accepted.id)
    assert state["state"] == "recovering" and state["dispatch_due"] is not None, (
        state["state"],
        repo.get_by_id(accepted.id, admin_user.id).cause_code,
        tuple(sorted(state["checkpoint"].keys())),
    )
    assert dispatch_operation(accepted.id, repository=repo, queue=real_queue)
    second = common + """
from handler import metadata
async def fixture_description(*a,**k):
 return {'ss_metadata':{'text_variants':{'fr':{'summary':'Description RQ reprise','source_language':'fr'}}}}
metadata.meta_ss_handler.get_rom_by_id=fixture_description
payload=json.load(sys.stdin)
Worker([Queue(payload['queue'],connection=redis_client)],connection=redis_client).work(burst=True,max_jobs=1,logging_level='WARNING')
"""
    child(second, {"queue": real_queue.name}, timeout=55)
    state = repo.get_by_id(accepted.id, admin_user.id)
    assert state.state in {"completed", "completed-with-warnings"}, (
        state.state,
        state.cause_code,
    )
    rom = db_rom_handler.get_physical_rom(rom_id)
    assert rom.ss_metadata["text_variants"]["fr"]["summary"] == "Description RQ reprise"

    print(
        "ZA_UAT "
        + json.dumps(
            {"event": "retry_completed", "state": state.state, "rom_id": rom_id}
        ),
        flush=True,
    )
