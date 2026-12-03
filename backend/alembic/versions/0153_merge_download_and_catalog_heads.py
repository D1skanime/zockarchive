"""Merge the catalog and resumable-download migration branches.

Revision ID: 0153_merge_download_and_catalog_heads
Revises: 0144_rom_scan_version_transitions, 0152_download_manifest_block_digests
"""

revision = "0153_merge_download_and_catalog_heads"
down_revision = (
    "0144_rom_scan_version_transitions",
    "0152_download_manifest_block_digests",
)
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
