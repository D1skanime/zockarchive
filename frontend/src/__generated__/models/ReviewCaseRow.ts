/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type ReviewCaseRow = {
    id: number;
    rom_id: number;
    platform_id: number;
    platform_name: string;
    name: string;
    file_name: string;
    status: string;
    problem_group: string;
    candidate_state: string;
    priority: number;
    priority_reason: string;
    reserved: boolean;
    model_version: (string | null);
    last_observed_at: string;
    observation_count: number;
    revision: number;
};
