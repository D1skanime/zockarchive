export function payloadCapabilities(source: string): string[] {
  const capabilities: string[] = [];
  if (/[.\s]fs_name\b/.test(source) || /["']fs_name["']\s*,/.test(source)) {
    capabilities.push("fs_name");
  }
  for (const capability of [
    "delete_from_fs",
    "artwork",
    "manual",
    "screenshot",
    "save",
    "state",
    "patch_file",
  ]) {
    if (new RegExp("\\b" + capability + "\\b").test(source)) {
      capabilities.push(capability);
    }
  }
  return capabilities;
}
