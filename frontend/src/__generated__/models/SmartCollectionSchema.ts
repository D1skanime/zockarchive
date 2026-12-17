/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type SmartCollectionSchema = {
    created_at: string;
    description?: string;
    filter_criteria: Record<string, any>;
    filter_summary: string;
    id: number;
    is_favorite?: boolean;
    is_public?: boolean;
    is_smart?: boolean;
    is_virtual?: boolean;
    name: string;
    owner_username: string;
    path_cover_large: (string | null);
    path_cover_small: (string | null);
    path_covers_large: Array<string>;
    path_covers_small: Array<string>;
    rom_count: number;
    rom_ids: Array<number>;
    updated_at: string;
    user_id: number;
};

