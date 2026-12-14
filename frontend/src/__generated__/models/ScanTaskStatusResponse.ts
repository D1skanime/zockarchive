/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { JobStatus } from './JobStatus';
import type { ScanTaskMeta } from './ScanTaskMeta';
export type ScanTaskStatusResponse = {
    created_at: (string | null);
    ended_at: (string | null);
    enqueued_at: (string | null);
    meta: ScanTaskMeta;
    started_at: (string | null);
    status: JobStatus;
    task_id: string;
    task_name: string;
    task_type: string;
};

