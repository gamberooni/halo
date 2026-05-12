import { useEffect, useState, useCallback, useRef } from "react";
import { useAuth } from "./auth";
import { toast } from "sonner";
import { SSE_RECONNECT_DELAY_MS } from "./constants";

interface EscalationEvent {
  type: string;
  conversation_id: string;
  customer_id: string;
  reason: string;
  summary?: string;
}

/**
 * SSE hook for admin notifications (escalations).
 * Uses fetch + ReadableStream instead of EventSource so the auth token
 * is sent via Authorization header rather than exposed in URL query params.
 */
export function useSSE() {
  const { token } = useAuth();
  const [pendingCount, setPendingCount] = useState(0);
  const abortRef = useRef<AbortController | null>(null);
  const reconnectRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const connectRef = useRef<(() => (() => void) | void) | null>(null);

  const connect = useCallback(() => {
    if (!token) return;

    const abortController = new AbortController();
    abortRef.current = abortController;

    (async () => {
      try {
        const resp = await fetch("/api/admin/notifications", {
          headers: { Authorization: `Bearer ${token}` },
          signal: abortController.signal,
        });

        if (!resp.ok || !resp.body) {
          console.warn(`SSE connection failed, reconnecting in ${SSE_RECONNECT_DELAY_MS}ms`);
          reconnectRef.current = setTimeout(() => connectRef.current?.(), SSE_RECONNECT_DELAY_MS);
          return;
        }

        const reader = resp.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        let currentEventType = "";

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split("\n");
          buffer = lines.pop() || "";

          for (const line of lines) {
            if (line.startsWith("event: ")) {
              currentEventType = line.slice(7).trim();
              continue;
            }
            if (line.startsWith("data: ")) {
              const eventType = currentEventType;
              currentEventType = "";
              if (eventType !== "escalation") continue;
              const dataStr = line.slice(6);
              try {
                const data: EscalationEvent = JSON.parse(dataStr);
                setPendingCount((c) => c + 1);
                toast(`New escalation: ${data.reason}`, { id: "escalation" });
              } catch (err) {
                console.error("Failed to parse escalation event", err);
              }
            }
          }
        }
      } catch (err: unknown) {
        if (err instanceof DOMException && err.name === "AbortError") return;
        console.warn(`SSE connection error, reconnecting in ${SSE_RECONNECT_DELAY_MS}ms`, err);
      }
      reconnectRef.current = setTimeout(() => connectRef.current?.(), SSE_RECONNECT_DELAY_MS);
    })().catch(() => {});

    return () => {
      abortController.abort();
      abortRef.current = null;
    };
  }, [token]);

  useEffect(() => {
    connectRef.current = connect;
  });

  useEffect(() => {
    const cleanup = connect();
    return () => {
      cleanup?.();
      if (reconnectRef.current) {
        clearTimeout(reconnectRef.current);
        reconnectRef.current = null;
      }
    };
  }, [connect]);

  return { pendingCount };
}
