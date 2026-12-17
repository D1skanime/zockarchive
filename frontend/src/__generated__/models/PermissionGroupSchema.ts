/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { GrantSchemaIO } from './GrantSchemaIO';
import type { HiddenEntitySchema } from './HiddenEntitySchema';
export type PermissionGroupSchema = {
    color: (string | null);
    description: string;
    grants: Array<GrantSchemaIO>;
    hidden?: Array<HiddenEntitySchema>;
    id: number;
    is_default: boolean;
    is_system: boolean;
    member_count: number;
    name: string;
};

