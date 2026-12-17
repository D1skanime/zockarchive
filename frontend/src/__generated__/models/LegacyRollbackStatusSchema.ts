/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type LegacyRollbackStatusSchema = {
    expired: boolean;
    expires_at: string;
    first_use_operation: ('scan' | 'hash' | 'stream' | 'play' | 'download' | null);
    first_used: boolean;
    legacy_fallback_enabled?: boolean;
    mapping_id: number;
    mapping_version: number;
    migration_id: number;
    migration_version: number;
    platform_id: number;
    rollback_eligible: boolean;
    source_immutable?: boolean;
    state: 'completed' | 'rolled_back';
};

