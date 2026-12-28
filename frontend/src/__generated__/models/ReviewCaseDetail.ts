/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ReviewCaseRow } from './ReviewCaseRow';
import type { ReviewDecision } from './ReviewDecision';
import type { ReviewHistoryItem } from './ReviewHistoryItem';
import type { ReviewLearningLink } from './ReviewLearningLink';
export type ReviewCaseDetail = {
    case: ReviewCaseRow;
    decision: ReviewDecision;
    links: Array<ReviewLearningLink>;
    links_truncated: boolean;
    history: Array<ReviewHistoryItem>;
    history_total: number;
    history_limit: number;
    history_offset: number;
};
