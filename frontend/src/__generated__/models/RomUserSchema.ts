/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { RomUserStatus } from './RomUserStatus';
export type RomUserSchema = {
    backlogged: boolean;
    completion: number;
    created_at: string;
    difficulty: number;
    hidden: boolean;
    id: number;
    is_main_sibling: boolean;
    last_played: (string | null);
    now_playing: boolean;
    rating: number;
    rom_id: number;
    status: (RomUserStatus | null);
    updated_at: string;
    user_id: number;
};

