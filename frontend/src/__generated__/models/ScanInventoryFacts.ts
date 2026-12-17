/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type ScanInventoryFacts = {
    existing_game: boolean;
    identified_windows?: (boolean | null);
    inventory_reason?: (string | null);
    inventory_state: 'unchanged' | 'changed' | 'refresh_required' | 'incomplete';
    is_identifying?: boolean;
    next_eligible_at?: (string | null);
    retry_eligible?: (boolean | null);
    retry_state?: 'not_scheduled' | 'cooldown' | 'due' | 'budget_deferred' | 'configuration_blocked' | 'baseline_required' | 'not_selected' | 'explicit' | 'initial';
    rom_id: number;
};

