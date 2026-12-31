/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { FolderReviewCase } from './FolderReviewCase';
export type FolderReviewInventory = {
    run_id: string;
    generation: number;
    expires_at: string;
    mapping_id: number;
    mapping_revision: number;
    scope: string;
    selected_file: (string | null);
    status: string;
    complete: boolean;
    entry_count: number;
    work_phase?: (string | null);
    validated_directories?: (number | null);
    validation_directories?: (number | null);
    cases: Array<FolderReviewCase>;
    next_case: (number | null);
    candidates: Array<Record<string, any>>;
    candidate_continuation: (any[] | null);
    pending_reason: string;
};
