import { beforeEach, describe, expect, it, vi } from "vitest";
import { reactive } from "vue";
import { shouldRefreshOnReconnect, useServerConnection } from "./index";

type HeartbeatStoreFixture = {
  connected: boolean;
  fetchHeartbeat: (options: {
    timeout: number;
    commitConnected: boolean;
  }) => Promise<{ connected: boolean }>;
  setConnected: (connected: boolean) => void;
};

const fake = vi.hoisted(() => ({
  fetchHeartbeat: vi.fn(),
  fetchConfig: vi.fn(),
  fetchCurrentUser: vi.fn(),
  heartbeat: undefined as HeartbeatStoreFixture | undefined,
}));

vi.mock("@/stores/auth", () => ({
  default: () => ({ fetchCurrentUser: fake.fetchCurrentUser }),
}));
vi.mock("@/stores/config", () => ({
  default: () => ({ fetchConfig: fake.fetchConfig }),
}));
vi.mock("@/v2/data/adapters/legacy/stores/heartbeat", () => ({
  default: () => fake.heartbeat,
}));

async function settleConnectionWork() {
  await Promise.resolve();
  await Promise.resolve();
  await Promise.resolve();
}

describe("shouldRefreshOnReconnect", () => {
  it("refreshes only on a real reconnect (offline → online)", () => {
    expect(shouldRefreshOnReconnect(true, false)).toBe(true);
  });

  it("does not refresh on the initial reading (no prior state)", () => {
    expect(shouldRefreshOnReconnect(true, undefined)).toBe(false);
  });

  it("does not refresh while staying online", () => {
    expect(shouldRefreshOnReconnect(true, true)).toBe(false);
  });

  it("does not refresh when going offline", () => {
    expect(shouldRefreshOnReconnect(false, true)).toBe(false);
  });

  it("does not refresh while staying offline", () => {
    expect(shouldRefreshOnReconnect(false, false)).toBe(false);
  });
});

describe("useServerConnection", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.clearAllMocks();
    const heartbeat = reactive({
      connected: true,
      fetchHeartbeat: fake.fetchHeartbeat,
      setConnected: vi.fn<(connected: boolean) => void>((connected) => {
        heartbeat.connected = connected;
      }),
    });
    fake.heartbeat = heartbeat;
    fake.fetchConfig.mockResolvedValue(undefined);
    fake.fetchCurrentUser.mockResolvedValue(undefined);
  });

  it("confirms an outage twice, then refreshes stores once after heartbeat recovery", async () => {
    fake.fetchHeartbeat
      .mockResolvedValueOnce({ connected: false })
      .mockResolvedValueOnce({ connected: false })
      .mockResolvedValueOnce({ connected: true });

    const connection = useServerConnection();

    document.dispatchEvent(new CustomEvent("backend-suspect"));
    await settleConnectionWork();
    expect(connection.isOffline.value).toBe(false);
    expect(fake.heartbeat!.setConnected).not.toHaveBeenCalled();

    document.dispatchEvent(new CustomEvent("backend-suspect"));
    await settleConnectionWork();
    expect(connection.isOffline.value).toBe(true);
    expect(fake.heartbeat!.setConnected).toHaveBeenLastCalledWith(false);

    // Two late successful endpoint responses share the one in-flight
    // heartbeat confirmation; neither may reload or refresh stores itself.
    document.dispatchEvent(new CustomEvent("backend-online"));
    document.dispatchEvent(new CustomEvent("backend-online"));
    await settleConnectionWork();

    expect(fake.fetchHeartbeat).toHaveBeenCalledTimes(3);
    expect(fake.fetchHeartbeat).toHaveBeenLastCalledWith({
      timeout: 5_000,
      commitConnected: false,
    });
    expect(connection.isOffline.value).toBe(false);
    expect(fake.heartbeat!.setConnected).toHaveBeenLastCalledWith(true);
    expect(fake.fetchConfig).toHaveBeenCalledTimes(1);
    expect(fake.fetchCurrentUser).toHaveBeenCalledTimes(1);

    document.dispatchEvent(new CustomEvent("backend-online"));
    await settleConnectionWork();
    expect(fake.fetchConfig).toHaveBeenCalledTimes(1);
    expect(fake.fetchCurrentUser).toHaveBeenCalledTimes(1);
  });
});
