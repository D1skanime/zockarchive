/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CatalogConflictOverviewItem } from './CatalogConflictOverviewItem';
export type CatalogConflictOverviewPage = {
    generation_id: (number | null);
    state: string;
    items: Array<CatalogConflictOverviewItem>;
    next_cursor: (string | null);
};
