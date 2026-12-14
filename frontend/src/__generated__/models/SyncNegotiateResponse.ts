/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { SyncOperationSchema } from './SyncOperationSchema';
export type SyncNegotiateResponse = {
    operations: Array<SyncOperationSchema>;
    session_id: number;
    total_conflict: number;
    total_download: number;
    total_no_op: number;
    total_upload: number;
};

