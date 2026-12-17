/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { JobStatus } from './JobStatus';
import type { UpdateTaskMeta } from './UpdateTaskMeta';
export type UpdateTaskStatusResponse = {
    created_at: (string | null);
    ended_at: (string | null);
    enqueued_at: (string | null);
    meta: UpdateTaskMeta;
    started_at: (string | null);
    status: JobStatus;
    task_id: string;
    task_name: string;
    task_type: string;
};

