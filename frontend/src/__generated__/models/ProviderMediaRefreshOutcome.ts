/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { RomOwnedMediaRole } from './RomOwnedMediaRole';
/**
 * A URL-free, server-classified result for one provider-media candidate.
 */
export type ProviderMediaRefreshOutcome = {
    role: RomOwnedMediaRole;
    provider: string;
    outcome: 'added' | 'present' | 'suppressed' | 'duplicate' | 'missing_association' | 'provider_failure';
    count: number;
};

