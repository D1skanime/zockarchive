/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { DownloadCategory } from './DownloadCategory';
import type { PreparedDownloadMemberSchema } from './PreparedDownloadMemberSchema';
/**
 * A non-empty category projection with immediately usable totals.
 */
export type PreparedDownloadGroupSchema = {
    category: DownloadCategory;
    member_count: number;
    total_size_bytes: number;
    selected_member_count: number;
    selected_size_bytes: number;
    members: Array<PreparedDownloadMemberSchema>;
};
