/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { JobStatus } from './JobStatus';
import type { SyncTaskMeta } from './SyncTaskMeta';
export type SyncTaskStatusResponse = {
    created_at: (string | null);
    ended_at: (string | null);
    enqueued_at: (string | null);
    meta: SyncTaskMeta;
    started_at: (string | null);
    status: JobStatus;
    task_id: string;
    task_name: string;
    task_type: string;
};

