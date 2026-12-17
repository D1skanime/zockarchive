/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
/**
 * A gallery screenshot enriched with its owner's username, for the
 * community (My / Community) view. Mirrors UserNoteSchema.
 */
export type UserScreenshotSchema = {
    created_at: string;
    download_path: string;
    file_extension: string;
    file_name: string;
    file_name_no_ext: string;
    file_name_no_tags: string;
    file_path: string;
    file_size_bytes: number;
    full_path: string;
    id: number;
    is_gallery?: boolean;
    is_public?: boolean;
    missing_from_fs: boolean;
    rom_id: number;
    updated_at: string;
    user_avatar_path?: string;
    user_id: number;
    user_updated_at?: (string | null);
    username: string;
};

