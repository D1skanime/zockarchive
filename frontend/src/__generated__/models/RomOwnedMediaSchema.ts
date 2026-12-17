/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { RomOwnedMediaOrigin } from './RomOwnedMediaOrigin';
import type { RomOwnedMediaPlacementSchema } from './RomOwnedMediaPlacementSchema';
import type { RomOwnedMediaRole } from './RomOwnedMediaRole';
import type { RomOwnedMediaState } from './RomOwnedMediaState';
export type RomOwnedMediaSchema = {
    created_at: string;
    display_label: string;
    focus_x?: (number | null);
    focus_y?: (number | null);
    id: number;
    mime_type: string;
    origin: RomOwnedMediaOrigin;
    owned_path: (string | null);
    placements?: Array<RomOwnedMediaPlacementSchema>;
    provider: (string | null);
    provider_media_id: (string | null);
    role: RomOwnedMediaRole;
    state: RomOwnedMediaState;
    updated_at: string;
};
