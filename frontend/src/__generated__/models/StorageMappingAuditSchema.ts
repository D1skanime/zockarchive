/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { StorageMappingAuditAction } from './StorageMappingAuditAction';
import type { StorageMappingSnapshotSchema } from './StorageMappingSnapshotSchema';
export type StorageMappingAuditSchema = {
    action: StorageMappingAuditAction;
    actor_display_name: string;
    actor_user_id: number;
    created_at: string;
    id: number;
    mapping_id: number;
    new: (StorageMappingSnapshotSchema | null);
    old: (StorageMappingSnapshotSchema | null);
    platform_id: number;
};

