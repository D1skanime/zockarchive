/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
/**
 * A discovered direct folder with its persisted setup disposition.
 */
export type SetupFolderAdministrationSchema = {
    association: 'known' | 'unknown';
    disposition: 'platform' | 'excluded';
    excluded?: boolean;
    mapping_id?: (number | null);
    name: string;
    pending_assignment?: boolean;
    platform_slug?: (string | null);
    relative_path: string;
    suggested_platform?: (string | null);
};

