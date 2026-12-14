/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { FirmwareSchema } from './FirmwareSchema';
export type ScannablePlatformSchema = {
    category?: (string | null);
    created_at: string;
    custom_name?: (string | null);
    description?: (string | null);
    readonly display_name: string;
    family_name?: (string | null);
    family_slug?: (string | null);
    firmware?: Array<FirmwareSchema>;
    readonly firmware_count: number;
    flashpoint_id?: (number | null);
    fs_size_bytes: number;
    fs_slug: string;
    generation?: (number | null);
    hasheous_id?: (number | null);
    hltb_slug: (string | null);
    id: number;
    igdb_id?: (number | null);
    igdb_slug: (string | null);
    is_identified: boolean;
    is_unidentified: boolean;
    launchbox_id?: (number | null);
    libretro_slug: (string | null);
    missing_from_fs: boolean;
    moby_id?: (number | null);
    moby_slug: (string | null);
    name: string;
    ra_id?: (number | null);
    rom_count: number;
    /**
     * Return the canonical filesystem identity used by scanner selection.
     */
    readonly selection_key: string;
    sgdb_id?: (number | null);
    slug: string;
    ss_id?: (number | null);
    tgdb_id?: (number | null);
    updated_at: string;
    url?: (string | null);
    url_logo?: (string | null);
};

