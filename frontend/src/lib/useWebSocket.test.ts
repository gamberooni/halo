import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { renderHook, act } from "@testing-library/react";
import { useWebSocket } from "./useWebSocket";

// ── Fake WebSocket ────────────────────────────────────────────────────────────

interface FakeCloseEvent {
  code: number;
}

interface FakeMessageEvent {
  data: string;
}

class FakeWebSocket {
  static OPEN = 1;
  static instances: FakeWebSocket[] = [];

  url: string;
  readyState = FakeWebSocket.OPEN;
  onopen: (() => void) | null = null;
  onclose: ((e: FakeCloseEvent) => void) | null = null;
  onmessage: ((e: FakeMessageEvent) => void) | null = null;
  onerror: ((e: Event) => void) | null = null;
  closedWith: number | null = null;

  constructor(url: string) {
    this.url = url;
    FakeWebSocket.instances.push(this);
  }

  send(_data: string) {}

  close(code?: number) {
    this.readyState = 3; // CLOSED
    this.closedWith = code ?? 1000;
  }

  // Test helpers to fire events
  triggerOpen() {
    this.onopen?.();
  }

  triggerMessage(data: object) {
    this.onmessage?.({ data: JSON.stringify(data) });
  }

  triggerClose(code: number) {
    this.readyState = 3;
    this.onclose?.({ code });
  }
}

