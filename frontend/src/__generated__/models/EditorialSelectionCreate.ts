/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EditorialSelectionFilters } from './EditorialSelectionFilters';
export type EditorialSelectionCreate = {
    namespace: string;
    target: EditorialSelectionCreate.target;
    mode: EditorialSelectionCreate.mode;
    filters: EditorialSelectionFilters;
};
export namespace EditorialSelectionCreate {
    export enum target {
        CATALOG = 'catalog',
        CONTRIBUTION = 'contribution',
        CONFLICT = 'conflict',
    }
    export enum mode {
        FILTERED = 'filtered',
        EXPLICIT = 'explicit',
    }
}
