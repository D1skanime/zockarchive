export const ROUTES = {
  SETUP: "setup",
  LOGIN: "login",
  PASSWORD_RESET: "reset-password",
  REGISTER: "register",
  MAIN: "main",
  HOME: "home",
  SEARCH: "search",
  PLATFORM: "platform",
  PLATFORM_STORAGE_MAPPING: "platform-storage-mapping",
  COLLECTION: "collection",
  VIRTUAL_COLLECTION: "virtual-collection",
  SMART_COLLECTION: "smart-collection",
  ROM: "rom",
  PC_DLC: "pc-dlc",
  EMULATORJS: "emulatorjs",
  RUFFLE: "ruffle",
  STREAM: "stream",
  SCAN: "scan",
  INTELLIGENCE: "intelligence",
  COMMUNITY_MANAGEMENT: "community-management",
  UPLOAD: "upload",
  ACTIVITY: "activity",
  USER_PROFILE: "user-profile",
  USER_INTERFACE: "user-interface",
  LIBRARY_MANAGEMENT: "library-management",
  SCAN_SETTINGS: "scan-settings",
  METADATA_SOURCES: "metadata-sources",
  CLIENT_API_TOKENS: "client-api-tokens",
  ADMINISTRATION: "administration",
  SERVER_STATS: "server-stats",
  LOGS: "logs",
  PAIR: "pair",
  PAIR_DEVICE: "pair-device",
  APRIL_FOOLS: "april-fools",
  CONSOLE_HOME: "console-home",
  CONSOLE_PLATFORM: "console-platform",
  CONSOLE_COLLECTION: "console-collection",
  CONSOLE_SMART_COLLECTION: "console-smart-collection",
  CONSOLE_VIRTUAL_COLLECTION: "console-virtual-collection",
  CONSOLE_ROM: "console-rom",
  CONSOLE_PLAY: "console-play",
  PLATFORMS_INDEX: "platforms-index",
  COLLECTIONS_INDEX: "collections-index",
  CONTROLLER_DEBUG: "controller-debug",
  DOWNLOADS: "downloads",
  NOT_FOUND: "404",
} as const;

const DECIMAL_ROUTE_PARAM = /^(?:0|[1-9]\d*)$/;

export function parseSafeRouteId(value: unknown): number | null {
  if (typeof value !== "string" || !DECIMAL_ROUTE_PARAM.test(value))
    return null;
  const id = Number(value);
  return Number.isSafeInteger(id) ? id : null;
}
