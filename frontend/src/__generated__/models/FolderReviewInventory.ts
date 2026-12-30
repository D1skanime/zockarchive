/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { FolderReviewCase } from './FolderReviewCase';
export type FolderReviewInventory = {
    candidate_continuation: (any[] | null);
    candidates: Array<Record<string, any>>;
    cases: Array<FolderReviewCase>;
    complete: boolean;
    entry_count: number;
    expires_at: string;
    generation: number;
    mapping_id: number;
    mapping_revision: number;
    next_case: (number | null);
    pending_reason: string;
    run_id: string;
    scope: string;
    selected_file: (string | null);
    status: string;
};
