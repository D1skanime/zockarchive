/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { MetadataMediaType } from './MetadataMediaType';
/**
 * Full replacement of the scan.* config section.
 *
 * The three artwork override lists (cover/screenshot/manual) are optional:
 * a null value clears the override so that field falls back to
 * `artwork_priority`.
 */
export type ScanSettingsPayload = {
    artwork_priority: Array<string>;
    cover_priority?: (Array<string> | null);
    gamelist_export: boolean;
    gamelist_image: MetadataMediaType;
    gamelist_thumbnail: MetadataMediaType;
    language_priority: Array<string>;
    manual_priority?: (Array<string> | null);
    media: Array<MetadataMediaType>;
    metadata_priority: Array<string>;
    pegasus_export: boolean;
    region_priority: Array<string>;
    screenshot_priority?: (Array<string> | null);
};

