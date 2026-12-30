/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CatalogIdentityConflictItem } from './CatalogIdentityConflictItem';
import type { CatalogIdentityConflictMemberResponse } from './CatalogIdentityConflictMemberResponse';
export type CatalogIdentityConflictDetail = {
    group: CatalogIdentityConflictItem;
    generation_id: number;
    items: Array<CatalogIdentityConflictMemberResponse>;
    next_after: (string | null);
};
