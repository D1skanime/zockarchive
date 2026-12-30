/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EditorialSelectionFilters } from './EditorialSelectionFilters';
import type { EditorialSelectionPreviewCounts } from './EditorialSelectionPreviewCounts';
export type EditorialSelectionResponse = {
    id: string;
    namespace: string;
    target: string;
    mode: string;
    filters: EditorialSelectionFilters;
    generation_id: number;
    revision: number;
    state: string;
    selected_count: number;
    processed_count: number;
    error_code: (string | null);
    preview_revision: (number | null);
    preview_attempt: number;
    preview_action: (string | null);
    preview_counts: (EditorialSelectionPreviewCounts | null);
};
