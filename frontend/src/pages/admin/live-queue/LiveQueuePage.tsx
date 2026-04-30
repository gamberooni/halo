import { useState, useEffect, useMemo } from "react";
import Fuse from "fuse.js";
import api from "../../../api/axios-instance";
import { Badge, Button, Input } from "../../../components/ui";
import TakeoverPanel from "./TakeoverPanel";

interface Conversation {
  id: string;
  customer_id: string;
  customer_name: string | null;
  customer_email: string | null;
  customer_phone: string | null;
  platform: string;
  status: string;
  handover_summary: string | null;
  updated_at: string;
}

const STATUS_FILTERS = [
  { key: "active", label: "Active" },
  { key: "pending_human", label: "Pending" },
  { key: "human_active", label: "In Progress" },
  { key: "resolved", label: "Resolved" },
] as const;

const ALL_STATUS_KEYS = STATUS_FILTERS.map((s) => s.key);

const PLATFORM_LABELS: Record<string, string> = {
  web: "Web",
  whatsapp: "WhatsApp",
  messenger: "Messenger",
  instagram: "Instagram",
  telegram: "Telegram",
};

const statusVariant = (s: string) => {
  switch (s) {
    case "active": return "success";
    case "pending_human": return "warning";
    case "human_active": return "secondary";
    case "resolved": return "default";
    default: return "default";
  }
};

const statusLabel = (s: string) => {
  switch (s) {
    case "pending_human": return "Pending";
    case "human_active": return "In Progress";
    default: return s.charAt(0).toUpperCase() + s.slice(1);
  }
};

export default function LiveQueuePage() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [search, setSearch] = useState("");
  const [activeStatuses, setActiveStatuses] = useState<Set<string>>(new Set());
  const [selectedId, setSelectedId] = useState<string | null>(null);

  async function fetchConversations() {
    try {
      const params: Record<string, string> = {};
      if (activeStatuses.size > 0 && activeStatuses.size < ALL_STATUS_KEYS.length) {
        params.status = Array.from(activeStatuses).join(",");
      }
      const res = await api.get("/chat/conversations", { params });
      setConversations(Array.isArray(res.data) ? res.data : []);
    } catch {
      setConversations([]);
    }
  }

  useEffect(() => {
    fetchConversations();
    const t = setInterval(fetchConversations, 10000);
    return () => clearInterval(t);
  }, [activeStatuses]);

  function toggleStatus(key: string) {
    setActiveStatuses((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key); else next.add(key);
      return next;
    });
  }

  const fuse = useMemo(
    () => new Fuse(conversations, {
      keys: ["customer_name", "customer_email", "customer_phone"],
      threshold: 0.3,
    }),
    [conversations],
  );

  const displayed = useMemo(() => {
    if (!search) return conversations;
    return fuse.search(search).map((r) => r.item);
  }, [conversations, search, fuse]);

  if (selectedId) {
    return (
      <TakeoverPanel
        conversationId={selectedId}
        onClose={() => { setSelectedId(null); fetchConversations(); }}
      />
    );
  }

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Live Queue</h1>

      <div className="mb-4">
        <Input
          placeholder="Search by name, email, or phone..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      <div className="flex gap-2 mb-6">
        {STATUS_FILTERS.map(({ key, label }) => (
          <button
            key={key}
            onClick={() => toggleStatus(key)}
            className={`px-3 py-1.5 text-sm font-medium rounded-md transition-colors ${
              activeStatuses.has(key)
                ? "bg-gray-900 text-white"
                : "bg-white text-gray-700 border border-gray-300 hover:bg-gray-50"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      <div className="space-y-3">
        {displayed.length === 0 && (
          <p className="text-gray-500 text-sm">No conversations found.</p>
        )}
        {displayed.map((c) => (
          <div key={c.id} className="bg-white rounded-lg border border-gray-200 p-4">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2">
                <Badge variant={statusVariant(c.status)}>
                  {statusLabel(c.status)}
                </Badge>
                <span className="text-xs text-gray-400">
                  {PLATFORM_LABELS[c.platform] ?? c.platform}
                </span>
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
                {c.status === "pending_human" ? "Take Over" : c.status === "resolved" ? "View" : "View"}
              </Button>
            </div>
            {c.handover_summary && (
              <div className="text-sm space-y-1">
                <p><span className="font-medium">Reason:</span> {c.handover_summary}</p>
                <p className="text-gray-500 text-xs">
                  {new Date(c.updated_at).toLocaleTimeString()}
                </p>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
