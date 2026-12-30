/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CatalogDetailIdentifier } from './CatalogDetailIdentifier';
export type CatalogEntryDetail = {
    catalog_id: string;
    revision: number;
    title: string;
    kind: string;
    platform: (string | null);
    generation_id: number;
    projection_version: number;
    source_label: string;
    trust_level: string;
    identifiers: Array<CatalogDetailIdentifier>;
    identifiers_truncated: boolean;
};
