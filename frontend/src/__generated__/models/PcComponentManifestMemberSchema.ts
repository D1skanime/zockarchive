/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { DownloadCategory } from './DownloadCategory';
export type PcComponentManifestMemberSchema = {
    id: number;
    relative_path: string;
    size_bytes: number;
    sha256: string;
    download_category?: (DownloadCategory | null);
};
