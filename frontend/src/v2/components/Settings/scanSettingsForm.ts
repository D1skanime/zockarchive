import type { MetadataMediaType } from "@/__generated__";

export interface ScanForm {
  metadata: string[];
  artwork: string[];
  coverEnabled: boolean;
  cover: string[];
  screenshotEnabled: boolean;
  screenshot: string[];
  manualEnabled: boolean;
  manual: string[];
  region: string[];
  language: string[];
  media: string[];
  gamelistExport: boolean;
  gamelistThumbnail: MetadataMediaType;
  gamelistImage: MetadataMediaType;
  pegasusExport: boolean;
}
