/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { LegacyImpactConfirmationSchema_Output } from './LegacyImpactConfirmationSchema_Output';
import type { LegacyImpactPlannedEffectsSchema } from './LegacyImpactPlannedEffectsSchema';
import type { LegacyImpactProblemSchema } from './LegacyImpactProblemSchema';
import type { LegacyImpactProposedMappingSchema } from './LegacyImpactProposedMappingSchema';
export type LegacyImpactPreviewSchema = {
    confirmation: (LegacyImpactConfirmationSchema_Output | null);
    legacy_fallback_enabled?: boolean;
    planned_owned_effects: LegacyImpactPlannedEffectsSchema;
    problems: Array<LegacyImpactProblemSchema>;
    proposed_mapping: (LegacyImpactProposedMappingSchema | null);
    reconnectable_catalog_count: number;
    source_immutable?: boolean;
    state: 'ready' | 'manual_mapping_required';
    unmatched_catalog_count: number;
};

