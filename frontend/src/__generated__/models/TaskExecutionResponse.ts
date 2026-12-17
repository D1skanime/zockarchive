/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { JobStatus } from './JobStatus';
export type TaskExecutionResponse = {
    created_at: (string | null);
    enqueued_at: (string | null);
    status: JobStatus;
    task_id: string;
    task_name: string;
};

