/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { DownloadCategory } from './DownloadCategory';
import type { DownloadMemberClassification } from './DownloadMemberClassification';
import type { DownloadReadiness } from './DownloadReadiness';
/**
 * One persisted source member offered by the selection dialog.
 *
 * The browser can render this record without inspecting a library path. A
 * member becomes selectable only after its scan-created source version is
 * ready, while its structural limitation stays visible independently.
 */
export type PreparedDownloadMemberSchema = {
    id: number;
    name: string;
    size_bytes: number;
    category: DownloadCategory;
    classification: DownloadMemberClassification;
    preparation_state: 'preparing' | 'ready' | 'unavailable';
    browser_readiness: DownloadReadiness;
    default_selected: boolean;
};
