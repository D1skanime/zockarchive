/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { SetupFolderAdministrationSchema } from './SetupFolderAdministrationSchema';
import type { SetupPlatformOptionSchema } from './SetupPlatformOptionSchema';
/**
 * Administrative projection of the setup folder assignment authority.
 */
export type SetupFolderAdministrationResponse = {
    root_label: string;
    folders: Array<SetupFolderAdministrationSchema>;
    platform_options: Array<SetupPlatformOptionSchema>;
};

