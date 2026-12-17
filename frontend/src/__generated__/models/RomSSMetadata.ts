/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { SSAgeRating } from './SSAgeRating';
import type { SSDescriptionVariant } from './SSDescriptionVariant';
export type RomSSMetadata = {
    age_ratings?: Array<SSAgeRating>;
    alternative_names?: Array<string>;
    bezel_path?: (string | null);
    bezel_url?: (string | null);
    box2d_back_path?: (string | null);
    box2d_back_url?: (string | null);
    box2d_side_path?: (string | null);
    box2d_side_url?: (string | null);
    box2d_url?: (string | null);
    box3d_path?: (string | null);
    box3d_url?: (string | null);
    companies?: Array<string>;
    fanart_path?: (string | null);
    fanart_url?: (string | null);
    first_release_date?: (number | null);
    franchises?: Array<string>;
    fullbox_url?: (string | null);
    game_modes?: Array<string>;
    genres?: Array<string>;
    logo_path?: (string | null);
    logo_url?: (string | null);
    manual_url?: (string | null);
    marquee_path?: (string | null);
    marquee_url?: (string | null);
    miximage_path?: (string | null);
    miximage_url?: (string | null);
    miximage_v2_path?: (string | null);
    miximage_v2_url?: (string | null);
    physical_path?: (string | null);
    physical_url?: (string | null);
    player_count?: string;
    screenshot_url?: (string | null);
    ss_score?: (string | null);
    steamgrid_url?: (string | null);
    text_variants?: Record<string, SSDescriptionVariant>;
    title_screen_path?: (string | null);
    title_screen_url?: (string | null);
    video_normalized_path?: (string | null);
    video_normalized_url?: (string | null);
    video_path?: (string | null);
    video_url?: (string | null);
};

