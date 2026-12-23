/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { DownloadManifestPlanEntrySchema } from './DownloadManifestPlanEntrySchema';
/**
 * The shared order consumed by normal and enhanced browser download modes.
 */
export type DownloadManifestPlanSchema = {
    id: string;
    revision: string;
    entries: Array<DownloadManifestPlanEntrySchema>;
};
