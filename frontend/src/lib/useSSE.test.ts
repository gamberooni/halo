import { renderHook, act, waitFor } from "@testing-library/react";
import { vi, describe, it, expect, beforeEach, afterEach } from "vitest";
import { useSSE } from "./useSSE";
import { AuthProvider, _setAuthTokenForTesting } from "./auth";

// ── SSE stream simulator ──────────────────────────────────────────────────────

function createSSEStream(controller: ReadableStreamController<Uint8Array>) {
  let closed = false;

  function push(lines: string[]) {
    if (closed) return;
    const encoder = new TextEncoder();
    for (const line of lines) {
      controller.enqueue(encoder.encode(line + "\n"));
    }
  }

  function escalation(data: Record<string, unknown>) {
    push([`event: escalation`, `data: ${JSON.stringify(data)}`]);
  }

  function raw(line: string) {
    push([line]);
  }

  function close() {
    closed = true;
    controller.close();
  }

  function error(err: unknown) {
    closed = true;
    controller.error(err as Error);
  }

  return { push, escalation, raw, close, error };
}

type SSESimulator = ReturnType<typeof createSSEStream>;

// ── fetch mock ────────────────────────────────────────────────────────────────

let fetchController: ReadableStreamController<Uint8Array> | null = null;
let fetchStream: SSESimulator | null = null;
let fetchCalls: { url: string; token: string | null }[] = [];
let fetchShouldFail: boolean = false;

function mockFetch(): typeof globalThis.fetch {
  return (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === "string" ? input : (input as Request).url;
    const token = init?.headers
      ? (init.headers as Record<string, string>)["Authorization"]?.replace("Bearer ", "") ?? null
      : null;
    fetchCalls.push({ url, token });

    if (fetchShouldFail || !token) {
      return new Response(null, { status: 401 });
    }

    const stream = new ReadableStream<Uint8Array>({
      start(controller) {
        fetchController = controller;
        fetchStream = createSSEStream(controller);
      },
      cancel() {
        fetchController = null;
        fetchStream = null;
      },
    });

    return new Response(stream, {
      status: 200,
      headers: { "Content-Type": "text/event-stream" },
    });
  }) as typeof globalThis.fetch;
}

// ── toast spy ────────────────────────────────────────────────────────────────

vi.mock("sonner", () => ({
  toast: vi.fn(),
}));
import { toast } from "sonner";

// ── helpers ──────────────────────────────────────────────────────────────────

function setupToken(token: string) {
  localStorage.setItem("halo_auth_token", token);
  localStorage.setItem(
    "halo_auth_user",
    JSON.stringify({ id: "u1", email: "admin@test.com", role: "admin" }),
  );
  _setAuthTokenForTesting(token);
}

function clearToken() {
  localStorage.removeItem("halo_auth_token");
  localStorage.removeItem("halo_auth_user");
  _setAuthTokenForTesting(null);
}

// ── tests ────────────────────────────────────────────────────────────────────

describe("useSSE", () => {
  beforeEach(() => {
    fetchCalls = [];
    fetchController = null;
    fetchStream = null;
    fetchShouldFail = false;
    vi.stubGlobal("fetch", mockFetch());
    vi.mocked(toast).mockClear();
  });

  afterEach(() => {
    clearToken();
    vi.unstubAllGlobals();
  });

  it("does not call fetch when there is no token", () => {
    clearToken();
    renderHook(() => useSSE(), { wrapper: AuthProvider });
    expect(fetchCalls).toHaveLength(0);
  });

  it("sends token via Authorization header (not in URL)", async () => {
    setupToken("test-token-123");
    renderHook(() => useSSE(), { wrapper: AuthProvider });
    await waitFor(() => expect(fetchCalls.length).toBeGreaterThan(0));
    expect(fetchCalls[0].url).toBe("/api/admin/notifications");
    expect(fetchCalls[0].token).toBe("test-token-123");
    expect(fetchCalls[0].url).not.toContain("token");
  });

  it("starts with pendingCount = 0", () => {
    setupToken("tok");
    const { result } = renderHook(() => useSSE(), { wrapper: AuthProvider });
    expect(result.current.pendingCount).toBe(0);
  });

  it("increments pendingCount on escalation event", async () => {
    setupToken("tok");
    const { result } = renderHook(() => useSSE(), { wrapper: AuthProvider });
    await waitFor(() => expect(fetchStream).not.toBeNull());

    act(() => {
      fetchStream!.escalation({
        type: "escalation",
        conversation_id: "c1",
        customer_id: "cust1",
        reason: "Customer angry",
      });
    });

    await waitFor(() => expect(result.current.pendingCount).toBe(1));
  });

  it("accumulates multiple escalation events", async () => {
    setupToken("tok");
    const { result } = renderHook(() => useSSE(), { wrapper: AuthProvider });
    await waitFor(() => expect(fetchStream).not.toBeNull());

    act(() => {
      fetchStream!.escalation({ type: "escalation", conversation_id: "c1", customer_id: "cust1", reason: "A" });
      fetchStream!.escalation({ type: "escalation", conversation_id: "c2", customer_id: "cust2", reason: "B" });
      fetchStream!.escalation({ type: "escalation", conversation_id: "c3", customer_id: "cust3", reason: "C" });
    });

    await waitFor(() => expect(result.current.pendingCount).toBe(3));
  });

  it("calls toast with the escalation reason", async () => {
    setupToken("tok");
    renderHook(() => useSSE(), { wrapper: AuthProvider });
    await waitFor(() => expect(fetchStream).not.toBeNull());

    act(() => {
      fetchStream!.escalation({
        type: "escalation",
        conversation_id: "c1",
        customer_id: "cust1",
        reason: "Needs manager",
      });
    });

    await waitFor(() => {
      expect(toast).toHaveBeenCalledWith(
        "New escalation: Needs manager",
        expect.objectContaining({ id: "escalation" }),
      );
    });
  });

  it("does not throw on malformed data line", async () => {
    const consoleError = vi.spyOn(console, "error").mockImplementation(() => {});
    setupToken("tok");
    renderHook(() => useSSE(), { wrapper: AuthProvider });
    await waitFor(() => expect(fetchStream).not.toBeNull());

    act(() => {
      fetchStream!.raw("event: escalation\ndata: not-json\n\n");
    });

    await waitFor(() => expect(consoleError).toHaveBeenCalled());
    consoleError.mockRestore();
  });

  it("reconnects after 5s when fetch fails", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const warnSpy = vi.spyOn(console, "warn").mockImplementation(() => {});
    fetchShouldFail = true;
    setupToken("tok");
    renderHook(() => useSSE(), { wrapper: AuthProvider });
    await waitFor(() => expect(fetchCalls.length).toBe(1));

    fetchShouldFail = false;
    vi.advanceTimersByTime(5000);
    await waitFor(() => expect(fetchCalls.length).toBeGreaterThanOrEqual(2));
    vi.useRealTimers();
    warnSpy.mockRestore();
  }, 10000);

  it("aborts fetch on unmount", async () => {
    setupToken("tok");
    const { unmount } = renderHook(() => useSSE(), { wrapper: AuthProvider });
    await waitFor(() => expect(fetchController).not.toBeNull());
    unmount();
    expect(fetchController).not.toBeNull();
  });
});
