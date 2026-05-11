import { useState, useEffect, useMemo, useRef } from "react";
import Fuse from "fuse.js";
import { MessageSquare } from "lucide-react";
import api from "../../../api/axios-instance";
import { Badge, Button, Input, Skeleton } from "../../../components/ui";
import TakeoverPanel from "./TakeoverPanel";
import { useAuth } from "../../../lib/auth";
import type { OutletRef } from "../../../types/models";
import { PLATFORM_LABELS } from "../../../types/platform";
import { FUSE_THRESHOLD, POLL_INTERVAL_MS } from "../../../lib/constants";

interface Conversation {
  id: string;
  customer_id: string;
  customer_name: string | null;
  customer_email: string | null;
  customer_phone: string | null;
  platform: string;
  status: string;
  handover_summary: string | null;
  outlet_id: string | null;
  outlet_name: string | null;
  updated_at: string;
}

const STATUS_FILTERS = [
  { key: "active", label: "Active" },
  { key: "pending_human", label: "Pending" },
  { key: "human_active", label: "In Progress" },
  { key: "resolved", label: "Resolved" },
] as const;

const ALL_STATUS_KEYS = STATUS_FILTERS.map((s) => s.key);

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

export default function LiveQueuePage({ outletId }: { outletId?: string } = {}) {
  const { user } = useAuth();
  const isGlobalAdmin = user?.role === "admin" && !outletId;

  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [search, setSearch] = useState("");
  const [activeStatuses, setActiveStatuses] = useState<Set<string>>(new Set());
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [outlets, setOutlets] = useState<OutletRef[]>([]);
  const [routingId, setRoutingId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => { mountedRef.current = false; };
  }, []);

  async function fetchConversations() {
    setIsLoading(true);
    try {
      const params: Record<string, string> = {};
      if (activeStatuses.size > 0 && activeStatuses.size < ALL_STATUS_KEYS.length) {
        params.status = Array.from(activeStatuses).join(",");
      }
      const url = outletId
        ? `/outlets/${outletId}/conversations`
        : "/chat/conversations";
      const res = await api.get(url, { params });
      if (mountedRef.current) setConversations(Array.isArray(res.data) ? res.data : []);
    } catch {
      if (mountedRef.current) setConversations([]);
    } finally {
      if (mountedRef.current) setIsLoading(false);
    }
  }

  useEffect(() => {
    fetchConversations();
    const t = setInterval(fetchConversations, POLL_INTERVAL_MS);
    return () => clearInterval(t);
  }, [activeStatuses, outletId]);

  // Fetch outlet list for the routing dropdown (admin view only)
  useEffect(() => {
    if (!isGlobalAdmin) return;
    api.get("/outlets", { params: { include_inactive: false } })
      .then((r) => { if (mountedRef.current) setOutlets(r.data ?? []); })
      .catch((err) => { if (mountedRef.current) console.warn("Failed to fetch outlet list", err); });
  }, [isGlobalAdmin]);

  async function handleRoute(conversationId: string, newOutletId: string | null) {
    setRoutingId(conversationId);
    try {
      await api.patch(`/chat/conversations/${conversationId}/outlet`, {
        outlet_id: newOutletId,
      });
      await fetchConversations();
    } catch (err) {
      console.warn("Failed to route conversation", err);
    } finally {
      setRoutingId(null);
    }
  }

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
      threshold: FUSE_THRESHOLD,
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
        isAdmin={isGlobalAdmin}
        outlets={outlets}
        outletId={outletId}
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
                ? "bg-primary text-primary-foreground"
                : "bg-background text-foreground border border-border hover:bg-muted"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      <div className="space-y-3">
        {isLoading ? (
          Array.from({ length: 5 }).map((_, i) => (
            <Skeleton key={i} className="h-24 w-full rounded-lg" />
          ))
        ) : displayed.length === 0 ? (
          <div className="flex flex-col items-center gap-3 text-muted-foreground py-12">
            <MessageSquare className="size-10 opacity-40" />
            <div className="text-center">
              <p className="font-medium">No conversations</p>
              <p className="text-sm">All caught up — no active escalations</p>
            </div>
          </div>
        ) : (
        displayed.map((c) => {
          const isUnassigned = isGlobalAdmin && !c.outlet_id;
          return (
            <div
              key={c.id}
              className={`bg-white rounded-lg border p-4 ${
                isUnassigned
                  ? "border-amber-400 ring-1 ring-amber-200"
                  : "border-gray-200"
              }`}
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-start gap-2 min-w-0">
                  <Badge variant={statusVariant(c.status)}>
                    {statusLabel(c.status)}
                  </Badge>
                  <span className="text-xs text-gray-400 mt-0.5">
                    {PLATFORM_LABELS[c.platform] ?? c.platform}
                  </span>
                  <div className="flex flex-col min-w-0">
                    <span className="text-sm font-medium text-gray-900 truncate">
                      {c.customer_name ?? "Unknown"}
                    </span>
                    {c.customer_email && (
                      <span className="text-xs text-gray-500 truncate">{c.customer_email}</span>
                    )}
                  </div>
                </div>
                <Button onClick={() => setSelectedId(c.id)} className="shrink-0">
                  {c.status === "pending_human" ? "Take Over" : "View"}
                </Button>
              </div>

              {/* Outlet row */}
              <div className="mt-2 flex items-center gap-2">
                {isUnassigned ? (
                  <span className="text-xs font-medium text-amber-600 bg-amber-50 px-2 py-0.5 rounded-full border border-amber-200">
                    Unassigned — needs routing
                  </span>
                ) : c.outlet_name ? (
                  <span className="text-xs text-gray-500">
                    📍 {c.outlet_name}
                  </span>
                ) : null}

                {/* Routing dropdown — admin global view only */}
                {isGlobalAdmin && (
                  <select
                    disabled={routingId === c.id}
                    value={c.outlet_id ?? ""}
                    onChange={(e) => handleRoute(c.id, e.target.value || null)}
                    className="ml-auto text-xs border border-gray-300 rounded px-2 py-0.5 focus:outline-none focus:ring-1 focus:ring-gray-400"
                    title="Route to outlet"
                  >
                    <option value="">Unassigned</option>
                    {outlets.map((o) => (
                      <option key={o.id} value={o.id}>{o.name}</option>
                    ))}
                  </select>
                )}
              </div>

              {c.handover_summary && (
                <p className="text-xs text-gray-500 mt-2 line-clamp-2">
                  <span className="font-medium">Reason:</span> {c.handover_summary}
                </p>
              )}
            </div>
          );
        })
        )}
      </div>
    </div>
  );
}
