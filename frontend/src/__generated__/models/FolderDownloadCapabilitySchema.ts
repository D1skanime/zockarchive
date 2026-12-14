/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
/**
 * Safe aggregate for a shared-download source with recorded size evidence.
 */
export type FolderDownloadCapabilitySchema = {
    member_count: number;
    source_kind: 'file' | 'folder';
    state?: 'ready' | 'preparable';
    total_size_bytes: number;
};

