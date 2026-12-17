/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CleanupTaskMeta } from './CleanupTaskMeta';
import type { JobStatus } from './JobStatus';
export type CleanupTaskStatusResponse = {
    created_at: (string | null);
    ended_at: (string | null);
    enqueued_at: (string | null);
    meta: CleanupTaskMeta;
    started_at: (string | null);
    status: JobStatus;
    task_id: string;
    task_name: string;
    task_type: string;
};

