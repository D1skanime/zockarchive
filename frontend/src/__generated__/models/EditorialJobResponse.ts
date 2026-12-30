/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type EditorialJobResponse = {
    id: string;
    selection_id: string;
    action: string;
    state: string;
    total_count: number;
    processed_count: number;
    validation_processed: number;
    applied_count: number;
    conflict_count: number;
    excluded_count: number;
    undo_processed: number;
    undo_conflicts: number;
    error_code: (string | null);
    created_at: string;
};
