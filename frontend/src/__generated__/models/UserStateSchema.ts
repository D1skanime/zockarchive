/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ScreenshotSchema } from './ScreenshotSchema';
/**
 * A state enriched with its owner's username, for the community (My /
 * Community) view. Mirrors UserScreenshotSchema.
 */
export type UserStateSchema = {
    created_at: string;
    download_path: string;
    emulator: (string | null);
    file_extension: string;
    file_name: string;
    file_name_no_ext: string;
    file_name_no_tags: string;
    file_path: string;
    file_size_bytes: number;
    full_path: string;
    id: number;
    is_public?: boolean;
    missing_from_fs: boolean;
    retained_catalog_id?: (number | null);
    rom_id: (number | null);
    screenshot: (ScreenshotSchema | null);
    updated_at: string;
    user_avatar_path?: string;
    user_id: number;
    user_updated_at?: (string | null);
    username: string;
};

