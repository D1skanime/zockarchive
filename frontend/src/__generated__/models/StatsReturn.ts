/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { MetadataCoverageItem } from './MetadataCoverageItem';
import type { RegionBreakdownItem } from './RegionBreakdownItem';
export type StatsReturn = {
    METADATA_COVERAGE?: Record<string, Array<MetadataCoverageItem>>;
    PLATFORMS?: number;
    REGION_BREAKDOWN?: Record<string, Array<RegionBreakdownItem>>;
    ROMS?: number;
    SAVES?: number;
    SCREENSHOTS?: number;
    STATES?: number;
    TOTAL_FILESIZE_BYTES?: number;
};

