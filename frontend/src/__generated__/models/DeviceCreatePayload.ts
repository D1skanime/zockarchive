/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { SyncMode } from './SyncMode';
export type DeviceCreatePayload = {
    allow_duplicate?: boolean;
    allow_existing?: boolean;
    client?: (string | null);
    client_version?: (string | null);
    hostname?: (string | null);
    ip_address?: (string | null);
    mac_address?: (string | null);
    name?: (string | null);
    platform?: (string | null);
    reset_syncs?: boolean;
    sync_config?: (Record<string, any> | null);
    sync_mode?: (SyncMode | null);
};

