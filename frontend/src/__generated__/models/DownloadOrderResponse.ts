/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { DownloadOrderEntryResponse } from './DownloadOrderEntryResponse';
export type DownloadOrderResponse = {
    id: string;
    manifest_id: string;
    rom_id: number;
    rom_name: string;
    platform_name: string;
    mode: string;
    status: string;
    entries: Array<DownloadOrderEntryResponse>;
};
