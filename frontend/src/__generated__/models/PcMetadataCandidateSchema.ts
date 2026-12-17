/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { PcMetadataMediaSchema } from './PcMetadataMediaSchema';
import type { SteamMetadataSchema } from './SteamMetadataSchema';
export type PcMetadataCandidateSchema = {
    description_available: boolean;
    id: string;
    media: Array<PcMetadataMediaSchema>;
    provider: string;
    provider_ids: Record<string, (number | string)>;
    steam_metadata?: (SteamMetadataSchema | null);
    title: string;
};

