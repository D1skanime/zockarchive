/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { SetupFolderMappingSchema } from './SetupFolderMappingSchema';
import type { SetupFolderSchema } from './SetupFolderSchema';
import type { SetupRootHealthSchema } from './SetupRootHealthSchema';
export type SetupRecoverySnapshot = {
    cause_code: ('root_missing' | 'root_unreadable' | 'root_not_read_only' | 'root_inactive' | 'root_discovery_failed' | 'assignments_missing' | 'mapping_conflict' | null);
    current_step: 'account' | 'folders' | 'complete';
    enrolled: boolean;
    missing_assignments: Array<SetupFolderSchema>;
    next_action: 'create_admin' | 'retry_check' | 'assign_missing' | 'resolve_conflicts' | 'start_first_scan';
    root_health: SetupRootHealthSchema;
    saved_assignments: Array<SetupFolderMappingSchema>;
    setup_complete: boolean;
};

