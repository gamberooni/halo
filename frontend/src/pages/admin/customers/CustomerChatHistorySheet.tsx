import { useState, useEffect, useMemo } from "react";
import api from "../../../api/axios-instance";
import type { Customer, Conversation } from "./types";
import type { Message } from "../../../types/models";
import { PLATFORM_LABELS } from "../../../types/platform";
import { statusVariant, statusLabel } from "./constants";
import { Badge, Sheet } from "../../../components/ui";

export function CustomerChatHistorySheet({ customer, onClose }: { customer: Customer; onClose: () => void }) {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activePlatform, setActivePlatform] = useState<string | null>(null);
  const [expandedConvId, setExpandedConvId] = useState<string | null>(null);
  const [messagesCache, setMessagesCache] = useState<Record<string, Message[]>>({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api.get("/chat/conversations", { params: { customer_id: customer.id } })
      .then((res) => {
        const convs = Array.isArray(res.data) ? res.data : [];
        setConversations(convs);
        const platforms = [...new Set(convs.map((c: Conversation) => c.platform))];
        setActivePlatform(platforms.length > 0 ? platforms[0] : null);
      })
      .catch(() => setConversations([]))
      .finally(() => setLoading(false));
  }, [customer.id]);

  const platforms = useMemo(
    () => [...new Set(conversations.map((c) => c.platform))],
    [conversations],
  );

  const filtered = useMemo(
    () => conversations
      .filter((c) => c.platform === activePlatform)
      .sort((a, b) => new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime()),
    [conversations, activePlatform],
  );

  async function toggleExpand(convId: string) {
    if (expandedConvId === convId) {
      setExpandedConvId(null);
      return;
    }
    setExpandedConvId(convId);
    if (!messagesCache[convId]) {
      const res = await api.get(`/chat/conversations/${convId}/messages`);
      setMessagesCache((prev) => ({ ...prev, [convId]: res.data }));
    }
  }

  const roleStyle = (role: string) => {
    switch (role) {
      case "customer": return "bg-blue-50 ml-8";
      case "staff": return "bg-purple-50 mr-8";
      case "assistant": return "bg-gray-50 mr-8";
      default: return "bg-gray-50";
    }
  };

  return (
    <Sheet
      open={true}
      onClose={onClose}
      title={`Chat History — ${customer.name}`}
    >
      {loading ? (
        <p className="text-sm text-gray-400 text-center mt-8">Loading...</p>
      ) : conversations.length === 0 ? (
        <p className="text-sm text-gray-400 text-center mt-8">No chat history for this customer.</p>
      ) : (
        <div className="space-y-4">
          {platforms.length > 1 && (
            <div className="flex gap-1 border-b border-gray-200 pb-2">
              {platforms.map((p) => (
                <button
                  key={p}
                  onClick={() => setActivePlatform(p)}
                  className={`px-3 py-1.5 text-sm font-medium rounded-md transition-colors ${
                    activePlatform === p
                      ? "bg-primary text-primary-foreground"
                      : "bg-background text-foreground border border-border hover:bg-muted"
                  }`}
                >
                  {PLATFORM_LABELS[p] ?? p}
                </button>
              ))}
            </div>
          )}

          <div className="space-y-3 max-h-[calc(100vh-8rem)] overflow-y-auto">
            {filtered.map((c) => (
              <div key={c.id} className="border border-gray-200 rounded-lg">
                <button
                  className="w-full flex items-center justify-between p-3 text-left hover:bg-gray-50"
                  onClick={() => toggleExpand(c.id)}
                >
                  <div className="flex items-center gap-2">
                    <Badge variant={statusVariant(c.status)}>{statusLabel(c.status)}</Badge>
                    <span className="text-xs text-gray-500">
                      {new Date(c.updated_at).toLocaleString()}
                    </span>
                  </div>
                  <span className="text-xs text-gray-400">
                    {expandedConvId === c.id ? "▲" : "▼"}
                  </span>
                </button>
                {expandedConvId === c.id && (
                  <div className="border-t border-gray-100 p-3 space-y-2 bg-gray-50">
                    {(messagesCache[c.id] ?? []).length === 0 ? (
                      <p className="text-xs text-gray-400 text-center py-2">No messages.</p>
                    ) : (
                      (messagesCache[c.id] ?? []).map((m) => (
                        <div key={m.id} className={`p-3 rounded-lg text-sm ${roleStyle(m.role)}`}>
                          <p className="text-xs font-medium text-gray-500 mb-1 capitalize">{m.role}</p>
                          <p>{m.content}</p>
                          <p className="text-xs text-gray-400 mt-1">
                            {new Date(m.created_at).toLocaleTimeString()}
                          </p>
                        </div>
                      ))
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </Sheet>
  );
}
