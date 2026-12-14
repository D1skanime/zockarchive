/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CatalogRemovalErrorSchema } from './CatalogRemovalErrorSchema';
import type { CatalogRemovalItemSchema } from './CatalogRemovalItemSchema';
export type CatalogRemovalResponse = {
    errors: Array<CatalogRemovalErrorSchema>;
    failed_ids: Array<number>;
    items: Array<CatalogRemovalItemSchema>;
    retained_user_data?: boolean;
    source_files_preserved?: boolean;
    successful_items: number;
};

