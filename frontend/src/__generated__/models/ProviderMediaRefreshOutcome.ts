/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { RomOwnedMediaRole } from './RomOwnedMediaRole';
/**
 * A URL-free, server-classified result for one provider-media candidate.
 */
export type ProviderMediaRefreshOutcome = {
    count: number;
    outcome: 'added' | 'present' | 'suppressed' | 'duplicate' | 'missing_association' | 'provider_failure';
    provider: string;
    role: RomOwnedMediaRole;
};

