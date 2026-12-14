/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { RomFiltersDict } from './RomFiltersDict';
import type { SimpleRomSchema } from './SimpleRomSchema';
export type CustomLimitOffsetPage_SimpleRomSchema_ = {
    char_index?: Record<string, number>;
    filter_values: RomFiltersDict;
    items: Array<SimpleRomSchema>;
    limit: number;
    offset: number;
    rom_id_index?: Array<number>;
    total: (number | null);
};

