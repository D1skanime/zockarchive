/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type SyncSessionSchema = {
    completed_at?: (string | null);
    created_at: string;
    device_id: string;
    error_message?: (string | null);
    id: number;
    initiated_at: string;
    operations_completed: number;
    operations_failed: number;
    operations_planned: number;
    status: string;
    updated_at: string;
    user_id: number;
};

