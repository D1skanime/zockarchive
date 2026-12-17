/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
/**
 * Path-free immutable original-file or verification entry metadata.
 */
export type DownloadManifestPlanEntrySchema = {
    byte_length: number;
    byte_offset: number;
    destination: string;
    download?: (string | null);
    entry_id: string;
    member_id: string;
    evidence_block_end?: (number | null);
    evidence_block_start?: (number | null);
    evidence_sha256?: (string | null);
    kind: 'archive_member' | 'original_companion' | 'transfer_part' | 'digest_block';
    ordinal: number;
    source_version_id: string;
};
