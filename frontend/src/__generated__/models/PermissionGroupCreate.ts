/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { GrantSchemaIO } from './GrantSchemaIO';
export type PermissionGroupCreate = {
    color?: (string | null);
    description?: string;
    grants?: Array<GrantSchemaIO>;
    is_default?: boolean;
    name: string;
};

