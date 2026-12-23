/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { PreparedDownloadGroupSchema } from './PreparedDownloadGroupSchema';
/**
 * Stored download selection facts, ordered for the approved dialog.
 */
export type PreparedDownloadSelectionSchema = {
    groups: Array<PreparedDownloadGroupSchema>;
    member_count: number;
    total_size_bytes: number;
    structure_bound_main_game?: boolean;
};
