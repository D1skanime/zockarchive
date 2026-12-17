/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type ClientTokenCreateSchema = {
    created_at: string;
    device_id?: (string | null);
    expires_at: (string | null);
    id: number;
    last_used_at: (string | null);
    name: string;
    raw_token: string;
    scopes: Array<string>;
    user_id: number;
};

