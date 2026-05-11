/**
 * Tests for the axios instance interceptors.
 *
 * Strategy: use axios-mock-adapter to simulate requests/responses,
 * then verify Authorization header injection and 401 redirect behavior.
 */

import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import axios from "axios";

// We need to test the real module (not mock it), so we DON'T mock axios-instance.
// Instead we import it directly and use axios-mock-adapter or just test behavior.

describe("axios-instance interceptors", () => {
  // Save original location descriptor
  const originalLocation = window.location;

  beforeEach(() => {
    window.__auth_token__ = null;
    // Mock window.location.href setter
    Object.defineProperty(window, "location", {
      configurable: true,
      writable: true,
      value: { ...originalLocation, href: "", pathname: "/" },
    });
  });

  afterEach(() => {
    window.__auth_token__ = null;
    Object.defineProperty(window, "location", {
      configurable: true,
      writable: true,
      value: originalLocation,
    });
  });

  describe("request interceptor — Authorization header", () => {
    it("adds Bearer token when window.__auth_token__ is set", async () => {
      // Import the real api instance
      const { default: api } = await import("./axios-instance");
      window.__auth_token__ = "test-token-123";

      // Intercept at the adapter level to capture the request config
      let capturedHeaders: Record<string, string> = {};
      const mockAdapter = vi.fn(async (config: { headers: Record<string, string> }) => {
        capturedHeaders = { ...config.headers };
        return { data: {}, status: 200, statusText: "OK", headers: {}, config };
      });

      const origAdapter = (api.defaults as { adapter?: unknown }).adapter;
      (api.defaults as { adapter?: unknown }).adapter = mockAdapter;

      try {
        await api.get("/test-endpoint");
        expect(capturedHeaders["Authorization"]).toBe("Bearer test-token-123");
      } finally {
        (api.defaults as { adapter?: unknown }).adapter = origAdapter;
      }
    });

    it("does NOT add Authorization header when token is null", async () => {
      const { default: api } = await import("./axios-instance");
      window.__auth_token__ = null;

      let capturedHeaders: Record<string, string> = {};
      const mockAdapter = vi.fn(async (config: { headers: Record<string, string> }) => {
        capturedHeaders = { ...config.headers };
        return { data: {}, status: 200, statusText: "OK", headers: {}, config };
      });

      const origAdapter = (api.defaults as { adapter?: unknown }).adapter;
      (api.defaults as { adapter?: unknown }).adapter = mockAdapter;

      try {
        await api.get("/test-endpoint");
        expect(capturedHeaders["Authorization"]).toBeUndefined();
      } finally {
        (api.defaults as { adapter?: unknown }).adapter = origAdapter;
      }
    });
  });

  describe("response interceptor — 401 handling", () => {
    it("clears window.__auth_token__ on 401", async () => {
      const { default: api } = await import("./axios-instance");
      window.__auth_token__ = "some-token";

      const mockAdapter = vi.fn(async (config: unknown) => {
        const err = Object.assign(new Error("401"), {
          response: { status: 401, data: {}, headers: {}, config },
          isAxiosError: true,
        });
        return Promise.reject(err);
      });

      const origAdapter = (api.defaults as { adapter?: unknown }).adapter;
      (api.defaults as { adapter?: unknown }).adapter = mockAdapter;

      try {
        await api.get("/protected");
      } catch {
        // expected to throw
      } finally {
        (api.defaults as { adapter?: unknown }).adapter = origAdapter;
      }

      expect(window.__auth_token__).toBeNull();
    });

    it("redirects to /admin/login on 401 outside login and chat paths", async () => {
      const { default: api } = await import("./axios-instance");
      window.__auth_token__ = "token";
      window.location.pathname = "/admin/appointments";

      const mockAdapter = vi.fn(async (config: unknown) => {
        const err = Object.assign(new Error("401"), {
          response: { status: 401, data: {}, headers: {}, config },
          isAxiosError: true,
        });
        return Promise.reject(err);
      });

      const origAdapter = (api.defaults as { adapter?: unknown }).adapter;
      (api.defaults as { adapter?: unknown }).adapter = mockAdapter;

      try {
        await api.get("/protected");
      } catch {
        // expected
      } finally {
        (api.defaults as { adapter?: unknown }).adapter = origAdapter;
      }

      expect(window.location.href).toBe("/admin/login");
    });

    it("does NOT redirect on 401 when already on /admin/login", async () => {
      const { default: api } = await import("./axios-instance");
      window.__auth_token__ = "token";
      window.location.pathname = "/admin/login";

      const mockAdapter = vi.fn(async (config: unknown) => {
        const err = Object.assign(new Error("401"), {
          response: { status: 401, data: {}, headers: {}, config },
          isAxiosError: true,
        });
        return Promise.reject(err);
      });

      const origAdapter = (api.defaults as { adapter?: unknown }).adapter;
      (api.defaults as { adapter?: unknown }).adapter = mockAdapter;

      try {
        await api.get("/protected");
      } catch {
        // expected
      } finally {
        (api.defaults as { adapter?: unknown }).adapter = origAdapter;
      }

      // href should NOT be set to /admin/login (no redirect)
      expect(window.location.href).toBe("");
    });

    it("does NOT redirect on 401 when on /chat path", async () => {
      const { default: api } = await import("./axios-instance");
      window.__auth_token__ = "token";
      window.location.pathname = "/chat";

      const mockAdapter = vi.fn(async (config: unknown) => {
        const err = Object.assign(new Error("401"), {
          response: { status: 401, data: {}, headers: {}, config },
          isAxiosError: true,
        });
        return Promise.reject(err);
      });

      const origAdapter = (api.defaults as { adapter?: unknown }).adapter;
      (api.defaults as { adapter?: unknown }).adapter = mockAdapter;

      try {
        await api.get("/protected");
      } catch {
        // expected
      } finally {
        (api.defaults as { adapter?: unknown }).adapter = origAdapter;
      }

      expect(window.location.href).toBe("");
    });

    it("rejects the promise on 401", async () => {
      const { default: api } = await import("./axios-instance");

      const mockAdapter = vi.fn(async (config: unknown) => {
        const err = Object.assign(new Error("401"), {
          response: { status: 401, data: {}, headers: {}, config },
          isAxiosError: true,
        });
        return Promise.reject(err);
      });

      const origAdapter = (api.defaults as { adapter?: unknown }).adapter;
      (api.defaults as { adapter?: unknown }).adapter = mockAdapter;

      try {
        await expect(api.get("/protected")).rejects.toThrow();
      } finally {
        (api.defaults as { adapter?: unknown }).adapter = origAdapter;
      }
    });

    it("passes through non-401 errors without redirecting", async () => {
      const { default: api } = await import("./axios-instance");
      window.location.pathname = "/admin/appointments";
      const hrefBefore = window.location.href;

      const mockAdapter = vi.fn(async (config: unknown) => {
        const err = Object.assign(new Error("500"), {
          response: { status: 500, data: {}, headers: {}, config },
          isAxiosError: true,
        });
        return Promise.reject(err);
      });

      const origAdapter = (api.defaults as { adapter?: unknown }).adapter;
      (api.defaults as { adapter?: unknown }).adapter = mockAdapter;

      try {
        await api.get("/server-error");
      } catch {
        // expected
      } finally {
        (api.defaults as { adapter?: unknown }).adapter = origAdapter;
      }

      expect(window.location.href).toBe(hrefBefore);
    });
  });

  describe("base configuration", () => {
    it("has baseURL /api", async () => {
      const { default: api } = await import("./axios-instance");
      expect(api.defaults.baseURL).toBe("/api");
    });

    it("has Content-Type application/json", async () => {
      const { default: api } = await import("./axios-instance");
      expect((api.defaults.headers as Record<string, Record<string, string>>).common?.["Content-Type"] ??
             (api.defaults.headers as Record<string, string>)["Content-Type"]).toMatch(/application\/json/);
    });
  });
});
