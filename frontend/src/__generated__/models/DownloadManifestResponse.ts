/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { DownloadManifestAttachmentSchema } from './DownloadManifestAttachmentSchema';
import type { DownloadManifestComponentSchema } from './DownloadManifestComponentSchema';
import type { DownloadManifestMemberSchema } from './DownloadManifestMemberSchema';
import type { DownloadManifestPlanSchema } from './DownloadManifestPlanSchema';
export type DownloadManifestResponse = {
    components: Array<DownloadManifestComponentSchema>;
    created_at: string;
    expires_at: string;
    id: string;
    members: Array<DownloadManifestMemberSchema>;
    schema_version?: number;
    standard_delivery?: (DownloadManifestAttachmentSchema | null);
    transfer_plan?: (DownloadManifestPlanSchema | null);
};

