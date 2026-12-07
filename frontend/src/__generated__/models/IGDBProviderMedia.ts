/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { IGDBProviderMediaItem } from './IGDBProviderMediaItem';
/**
 * Provider media accepts legacy URL snapshots and current native-ID entries.
 *
 * Older catalog rows retained IGDB image URLs before provider-native image IDs
 * were persisted. Keep those snapshots readable so their URL-derived
 * suppression identity remains stable until a later provider refresh replaces
 * them with native-ID entries.
 */
export type IGDBProviderMedia = {
    url_covers: Array<(string | IGDBProviderMediaItem)>;
    url_screenshots: Array<(string | IGDBProviderMediaItem)>;
    url_artworks: Array<(string | IGDBProviderMediaItem)>;
};

