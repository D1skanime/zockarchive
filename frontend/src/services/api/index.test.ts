import axios from "axios";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import api from "./index";

const fake = vi.hoisted(() => ({
  cookiesGet: vi.fn(),
  cookiesRemove: vi.fn(),
  isAuthExemptRoute: vi.fn(() => false),
  push: vi.fn(),
  resolve: vi.fn(() => ({ name: "library" })),
}));

vi.mock("js-cookie", () => ({
  default: { get: fake.cookiesGet, remove: fake.cookiesRemove },
}));
vi.mock("@/plugins/router", () => ({
  default: {
    currentRoute: { value: { name: "library" } },
    push: fake.push,
    resolve: fake.resolve,
  },
  ROUTES: { LOGIN: "login" },
  isAuthExemptRoute: fake.isAuthExemptRoute,
}));

type RejectionHandler = (error: unknown) => Promise<never>;

function rejectionHandler(): RejectionHandler {
  const handlers = api.interceptors.response as unknown as {
    handlers: Array<{ rejected: RejectionHandler }>;
  };
  return handlers.handlers[handlers.handlers.length - 1].rejected;
}

function observeReachabilityEvents() {
  const events: string[] = [];
  const suspect = () => events.push("suspect");
  const online = () => events.push("online");
  document.addEventListener("backend-suspect", suspect);
  document.addEventListener("backend-online", online);
  return {
    events,
    stop() {
      document.removeEventListener("backend-suspect", suspect);
      document.removeEventListener("backend-online", online);
    },
  };
}

describe("API reachability interceptor", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.clearAllTimers();
    vi.useRealTimers();
  });

  it("keeps an intentional abort neutral", async () => {
    const observation = observeReachabilityEvents();
    const error = new axios.CanceledError("gallery request superseded");
    Object.assign(error, { config: { url: "/roms" } });

    try {
      await expect(rejectionHandler()(error)).rejects.toBe(error);
      expect(observation.events).toEqual([]);
    } finally {
      observation.stop();
    }
  });

  it("marks a response-less endpoint error as suspect rather than offline", async () => {
    const observation = observeReachabilityEvents();
    const error = { config: { url: "/setup/status" } };

    try {
      await expect(rejectionHandler()(error)).rejects.toBe(error);
      expect(observation.events).toEqual(["suspect"]);
    } finally {
      observation.stop();
    }
  });

  it("treats permission and session responses as online evidence", async () => {
    const observation = observeReachabilityEvents();
    vi.spyOn(api, "get").mockResolvedValue({ data: undefined } as never);

    try {
      const forbidden = {
        config: { url: "/roms" },
        response: { status: 403, data: "permission denied" },
      };
      await expect(rejectionHandler()(forbidden)).rejects.toBe(forbidden);

      const unauthorized = {
        config: { url: "/users/me" },
        response: { status: 401, data: "unauthorized" },
      };
      await expect(rejectionHandler()(unauthorized)).rejects.toBe(unauthorized);

      expect(observation.events).toEqual(["online", "online"]);
      expect(fake.push).toHaveBeenCalledWith({
        name: "login",
        query: { next: "/" },
      });
    } finally {
      observation.stop();
    }
  });
});
