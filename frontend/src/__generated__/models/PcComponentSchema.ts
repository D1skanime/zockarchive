/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { PcComponentLocalMediaSchema } from './PcComponentLocalMediaSchema';
import type { CatalogLinkStatusSchema } from './CatalogLinkStatusSchema';
import type { CatalogMetadataResolutionSchema } from './CatalogMetadataResolutionSchema';
import type { PcComponentManifestMemberSchema } from './PcComponentManifestMemberSchema';
import type { PcComponentMetadataSchema } from './PcComponentMetadataSchema';
import type { PcComponentOwnedMediaSchema } from './PcComponentOwnedMediaSchema';
import type { RomComponentKind } from './RomComponentKind';
export type PcComponentSchema = {
    id: number;
    updated_at?: (string | null);
    relative_path: string;
    kind: RomComponentKind;
    active_owned_cover_media_id?: (number | null);
    manual_path?: (string | null);
    manifest_members: Array<PcComponentManifestMemberSchema>;
    component_metadata?: (PcComponentMetadataSchema | null);
    catalog_resolution?: (CatalogMetadataResolutionSchema | null);
    catalog_link?: (CatalogLinkStatusSchema | null);
    local_media?: Array<PcComponentLocalMediaSchema>;
    owned_media?: Array<PcComponentOwnedMediaSchema>;
};
