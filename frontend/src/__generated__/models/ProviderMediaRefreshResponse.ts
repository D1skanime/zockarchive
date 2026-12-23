/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { DetailedRomSchema } from './DetailedRomSchema';
import type { ProviderMediaRefreshOutcome } from './ProviderMediaRefreshOutcome';
/**
 * Canonical ROM plus URL-free publication outcomes from media refresh.
 */
export type ProviderMediaRefreshResponse = {
    rom: DetailedRomSchema;
    provider_media_outcomes?: Array<ProviderMediaRefreshOutcome>;
};