beforeEach(() => {
  FakeWebSocket.instances = [];
  vi.stubGlobal("WebSocket", FakeWebSocket);
  vi.useFakeTimers();
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

function lastWs() {
  return FakeWebSocket.instances[FakeWebSocket.instances.length - 1];
}

// ── Connection lifecycle ──────────────────────────────────────────────────────

describe("useWebSocket — connection", () => {
  it("connects on mount with correct URL", () => {
    renderHook(() => useWebSocket("conv-123"));
    expect(lastWs().url).toContain("/api/ws/chat/conv-123");
  });

  it("does not connect when conversationId is null", () => {
    renderHook(() => useWebSocket(null));
    expect(FakeWebSocket.instances).toHaveLength(0);
  });

  it("sets connected=true on open", async () => {
    const { result } = renderHook(() => useWebSocket("conv-1"));
    act(() => lastWs().triggerOpen());
    expect(result.current.connected).toBe(true);
  });

  it("sets connected=false on close", () => {
    const { result } = renderHook(() => useWebSocket("conv-1"));
    act(() => {
      lastWs().triggerOpen();
      lastWs().triggerClose(1000);
    });
    expect(result.current.connected).toBe(false);
  });
});

// ── Termination ───────────────────────────────────────────────────────────────

describe("useWebSocket — termination", () => {
  it("sets terminated=true on code 4000 and does NOT retry", () => {
    const { result } = renderHook(() => useWebSocket("conv-1"));
    act(() => {
      lastWs().triggerOpen();
      lastWs().triggerClose(4000);
    });
    expect(result.current.terminated).toBe(true);

    act(() => vi.advanceTimersByTime(4000));
    // No new WS created
    expect(FakeWebSocket.instances).toHaveLength(1);
  });

  it("sets terminated=true on code 1006 before handshake and does NOT retry", () => {
    const { result } = renderHook(() => useWebSocket("conv-1"));
    // Do NOT trigger open (no handshake)
    act(() => lastWs().triggerClose(1006));
    expect(result.current.terminated).toBe(true);

    act(() => vi.advanceTimersByTime(4000));
    expect(FakeWebSocket.instances).toHaveLength(1);
  });

  it("retries after 3s for code 1006 WITH a completed handshake", () => {
    renderHook(() => useWebSocket("conv-1"));
    act(() => {
      lastWs().triggerOpen(); // handshake complete
      lastWs().triggerClose(1006);
    });
    expect(FakeWebSocket.instances).toHaveLength(1);

    act(() => vi.advanceTimersByTime(3000));
    expect(FakeWebSocket.instances).toHaveLength(2);
  });

  it("retries after 3s for normal close codes", () => {
    renderHook(() => useWebSocket("conv-1"));
    act(() => {
      lastWs().triggerOpen();
      lastWs().triggerClose(1001);
    });
    act(() => vi.advanceTimersByTime(3000));
    expect(FakeWebSocket.instances).toHaveLength(2);
  });
});

// ── Message handling ──────────────────────────────────────────────────────────

describe("useWebSocket — messages", () => {
  it("appends delta content to a new assistant message", () => {
    const { result } = renderHook(() => useWebSocket("conv-1"));
    act(() => {
      lastWs().triggerOpen();
      lastWs().triggerMessage({ type: "delta", content: "Hello" });
    });
    expect(result.current.messages).toHaveLength(1);
    expect(result.current.messages[0]).toEqual({ role: "assistant", content: "Hello" });
  });

  it("appends subsequent deltas to the last assistant message", () => {
    const { result } = renderHook(() => useWebSocket("conv-1"));
    act(() => {
      lastWs().triggerOpen();
      lastWs().triggerMessage({ type: "delta", content: "Hello" });
      lastWs().triggerMessage({ type: "delta", content: " world" });
    });
    expect(result.current.messages).toHaveLength(1);
    expect(result.current.messages[0].content).toBe("Hello world");
  });

  it("does nothing on 'done' message type", () => {
    const { result } = renderHook(() => useWebSocket("conv-1"));
    act(() => {
      lastWs().triggerOpen();
      lastWs().triggerMessage({ type: "delta", content: "msg" });
      lastWs().triggerMessage({ type: "done" });
    });
    // still just one message, unchanged
    expect(result.current.messages).toHaveLength(1);
    expect(result.current.messages[0].content).toBe("msg");
  });

  it("replaces last assistant content on 'error' message", () => {
    const { result } = renderHook(() => useWebSocket("conv-1"));
    act(() => {
      lastWs().triggerOpen();
      lastWs().triggerMessage({ type: "delta", content: "partial" });
      lastWs().triggerMessage({ type: "error", content: "Something went wrong" });
    });
    expect(result.current.messages[0].content).toBe("Something went wrong");
  });

  it("appends staff message", () => {
    const { result } = renderHook(() => useWebSocket("conv-1"));
    act(() => {
      lastWs().triggerOpen();
      lastWs().triggerMessage({ role: "staff", content: "I'll help you" });
    });
    expect(result.current.messages[0]).toEqual({ role: "staff", content: "I'll help you" });
  });

  it("ignores non-JSON messages without throwing", async () => {
    const warnSpy = vi.spyOn(console, "warn").mockImplementation(() => {});
    const { result } = renderHook(() => useWebSocket("conv-1"));
    await act(async () => {
      lastWs().triggerOpen();
      lastWs().onmessage?.({ data: "not json ~~~" });
    });
    expect(result.current.messages).toHaveLength(0);
    warnSpy.mockRestore();
  });
});

// ── sendMessage ───────────────────────────────────────────────────────────────

describe("useWebSocket — sendMessage", () => {
  it("adds customer message to state and sends over socket", () => {
    const { result } = renderHook(() => useWebSocket("conv-1"));
    const ws = lastWs();
    act(() => ws.triggerOpen());
    const sendSpy = vi.spyOn(ws, "send");

    act(() => result.current.sendMessage("Hello!"));

    expect(result.current.messages[0]).toEqual({ role: "customer", content: "Hello!" });
    expect(sendSpy).toHaveBeenCalledWith("Hello!");
  });

  it("does nothing when socket is not open", () => {
    const { result } = renderHook(() => useWebSocket("conv-1"));
    const ws = lastWs();
    ws.readyState = 3; // CLOSED
    const sendSpy = vi.spyOn(ws, "send");

    act(() => result.current.sendMessage("Hello!"));

    expect(result.current.messages).toHaveLength(0);
    expect(sendSpy).not.toHaveBeenCalled();
  });
});
