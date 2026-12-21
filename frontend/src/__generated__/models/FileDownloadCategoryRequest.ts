/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { DownloadCategory } from './DownloadCategory';
/**
 * An operator's durable category choice for one scanned source file.
 */
export type FileDownloadCategoryRequest = {
    category: (DownloadCategory | null);
    reset_to_detected?: boolean;
};
