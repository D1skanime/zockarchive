/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { HiddenEntitySchema } from './HiddenEntitySchema';
import type { OverrideSchemaIO } from './OverrideSchemaIO';
/**
 * Admin view of one user's permission assignment.
 */
export type UserPermissionsSchema = {
    hidden: Array<HiddenEntitySchema>;
    overrides: Array<OverrideSchemaIO>;
    permission_group_id: (number | null);
    user_id: number;
};

