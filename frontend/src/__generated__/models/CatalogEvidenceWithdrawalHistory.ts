/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CatalogEvidenceWithdrawalEvent } from './CatalogEvidenceWithdrawalEvent';
export type CatalogEvidenceWithdrawalHistory = {
    scope: string;
    items: Array<CatalogEvidenceWithdrawalEvent>;
    next_after: (number | null);
};
