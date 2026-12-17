/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { RomArchiveMember } from './RomArchiveMember';
import type { RomFileCategory } from './RomFileCategory';
import type { TrackMetaSchema } from './TrackMetaSchema';
export type RomFileSchema = {
    archive_members: (Array<RomArchiveMember> | null);
    category: (RomFileCategory | null);
    chd_sha1_hash: (string | null);
    crc_hash: (string | null);
    created_at: string;
    file_name: string;
    file_path: string;
    file_size_bytes: number;
    full_path: string;
    id: number;
    is_top_level: boolean;
    last_modified: string;
    md5_hash: (string | null);
    ra_hash: (string | null);
    rom_id: number;
    sha1_hash: (string | null);
    track_meta?: (TrackMetaSchema | null);
    updated_at: string;
};

