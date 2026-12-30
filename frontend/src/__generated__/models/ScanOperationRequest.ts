/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CollectionPromotionRequest } from './CollectionPromotionRequest';
import type { FolderInventorySnapshot } from './FolderInventorySnapshot';
export type ScanOperationRequest = {
    apis?: Array<string>;
    collection_promotion?: (CollectionPromotionRequest | null);
    filesystem_scope_paths?: Record<string, string>;
    folder_inventory_snapshots?: Record<string, FolderInventorySnapshot>;
    launchbox_remote_enabled?: boolean;
    media_only?: boolean;
    metadata_locale?: (string | null);
    metadata_only?: boolean;
    platform_fs_slugs?: Array<string>;
    platforms?: Array<number>;
    playmatch_enabled?: boolean;
    request_key: string;
    roms_ids?: Array<number>;
    type?: 'new_platforms' | 'quick' | 'update' | 'unmatched' | 'complete' | 'hashes';
};

