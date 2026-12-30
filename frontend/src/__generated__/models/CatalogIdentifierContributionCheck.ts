/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CatalogIdentifierGroupCheck } from './CatalogIdentifierGroupCheck';
export type CatalogIdentifierContributionCheck = {
    generation_id: number;
    field_revision: number;
    provider: string;
    provider_value: string;
    platform: (string | null);
    context: string;
    groups: Array<CatalogIdentifierGroupCheck>;
};
