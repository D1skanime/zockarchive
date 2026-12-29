/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ReviewCaseRow } from './ReviewCaseRow';
import type { ReviewGroup } from './ReviewGroup';
export type ReviewCasesPage = {
    items: Array<ReviewCaseRow>;
    total: number;
    limit: 50 | 100;
    offset: number;
    groups: Array<ReviewGroup>;
    revision: (number | null);
    authority_current: boolean;
    missing_diagnostics: (number | null);
};
