/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { PcAutomationQueueState } from './PcAutomationQueueState';
import type { PcAutomationTargetKind } from './PcAutomationTargetKind';
import type { RomComponentKind } from './RomComponentKind';
export type PcAutomationQueueItemSchema = {
    candidate_cover_url: (string | null);
    candidate_fingerprint: string;
    candidate_title: (string | null);
    component_id: (number | null);
    component_kind: (RomComponentKind | null);
    expected_queue_version: string;
    expected_target_version: string;
    id: number;
    main_game_label: string;
    normalized_query: string;
    provider: (string | null);
    reason: (string | null);
    rom_id: number;
    source_name: string;
    source_path: string;
    state: PcAutomationQueueState;
    target_kind: PcAutomationTargetKind;
    target_title: string;
};

