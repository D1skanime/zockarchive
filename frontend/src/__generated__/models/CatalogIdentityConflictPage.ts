/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CatalogIdentityConflictItem } from './CatalogIdentityConflictItem';
export type CatalogIdentityConflictPage = {
    generation_id: (number | null);
    state: string;
    items: Array<CatalogIdentityConflictItem>;
    next_cursor: (string | null);
};
