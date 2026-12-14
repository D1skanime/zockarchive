/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { PcMetadataCandidateSchema } from './PcMetadataCandidateSchema';
export type PcMetadataProviderResultSchema = {
    available: boolean;
    candidates: Array<PcMetadataCandidateSchema>;
    provider: string;
    reason?: (string | null);
};

