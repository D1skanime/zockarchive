/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { PcComponentLocalMediaSchema } from './PcComponentLocalMediaSchema';
import type { PcComponentManifestMemberSchema } from './PcComponentManifestMemberSchema';
import type { PcComponentMetadataSchema } from './PcComponentMetadataSchema';
import type { PcComponentOwnedMediaSchema } from './PcComponentOwnedMediaSchema';
import type { RomComponentKind } from './RomComponentKind';
export type PcComponentSchema = {
    active_owned_cover_media_id?: (number | null);
    component_metadata?: (PcComponentMetadataSchema | null);
    id: number;
    kind: RomComponentKind;
    local_media?: Array<PcComponentLocalMediaSchema>;
    manifest_members: Array<PcComponentManifestMemberSchema>;
    manual_path?: (string | null);
    owned_media?: Array<PcComponentOwnedMediaSchema>;
    relative_path: string;
    updated_at?: (string | null);
};

