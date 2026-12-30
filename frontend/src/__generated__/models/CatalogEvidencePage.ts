/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CatalogEvidenceItem } from './CatalogEvidenceItem';
export type CatalogEvidencePage = {
    generation_id: number;
    projection_version: number;
    trust_level: 'local' | 'official';
    state: string;
    withdrawal_index_complete: boolean;
    unsupported_categories: Array<'naming_convention' | 'version_rule'>;
    as_of: (string | null);
    items: Array<CatalogEvidenceItem>;
    next_cursor: (string | null);
};
