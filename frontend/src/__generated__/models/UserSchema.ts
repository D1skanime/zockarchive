/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { RAProgression } from './RAProgression';
import type { Role } from './Role';
export type UserSchema = {
    avatar_path: string;
    created_at: string;
    current_device_id?: (string | null);
    email: (string | null);
    enabled: boolean;
    id: number;
    last_active: (string | null);
    last_login: (string | null);
    oauth_scopes: Array<string>;
    permission_group_id?: (number | null);
    ra_progression?: (RAProgression | null);
    ra_username?: (string | null);
    role: Role;
    ui_settings?: (Record<string, any> | null);
    updated_at: string;
    username: string;
};

