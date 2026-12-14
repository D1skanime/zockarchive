/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { PcComponentOwnedMediaPlacementSchema } from './PcComponentOwnedMediaPlacementSchema';
import type { RomComponentOwnedMediaOrigin } from './RomComponentOwnedMediaOrigin';
import type { RomComponentOwnedMediaRole } from './RomComponentOwnedMediaRole';
export type PcComponentOwnedMediaSchema = {
    created_at: string;
    id: number;
    mime_type: string;
    origin: RomComponentOwnedMediaOrigin;
    owned_path: string;
    placements?: Array<PcComponentOwnedMediaPlacementSchema>;
    provider: (string | null);
    provider_media_id: (string | null);
    role: RomComponentOwnedMediaRole;
    updated_at: string;
};

