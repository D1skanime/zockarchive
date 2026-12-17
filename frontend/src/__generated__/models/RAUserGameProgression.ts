/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EarnedAchievement } from './EarnedAchievement';
export type RAUserGameProgression = {
    earned_achievements: Array<EarnedAchievement>;
    highest_award_kind?: (string | null);
    max_possible: (number | null);
    most_recent_awarded_date?: (string | null);
    num_awarded: (number | null);
    num_awarded_hardcore: (number | null);
    rom_ra_id: (number | null);
};

