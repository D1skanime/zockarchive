/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type SaveBackupSchema = {
    archive_name: string;
    archive_size_bytes: number;
    backup_id: string;
    backup_name: string;
    created_at: string;
    download_path: string;
    file_count: number;
    id: number;
    manifest: Array<Record<string, any>>;
    platform: string;
    restore_path: string;
    rom_id: number;
    sha256: string;
    source_folder: string;
    status: string;
    total_size_bytes: number;
    updated_at: string;
};

