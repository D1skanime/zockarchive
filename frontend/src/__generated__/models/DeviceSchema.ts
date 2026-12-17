/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { SyncMode } from './SyncMode';
export type DeviceSchema = {
    client: (string | null);
    client_device_identifier: (string | null);
    client_version: (string | null);
    created_at: string;
    hostname: (string | null);
    id: string;
    ip_address: (string | null);
    last_seen: (string | null);
    mac_address: (string | null);
    name: (string | null);
    platform: (string | null);
    sync_config: (Record<string, any> | null);
    sync_enabled: boolean;
    sync_mode: SyncMode;
    updated_at: string;
    user_id: number;
};

