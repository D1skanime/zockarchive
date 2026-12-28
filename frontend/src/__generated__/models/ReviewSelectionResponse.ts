/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ReviewSelectionPreviewItem } from './ReviewSelectionPreviewItem';
export type ReviewSelectionResponse = {
    id: string;
    state: string;
    selected_count: number;
    processed_count: number;
    conflict_count: number;
    missing_diagnostics: (number | null);
    error_code: (string | null);
    preview?: Array<ReviewSelectionPreviewItem>;
};
