/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { PublicationChange } from './PublicationChange';
export type PublicationPreviewPage = {
    items: Array<PublicationChange>;
    next_after: (number | null);
    generation_id: number;
    base_manifest_digest: string;
    base_trust: string;
    target_sequence: number;
};
