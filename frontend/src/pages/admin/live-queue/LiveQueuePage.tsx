import { useState, useEffect } from "react";
import api from "../../../api/axios-instance";
import { Badge, Button } from "../../../components/ui";
import TakeoverPanel from "./TakeoverPanel";

interface Conversation {
  id: string;
  customer_id: string;
  customer_name: string | null;
  customer_email: string | null;
  customer_phone: string | null;
  status: string;
  handover_summary: string | null;
  updated_at: string;
}

export default function LiveQueuePage() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  async function fetchPending() {
    try {
      const res = await api.get("/chat/conversations", { params: { status: "pending_human,human_active" } });
      setConversations(Array.isArray(res.data) ? res.data : []);
    } catch { setConversations([]); }
  }

  useEffect(() => { fetchPending(); const t = setInterval(fetchPending, 10000); return () => clearInterval(t); }, []);

  function parseSummary(conv: Conversation) {
    try { return conv.handover_summary ? JSON.parse(conv.handover_summary) : null; } catch { return null; }
  }

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Live Queue</h1>
      {selectedId ? (
        <TakeoverPanel conversationId={selectedId} onClose={() => { setSelectedId(null); fetchPending(); }} />
      ) : (
        <div className="space-y-3">
          {conversations.length === 0 && <p className="text-gray-500">No pending conversations.</p>}
          {conversations.map((c) => {
            const summary = parseSummary(c);
            return (
              <div key={c.id} className="bg-white rounded-lg border border-gray-200 p-4">
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-2">
                    <Badge variant={c.status === "pending_human" ? "warning" : "secondary"}>
                      {c.status === "pending_human" ? "Pending" : "Active"}
                    </Badge>
                    <div className="flex flex-col">
                      <span className="text-sm font-medium text-gray-900">
                        {c.customer_name ?? "Unknown"}
                      </span>
                      {c.customer_email && (
                        <span className="text-xs text-gray-500">{c.customer_email}</span>
                      )}
                    </div>
                  </div>
                  <Button onClick={() => setSelectedId(c.id)}>
                    {c.status === "pending_human" ? "Take Over" : "View"}
                  </Button>
                </div>
                {summary && (
                  <div className="text-sm space-y-1">
                    <p><span className="font-medium">Bottleneck:</span> <span className="text-yellow-700">{summary.bottleneck}</span></p>
                    <p><span className="font-medium">Current Ask:</span> {summary.current_ask}</p>
                    <p className="text-gray-500 text-xs">{new Date(c.updated_at).toLocaleTimeString()}</p>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
