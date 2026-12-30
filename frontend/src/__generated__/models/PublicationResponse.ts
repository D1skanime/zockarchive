/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type PublicationResponse = {
    id: string;
    selection_id: string;
    selection_revision: number;
    preview_attempt: number;
    generation_id: number;
    projection_version: number;
    namespace: string;
    base_manifest_digest: string;
    release_id: string;
    release_sequence: number;
    state: string;
    kind: string;
    evidence_id: (number | null);
    evidence_revision: (number | null);
    evidence_review_revision: (number | null);
    evidence_key: (string | null);
    processed: number;
    included: number;
    error_code: (string | null);
    created_at: string;
};
