/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
/**
 * Path-free immutable original-file or verification entry metadata.
 */
export type DownloadManifestPlanEntrySchema = {
    entry_id: string;
    member_id: string;
    ordinal: number;
    kind: 'archive_member' | 'original_companion' | 'transfer_part' | 'digest_block';
    destination: string;
    source_version_id: string;
    byte_offset: number;
    byte_length: number;
    evidence_sha256?: (string | null);
    evidence_block_start?: (number | null);
    evidence_block_end?: (number | null);
    download?: (string | null);
};
