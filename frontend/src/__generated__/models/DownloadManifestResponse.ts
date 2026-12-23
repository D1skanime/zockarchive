/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { DownloadManifestAttachmentSchema } from './DownloadManifestAttachmentSchema';
import type { DownloadManifestComponentSchema } from './DownloadManifestComponentSchema';
import type { DownloadManifestMemberSchema } from './DownloadManifestMemberSchema';
import type { DownloadManifestPlanSchema } from './DownloadManifestPlanSchema';
export type DownloadManifestResponse = {
    schema_version?: number;
    id: string;
    created_at: string;
    expires_at: string;
    components: Array<DownloadManifestComponentSchema>;
    members: Array<DownloadManifestMemberSchema>;
    transfer_plan?: (DownloadManifestPlanSchema | null);
    standard_delivery?: (DownloadManifestAttachmentSchema | null);
};

