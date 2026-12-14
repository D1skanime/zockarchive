/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { TinfoilFeedFileSchema } from './TinfoilFeedFileSchema';
export type TinfoilFeedSchema = {
    directories: Array<string>;
    error?: string;
    files: Array<TinfoilFeedFileSchema>;
    success?: string;
    titledb?: Record<string, Record<string, any>>;
};

