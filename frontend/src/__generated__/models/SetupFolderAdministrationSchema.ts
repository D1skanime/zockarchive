/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
/**
 * A discovered direct folder with its persisted setup disposition.
 */
export type SetupFolderAdministrationSchema = {
    name: string;
    relative_path: string;
    association: 'known' | 'unknown';
    suggested_platform?: (string | null);
    excluded?: boolean;
    disposition: 'platform' | 'excluded';
    platform_slug?: (string | null);
    mapping_id?: (number | null);
    pending_assignment?: boolean;
};

