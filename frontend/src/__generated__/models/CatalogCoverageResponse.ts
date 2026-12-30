/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CatalogCoverageItem } from './CatalogCoverageItem';
export type CatalogCoverageResponse = {
    generation_id: (number | null);
    state: string;
    processed: number;
    updated_at: (string | null);
    items: Array<CatalogCoverageItem>;
    next_after_id: (number | null);
};
