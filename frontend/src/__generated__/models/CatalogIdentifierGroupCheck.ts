/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CatalogIdentifierMember } from './CatalogIdentifierMember';
export type CatalogIdentifierGroupCheck = {
    kind: string;
    group_id: (string | null);
    revision: (number | null);
    member_count: number;
    conflict: boolean;
    has_more: boolean;
    members: Array<CatalogIdentifierMember>;
};
