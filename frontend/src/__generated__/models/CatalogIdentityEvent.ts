/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CatalogIdentifierDecisionSummary } from './CatalogIdentifierDecisionSummary';
export type CatalogIdentityEvent = {
    revision: number;
    action: string;
    actor_id: (number | null);
    created_at: string;
    previous_review_status: (string | null);
    previous_public_context_confirmed?: (boolean | null);
    identifier_decision?: (CatalogIdentifierDecisionSummary | null);
    reason: (string | null);
    field_name: string;
    locale: string;
};
