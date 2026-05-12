import { useState, useEffect, useCallback, useRef } from "react";
import { WS_RECONNECT_DELAY_MS, WS_CLOSE_CODE_ABNORMAL } from "./constants";
import type { ChatMessage } from "../types/chat";

/**
 * WebSocket hook for real-time chat via the `/api/ws/chat/{conversationId}` endpoint.
 *
 * Handles `delta`, `done`, `error`, and `staff` message types. Automatically
 * reconnects on unexpected closures (3s delay). Terminates permanently when
 * the server sends close code 4000 (resolved conversation) or 1006 without a
 * completed handshake (conversation not found / HTTP upgrade rejected).
 */
export function useWebSocket(conversationId: string | null) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [connected, setConnected] = useState(false);
  const [terminated, setTerminated] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  // Permanently stops all reconnect attempts when set to true.
  const terminalRef = useRef(false);
  // Always holds the latest connect fn — avoids stale closure in setTimeout.
  const connectRef = useRef<() => void>(() => {});

  const connect = useCallback(() => {
    if (!conversationId) return;
    if (terminalRef.current) return;

    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const ws = new WebSocket(`${protocol}//${window.location.host}/api/ws/chat/${conversationId}`);

    // Track whether the handshake (HTTP 101) ever succeeded.
    let handshakeCompleted = false;

    ws.onopen = () => {
      handshakeCompleted = true;
      setConnected(true);
    };

    ws.onclose = (event) => {
      setConnected(false);

      // 4000: server cleanly closed a resolved conversation — do not retry.
      if (event.code === 4000) {
        terminalRef.current = true;
        setTerminated(true);
        return;
      }

      // 1006 without a completed handshake means the HTTP upgrade was rejected
      // (conversation not found, server returned a non-101 response).
      // Retrying would just get the same rejection endlessly.
      if (event.code === WS_CLOSE_CODE_ABNORMAL && !handshakeCompleted) {
        terminalRef.current = true;
        setTerminated(true);
        return;
      }

      // All other closes (network drop, server restart, etc.) — retry.
      setTimeout(() => connectRef.current(), WS_RECONNECT_DELAY_MS);
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);

        /**
         * Upserts the last assistant message in the list.
         * If the last message is already from the assistant, replaces its content;
         * otherwise appends a new assistant message.
         */
        function upsertAssistantMessage(prev: ChatMessage[], content: string): ChatMessage[] {
          const copy = [...prev];
          const last = copy[copy.length - 1];
          if (last && last.role === "assistant") {
            copy[copy.length - 1] = { ...last, content };
          } else {
            copy.push({ role: "assistant", content });
          }
          return copy;
        }

        if (data.type === "delta") {
          setMessages((prev) => {
            const last = prev[prev.length - 1];
            const newContent = last && last.role === "assistant"
              ? last.content + data.content
              : data.content;
            return upsertAssistantMessage(prev, newContent);
          });
        } else if (data.type === "done") {
          // in-progress message is already in the array — no action needed
        } else if (data.type === "error") {
          setMessages((prev) => upsertAssistantMessage(prev, data.content));
        } else if (data.role === "staff") {
          setMessages((prev) => [...prev, { role: data.role, content: data.content }]);
        } else {
          console.warn("WebSocket received unrecognized message type:", data.type);
        }
      } catch (err) {
        console.warn("WebSocket received non-JSON message", err);
      }
    };

    wsRef.current = ws;
  }, [conversationId]);

  // Keep connectRef current so setTimeout always calls the latest version.
  useEffect(() => {
    connectRef.current = connect;
  }, [connect]);

  useEffect(() => {
    terminalRef.current = false;
    setTerminated(false);
    connect();
    return () => {
      wsRef.current?.close();
    };
  }, [connect]);

  const sendMessage = useCallback((content: string) => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
    setMessages((prev) => [...prev, { role: "customer", content }]);
    wsRef.current.send(content);
  }, []);

  return { messages, sendMessage, connected, terminated };
}
