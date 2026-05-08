import { toast } from "sonner";
import { useState, useEffect, useMemo, useCallback } from "react";
import Fuse from "fuse.js";
import { MoreHorizontal, UserCircle, Link2, Unlink } from "lucide-react";
import api from "../../../api/axios-instance";
import {
  Button, Input, Badge, Sheet, Skeleton, Separator,
  Table, TableHeader, TableBody, TableRow, TableHead, TableCell, TableCaption,
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent,
  AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
  Dialog,
  DropdownMenu, DropdownMenuTrigger, DropdownMenuContent,
  DropdownMenuItem, DropdownMenuSeparator,
} from "../../../components/ui";

interface LinkedTo {
  id: string;
  name: string;
}

interface Customer {
  id: string;
  name: string;
  email: string;
  phone: string | null;
  is_active: boolean;
  preferred_channel: string | null;
  preferred_channel_manual: boolean;
  whatsapp_id: string | null;
  messenger_id: string | null;
  instagram_id: string | null;
  linked_to: LinkedTo | null;
}

interface CustomerLink {
  id: string;
  primary_customer_id: string;
  linked_customer_id: string;
  linked_by: string | null;
  created_at: string;
}

interface CustomerNote {
  id: string;
  customer_id: string;
  content: string;
  author_name: string | null;
  created_at: string;
  updated_at: string;
}

interface Conversation {
  id: string;
  customer_id: string;
  customer_name: string | null;
  platform: string;
  status: string;
  updated_at: string;
}

interface Message {
  id: string;
  role: string;
  content: string;
  created_at: string;
}

interface MergeSuggestion {
  id: string;
  customer_id: string;
  suspected_customer_id: string;
  source: string;
  created_at: string;
  dismissed_at: string | null;
  dismissed_permanently: boolean;
  primary_profile: { id: string; name: string; email: string; phone: string | null } | null;
  suspected_profile: { id: string; name: string; email: string; phone: string | null } | null;
}

interface MergePreview {
  primary: { id: string; name: string; email: string; phone: string | null };
  linked: { id: string; name: string; email: string; phone: string | null };
  appointments: number;
  conversations: number;
  notes: number;
  blasts: number;
}

interface InsightCategory {
  key: string;
  icon: string;
  label: string;
}

const CHAT_PLATFORM_LABELS: Record<string, string> = {
  web: "Web",
  whatsapp: "WhatsApp",
  messenger: "Messenger",
  instagram: "Instagram",
  telegram: "Telegram",
};

const INSIGHT_CATEGORIES: InsightCategory[] = [
  { key: "visit_frequency",    icon: "📅", label: "Visit frequency" },
  { key: "preferred_services", icon: "💆", label: "Preferred services" },
  { key: "preferred_employee", icon: "👤", label: "Preferred employee" },
  { key: "preferred_outlet",   icon: "📍", label: "Preferred outlet" },
  { key: "preferred_time_slots", icon: "🕐", label: "Preferred time" },
  { key: "cancellation_rate",  icon: "❌", label: "Cancellation rate" },
  { key: "pain_points",        icon: "⚠️", label: "Pain points" },
  { key: "booking_lead_time",  icon: "📋", label: "Booking lead time" },
  { key: "no_show_count",      icon: "🚫", label: "No-show count" },
  { key: "lifetime_value",     icon: "💰", label: "Lifetime value" },
];

const statusVariant = (s: string) => {
  switch (s) {
    case "active":       return "status-active" as const;
    case "pending_human": return "status-pending" as const;
    case "human_active": return "status-in-progress" as const;
    case "resolved":     return "status-resolved" as const;
    default:             return "outline" as const;
  }
};

const statusLabel = (s: string) => {
  switch (s) {
    case "pending_human": return "Pending";
    case "human_active": return "In Progress";
    default: return s.charAt(0).toUpperCase() + s.slice(1);
  }
};

function CustomerChatHistorySheet({ customer, onClose }: { customer: Customer; onClose: () => void }) {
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
                  {CHAT_PLATFORM_LABELS[p] ?? p}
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

function OptOutSection({ customerId }: { customerId: string }) {
  const [optOuts, setOptOuts] = useState<{ platform: string }[]>([]);
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    try {
      const res = await api.get(`/customers/${customerId}/opt-outs`);
      setOptOuts(res.data);
    } catch { /* endpoint may not exist yet */ }
    setLoading(false);
  }

  useEffect(() => { load(); }, [customerId]);

  async function clearOptOut(platform: string) {
    try {
      await api.delete(`/customers/${customerId}/opt-out?platform=${platform}`);
      load();
    } catch { /* ignore */ }
  }

  if (loading) return <p className="text-xs text-gray-400">Loading opt-outs...</p>;
  if (optOuts.length === 0) return <p className="text-xs text-gray-400">No opt-outs</p>;

  return (
    <div>
      <h3 className="text-sm font-semibold mb-2">Opted Out Channels</h3>
      <div className="space-y-1">
        {optOuts.map((oo) => (
          <div key={oo.platform} className="flex items-center justify-between bg-yellow-50 border border-yellow-200 rounded px-3 py-1.5">
            <span className="text-xs font-medium capitalize">{oo.platform}</span>
            <Button variant="outline" size="sm" onClick={() => clearOptOut(oo.platform)}>
              Clear opt-out
            </Button>
          </div>
        ))}
      </div>
    </div>
  );
}

function InsightsPanel({ customerId }: { customerId: string }) {
  const [insights, setInsights] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  async function load() {
    setLoading(true);
    try {
      const res = await api.get(`/customers/${customerId}/insights`);
      setInsights(res.data.insights);
    } catch {
      setInsights(null);
    } finally {
      setLoading(false);
    }
  }

  async function handleRefresh() {
    setRefreshing(true);
    try {
      const res = await api.post(`/customers/${customerId}/insights/refresh`);
      setInsights(res.data.insights);
    } finally {
      setRefreshing(false);
    }
  }

  useEffect(() => { load(); }, [customerId]);

  return (
    <div>
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold text-gray-900">AI Insights</h3>
        <Button variant="ghost" onClick={handleRefresh} disabled={refreshing} size="sm">
          {refreshing ? "Refreshing..." : "↻ Refresh"}
        </Button>
      </div>
      {loading ? (
        <p className="text-xs text-gray-400">Loading insights...</p>
      ) : insights === null ? (
        <div className="space-y-2">
          <p className="text-xs text-gray-400">No insights yet.</p>
          <Button variant="outline" onClick={handleRefresh} disabled={refreshing} size="sm">
            Generate now
          </Button>
        </div>
      ) : (
        <div className="space-y-3">
          {INSIGHT_CATEGORIES.map(({ key, icon, label }) => {
            const value = insights[key];
            if (!value) return null;
            const display = Array.isArray(value) ? (value.length === 0 ? "None noted" : value.join(", ")) : String(value);
            return (
              <div key={key}>
                <p className="text-xs font-medium text-gray-500">{icon} {label}</p>
                <p className="text-sm text-gray-800">{display}</p>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

function NotesPanel({ customerId }: { customerId: string }) {
  const [notes, setNotes] = useState<CustomerNote[]>([]);
  const [addingNote, setAddingNote] = useState(false);
  const [newContent, setNewContent] = useState("");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editContent, setEditContent] = useState("");
  const [confirmState, setConfirmState] = useState<{ open: boolean; noteId: string }>({ open: false, noteId: "" });

  async function loadNotes() {
    try {
      const res = await api.get(`/customers/${customerId}/notes`);
      setNotes(Array.isArray(res.data) ? res.data : []);
    } catch {
      setNotes([]);
    }
  }

  useEffect(() => { loadNotes(); }, [customerId]);

  async function handleAdd() {
    if (!newContent.trim()) return;
    await api.post(`/customers/${customerId}/notes`, { content: newContent.trim() });
    setNewContent("");
    setAddingNote(false);
    loadNotes();
  }

  async function handleSaveEdit(noteId: string) {
    if (!editContent.trim()) return;
    await api.patch(`/customers/${customerId}/notes/${noteId}`, { content: editContent.trim() });
    setEditingId(null);
    loadNotes();
  }

  async function handleDelete(noteId: string) {
    setConfirmState({ open: true, noteId });
  }

  async function doDelete() {
    await api.delete(`/customers/${customerId}/notes/${confirmState.noteId}`);
    loadNotes();
  }

  return (
    <>
    <div>
      <h3 className="text-sm font-semibold text-gray-900 mb-3">Staff Notes</h3>
      <div className="space-y-3">
        {notes.length === 0 && !addingNote && (
          <p className="text-xs text-gray-400">No notes yet.</p>
        )}
        {notes.map((note) => (
          <div key={note.id} className="rounded-md border border-gray-200 p-3">
            {editingId === note.id ? (
              <div className="space-y-2">
                <textarea
                  className="w-full rounded border border-gray-300 p-2 text-sm resize-none"
                  rows={3}
                  value={editContent}
                  onChange={(e) => setEditContent(e.target.value)}
                />
                <div className="flex gap-2">
                  <Button onClick={() => handleSaveEdit(note.id)} size="sm">Save</Button>
                  <Button variant="ghost" onClick={() => setEditingId(null)} size="sm">Cancel</Button>
                </div>
              </div>
            ) : (
              <>
                <p className="text-sm text-gray-800 mb-2">{note.content}</p>
                <div className="flex items-center justify-between">
                  <p className="text-xs text-gray-400">
                    — {note.author_name ?? "Unknown"}, {new Date(note.created_at).toLocaleDateString()}
                  </p>
                  <div className="flex gap-1">
                    <Button variant="ghost" size="xs" onClick={() => { setEditingId(note.id); setEditContent(note.content); }}>✏️</Button>
                    <Button variant="ghost" size="xs" onClick={() => handleDelete(note.id)}>🗑️</Button>
                  </div>
                </div>
              </>
            )}
          </div>
        ))}
        {addingNote ? (
          <div className="rounded-md border border-gray-200 p-3 space-y-2">
            <textarea
              className="w-full rounded border border-gray-300 p-2 text-sm resize-none"
              rows={3}
              placeholder="Add a note..."
              value={newContent}
              onChange={(e) => setNewContent(e.target.value)}
              autoFocus
            />
            <div className="flex gap-2">
              <Button onClick={handleAdd} size="sm">Save</Button>
              <Button variant="ghost" onClick={() => { setAddingNote(false); setNewContent(""); }} size="sm">Cancel</Button>
            </div>
          </div>
        ) : (
          <button
            className="text-xs text-gray-500 hover:text-gray-700 underline"
            onClick={() => setAddingNote(true)}
          >
            + Add Note
          </button>
        )}
      </div>
    </div>

    <AlertDialog open={confirmState.open} onOpenChange={(v) => !v && setConfirmState((s) => ({ ...s, open: false }))}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete Note</AlertDialogTitle>
          <AlertDialogDescription>This will permanently delete the staff note.</AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Cancel</AlertDialogCancel>
          <AlertDialogAction onClick={() => { doDelete(); setConfirmState((s) => ({ ...s, open: false })); }}>
            Delete
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
    </>
  );
}

const PLATFORM_LABELS: Record<string, { label: string; color: string }> = {
  whatsapp: { label: "WhatsApp", color: "bg-green-100 text-green-800" },
  messenger: { label: "Messenger", color: "bg-blue-100 text-blue-800" },
  instagram: { label: "Instagram", color: "bg-pink-100 text-pink-800" },
};

const PLATFORM_OPTIONS = ["whatsapp", "messenger", "instagram"] as const;

function PreferredChannelSection({
  customer,
  onCustomerUpdate,
}: {
  customer: Customer;
  onCustomerUpdate: (updated: Customer) => void;
}) {
  const [dropdownOpen, setDropdownOpen] = useState(false);

  const handleSelect = useCallback(
    async (platform: string | null) => {
      setDropdownOpen(false);
      try {
        if (platform === null) {
          const res = await api.patch(`/customers/${customer.id}`, {
            clear_preferred_channel: true,
          });
          onCustomerUpdate(res.data);
        } else {
          const res = await api.patch(`/customers/${customer.id}`, {
            preferred_channel: platform,
          });
          onCustomerUpdate(res.data);
        }
      } catch {
        // silently fail — next load will refresh
      }
    },
    [customer.id, onCustomerUpdate],
  );

  const badgeInfo = customer.preferred_channel
    ? PLATFORM_LABELS[customer.preferred_channel] ?? {
        label: customer.preferred_channel,
        color: "bg-gray-100 text-gray-800",
      }
    : null;

  return (
    <div>
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold text-gray-900">Preferred Channel</h3>
        <div className="relative">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setDropdownOpen((prev) => !prev)}
          >
            <span className="sr-only">Edit preferred channel</span>
            ✎
          </Button>
          {dropdownOpen && (
            <div className="absolute right-0 top-full mt-1 z-50 w-36 rounded-md border border-gray-200 bg-white shadow-lg">
              {PLATFORM_OPTIONS.map((p) => (
                <button
                  key={p}
                  className="block w-full text-left px-3 py-2 text-sm text-gray-700 hover:bg-gray-100"
                  onClick={() => handleSelect(p)}
                >
                  {PLATFORM_LABELS[p].label}
                </button>
              ))}
              <hr className="border-gray-100" />
              <button
                className="block w-full text-left px-3 py-2 text-sm text-gray-500 hover:bg-gray-100"
                onClick={() => handleSelect(null)}
              >
                Clear
              </button>
            </div>
          )}
        </div>
      </div>
      <div className="flex items-center gap-2">
        {badgeInfo ? (
          <>
            <span
              className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${badgeInfo.color}`}
            >
              {badgeInfo.label}
            </span>
            {customer.preferred_channel_manual && (
              <span className="text-xs text-gray-400">(manual)</span>
            )}
          </>
        ) : (
          <span className="text-sm text-gray-400">Not set</span>
        )}
      </div>
    </div>
  );
}

function LinkedAccountsSection({ customer, refreshKey, onRefresh }: { customer: Customer; refreshKey: number; onRefresh: () => void }) {
  const [linkedCustomers, setLinkedCustomers] = useState<(Customer & { linked_to?: LinkedTo | null })[]>([]);
  const [loading, setLoading] = useState(true);
  const [unlinkTarget, setUnlinkTarget] = useState<(Customer & { linked_to?: LinkedTo | null }) | null>(null);

  async function loadLinked() {
    setLoading(true);
    try {
      const res = await api.get(`/customers/${customer.id}/linked`);
      setLinkedCustomers(res.data);
    } catch {
      setLinkedCustomers([]);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadLinked(); }, [customer.id, refreshKey]);

  async function handleUnlink(linkedId: string) {
    try {
      await api.delete(`/customers/merge/${linkedId}`);
      toast.success("Customer unlinked");
      loadLinked();
      onRefresh();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: { message?: string } } } })?.response?.data?.detail?.message ?? "Failed to unlink";
      toast.error(msg);
    }
  }

  if (loading) return <p className="text-xs text-gray-400">Loading linked accounts...</p>;

  return (
    <div>
      <h3 className="text-sm font-semibold text-gray-900 mb-3">Linked Accounts</h3>
      {linkedCustomers.length === 0 ? (
        <p className="text-xs text-gray-400">No linked accounts</p>
      ) : (
        <div className="space-y-2">
          {linkedCustomers.map((linked) => (
            <div key={linked.id} className="flex items-center justify-between bg-blue-50 border border-blue-200 rounded px-3 py-2">
              <div>
                <p className="text-sm font-medium">{linked.name}</p>
                <p className="text-xs text-gray-500">{linked.email}</p>
              </div>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setUnlinkTarget(linked)}
                title="Unlink"
              >
                <Unlink className="size-4 text-red-500" />
              </Button>
            </div>
          ))}
        </div>
      )}
      <AlertDialog open={!!unlinkTarget} onOpenChange={(v) => !v && setUnlinkTarget(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Unlink Customer</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to unlink <strong>{unlinkTarget?.name}</strong> ({unlinkTarget?.email})? They will become an independent customer again.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={() => {
                if (unlinkTarget) handleUnlink(unlinkTarget.id);
                setUnlinkTarget(null);
              }}
            >
              Unlink
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}

function MergeDialog({
  customer,
  onRefresh,
  onClose,
}: {
  customer: Customer;
  onRefresh: () => void;
  onClose: () => void;
}) {
  const [step, setStep] = useState<"select" | "preview">("select");
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<Customer[]>([]);
  const [searching, setSearching] = useState(false);
  const [targetCustomer, setTargetCustomer] = useState<Customer | null>(null);
  const [preview, setPreview] = useState<MergePreview | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSearch(query: string) {
    setSearchQuery(query);
    if (query.length < 2) {
      setSearchResults([]);
      return;
    }
    setSearching(true);
    try {
      const res = await api.get("/customers", { params: { search: query } });
      setSearchResults(res.data.filter((c: Customer) => c.id !== customer.id));
    } catch {
      setSearchResults([]);
    } finally {
      setSearching(false);
    }
  }

  async function handleSelectTarget(cust: Customer) {
    setTargetCustomer(cust);
    setLoading(true);
    setError(null);
    try {
      const res = await api.post("/customers/merge/preview", {
        primary_id: customer.id,
        linked_id: cust.id,
      });
      setPreview(res.data);
      setStep("preview");
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: { message?: string } } } })?.response?.data?.detail?.message ?? "Failed to load preview";
      setError(msg);
    } finally {
      setLoading(false);
    }
  }

  async function handleExecute() {
    if (!targetCustomer) return;
    setLoading(true);
    setError(null);
    try {
      await api.post("/customers/merge/execute", {
        primary_id: customer.id,
        linked_id: targetCustomer.id,
      });
      toast.success(`Linked ${targetCustomer.name} to ${customer.name}`);
      onRefresh();
      onClose();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: { message?: string } } } })?.response?.data?.detail?.message ?? "Failed to merge";
      setError(msg);
    } finally {
      setLoading(false);
    }
  }

  return (
    <Dialog open={true} onClose={onClose} title="Link Account">
      {step === "select" ? (
        <div className="space-y-4">
          <Input
            placeholder="Search by name, email, or phone..."
            value={searchQuery}
            onChange={(e) => handleSearch(e.target.value)}
          />
          {searching && <p className="text-sm text-gray-400">Searching...</p>}
          {error && <p className="text-sm text-red-500">{error}</p>}
          {searchResults.length > 0 && (
            <div className="space-y-1 max-h-64 overflow-y-auto border rounded-md">
              {searchResults.map((c) => (
                <button
                  key={c.id}
                  className="w-full text-left px-3 py-2 hover:bg-gray-50 flex items-center justify-between"
                  onClick={() => handleSelectTarget(c)}
                  disabled={loading}
                >
                  <div>
                    <p className="text-sm font-medium">{c.name}</p>
                    <p className="text-xs text-gray-500">{c.email}</p>
                  </div>
                  <span className="text-xs text-blue-500">Select →</span>
                </button>
              ))}
            </div>
          )}
        </div>
      ) : (
        <div className="space-y-4">
          <p className="text-sm font-semibold text-gray-900">Merge Preview</p>
          {preview && (
            <>
              <div className="grid grid-cols-2 gap-4">
                <div className="border rounded-md p-3 bg-blue-50">
                  <p className="text-xs font-semibold text-blue-600 mb-1">Primary (kept)</p>
                  <p className="text-sm font-medium">{preview.primary.name}</p>
                  <p className="text-xs text-gray-500">{preview.primary.email}</p>
                  <p className="text-xs text-gray-500">{preview.primary.phone || "—"}</p>
                </div>
                <div className="border rounded-md p-3 bg-gray-50">
                  <p className="text-xs font-semibold text-gray-600 mb-1">Linked (alias)</p>
                  <p className="text-sm font-medium">{preview.linked.name}</p>
                  <p className="text-xs text-gray-500">{preview.linked.email}</p>
                  <p className="text-xs text-gray-500">{preview.linked.phone || "—"}</p>
                </div>
              </div>
              <div className="bg-gray-50 rounded-md p-3 text-sm space-y-1">
                <p className="font-semibold mb-2">Combined Totals</p>
                <p>Appointments: {preview.appointments}</p>
                <p>Conversations: {preview.conversations}</p>
                <p>Notes: {preview.notes}</p>
                <p>Blasts: {preview.blasts}</p>
              </div>
            </>
          )}
          {error && (
            <div className="rounded-md bg-red-50 border border-red-200 p-3 text-sm text-red-700">
              {error}
            </div>
          )}
          <div className="flex gap-2 justify-between pt-2">
            <Button variant="outline" onClick={() => setStep("select")} disabled={loading}>
              Back
            </Button>
            <Button onClick={handleExecute} disabled={loading}>
              {loading ? "Linking..." : "Confirm Link"}
            </Button>
          </div>
        </div>
      )}
    </Dialog>
  );
}

function SuggestedMergesDialog({ onClose, onRefresh }: { onClose: () => void; onRefresh: () => void }) {
  const [suggestions, setSuggestions] = useState<MergeSuggestion[]>([]);
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [scanResult, setScanResult] = useState<{ added: number } | null>(null);

  async function load() {
    setLoading(true);
    try {
      const res = await api.get("/customers/merge/suggestions");
      setSuggestions(res.data);
    } catch {
      setSuggestions([]);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  async function handleScan() {
    setScanning(true);
    setError(null);
    setScanResult(null);
    try {
      const res = await api.post("/customers/merge/scan");
      setScanResult(res.data);
      await load();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: { message?: string } } } })?.response?.data?.detail?.message ?? "Scan failed";
      setError(msg);
    } finally {
      setScanning(false);
    }
  }

  async function handleAccept(primaryId: string, linkedId: string) {
    setError(null);
    try {
      await api.post("/customers/merge/execute", { primary_id: primaryId, linked_id: linkedId });
      toast.success("Merge completed");
      load();
      onRefresh();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: { message?: string } } } })?.response?.data?.detail?.message ?? "Failed to merge";
      setError(msg);
    }
  }

  async function handleDismiss(suggestionId: string, permanently: boolean) {
    try {
      await api.post(`/customers/merge/suggestions/${suggestionId}/dismiss`, { permanently });
      setSuggestions((prev) => prev.filter((x) => x.id !== suggestionId));
      toast.success(permanently ? "Suggestion permanently dismissed" : "Suggestion skipped for this scan");
    } catch {
      toast.error("Failed to dismiss suggestion");
    }
  }

  return (
    <Dialog open={true} onClose={onClose} title="Suggested Merges" className="sm:max-w-2xl max-h-[85vh] flex flex-col overflow-hidden">
      <div className="flex flex-col min-h-0 gap-3">
        {/* Fixed header controls */}
        <div className="flex items-center justify-between gap-3 shrink-0">
          <p className="text-xs text-gray-500">
            Scan for shared phone numbers, platform IDs, or matching names.
          </p>
          <Button size="sm" variant="outline" onClick={handleScan} disabled={scanning || loading} className="shrink-0">
            {scanning ? "Scanning…" : "Scan Now"}
          </Button>
        </div>

        {scanResult !== null && (
          <div className="rounded-md bg-green-50 border border-green-200 px-3 py-2 text-sm text-green-700 shrink-0">
            Scan complete — {scanResult.added === 0 ? "no new duplicates found" : `${scanResult.added} new suggestion${scanResult.added === 1 ? "" : "s"} added`}
          </div>
        )}

        {error && (
          <div className="rounded-md bg-red-50 border border-red-200 px-3 py-2 text-sm text-red-700 shrink-0">
            {error}
          </div>
        )}

        {/* Scrollable suggestion list */}
        <div className="overflow-y-auto min-h-0 flex flex-col gap-2 pr-1">
          {loading && <p className="text-sm text-gray-400 py-2">Loading suggestions…</p>}

          {!loading && suggestions.length === 0 && (
            <p className="text-sm text-gray-400 py-2">
              No active suggestions. Click <strong>Scan Now</strong> to detect potential duplicates.
            </p>
          )}

          {suggestions.map((s) => (
            <div key={s.id} className="border rounded-md p-3 shrink-0">
              <div className="grid grid-cols-2 gap-2 mb-2">
                {s.primary_profile && (
                  <div className="bg-blue-50 rounded p-2">
                    <p className="text-xs font-semibold text-blue-600 mb-0.5">Customer A</p>
                    <p className="text-sm font-medium leading-tight">{s.primary_profile.name}</p>
                    <p className="text-xs text-gray-500">{s.primary_profile.email}</p>
                    {s.primary_profile.phone && <p className="text-xs text-gray-400">{s.primary_profile.phone}</p>}
                  </div>
                )}
                {s.suspected_profile && (
                  <div className="bg-orange-50 rounded p-2">
                    <p className="text-xs font-semibold text-orange-600 mb-0.5">Customer B</p>
                    <p className="text-sm font-medium leading-tight">{s.suspected_profile.name}</p>
                    <p className="text-xs text-gray-500">{s.suspected_profile.email}</p>
                    {s.suspected_profile.phone && <p className="text-xs text-gray-400">{s.suspected_profile.phone}</p>}
                  </div>
                )}
              </div>
              <div className="flex items-center justify-between">
                <p className="text-xs text-gray-400 capitalize">{s.source.replace(/-/g, " ")} • {new Date(s.created_at).toLocaleDateString()}</p>
                <div className="flex gap-1.5">
                  <Button size="sm" onClick={() => handleAccept(s.customer_id, s.suspected_customer_id)}>
                    Accept
                  </Button>
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button variant="outline" size="sm">Ignore ▾</Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end">
                      <DropdownMenuItem onClick={() => handleDismiss(s.id, false)}>
                        Skip this scan
                      </DropdownMenuItem>
                      <DropdownMenuSeparator />
                      <DropdownMenuItem className="text-red-600" onClick={() => handleDismiss(s.id, true)}>
                        Dismiss permanently
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </Dialog>
  );
}

export default function CustomersPage({ outletId }: { outletId?: string } = {}) {
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [showLinkedFilter, setShowLinkedFilter] = useState<"all" | "primary" | "aliases">("all");
  const [selectedCustomer, setSelectedCustomer] = useState<Customer | null>(null);
  const [chatHistoryCustomer, setChatHistoryCustomer] = useState<Customer | null>(null);
  const [showMergeDialog, setShowMergeDialog] = useState(false);
  const [showSuggestedMerges, setShowSuggestedMerges] = useState(false);
  const [linkedRefreshKey, setLinkedRefreshKey] = useState(0);

  const [editingProfile, setEditingProfile] = useState(false);
  const [editName, setEditName] = useState("");
  const [editEmail, setEditEmail] = useState("");
  const [editPhone, setEditPhone] = useState("");
  const [editProfileError, setEditProfileError] = useState("");
  const [savingProfile, setSavingProfile] = useState(false);

  const fuse = useMemo(
    () => new Fuse(customers, { keys: ["name", "email", "phone"], threshold: 0.3 }),
    [customers],
  );

  const filteredCustomers = useMemo(() => {
    let result = searchQuery ? fuse.search(searchQuery).map((r) => r.item) : customers;
    if (showLinkedFilter === "primary") {
      result = result.filter((c) => !c.linked_to);
    } else if (showLinkedFilter === "aliases") {
      result = result.filter((c) => !!c.linked_to);
    }
    return result;
  }, [customers, searchQuery, showLinkedFilter, fuse]);

  async function fetchCustomers() {
    setIsLoading(true);
    try {
      const url = outletId ? `/outlets/${outletId}/customers` : "/customers";
      const params = outletId ? {} : { include_inactive: true };
      const res = await api.get(url, { params });
      setCustomers(res.data);
    } catch {
      toast.error("Failed to load customers");
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => { fetchCustomers(); }, [outletId]);

  async function toggleActive(cust: Customer) {
    if (cust.is_active) {
      await api.delete(`/customers/${cust.id}`);
    } else {
      await api.post(`/customers/${cust.id}/reactivate`);
    }
    fetchCustomers();
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Customers</h1>
        <Button variant="outline" size="sm" onClick={() => setShowSuggestedMerges(true)}>
          <Link2 className="size-4 mr-2" />
          Suggested Merges
        </Button>
      </div>
      <div className="mb-4 flex gap-2">
        <div className="flex-1">
          <Input
            placeholder="Search by name, email, or phone..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
        </div>
        <select
          className="rounded-md border border-gray-300 px-3 py-2 text-sm bg-white"
          value={showLinkedFilter}
          onChange={(e) => setShowLinkedFilter(e.target.value as "all" | "primary" | "aliases")}
        >
          <option value="all">Show All</option>
          <option value="primary">Primary Only</option>
          <option value="aliases">Aliases Only</option>
        </select>
      </div>
      <Table>
        <TableCaption className="sr-only">A list of customers.</TableCaption>
        <TableHeader>
          <TableRow>
            <TableHead className="w-[200px]">Name</TableHead>
            <TableHead className="w-[260px]">Email</TableHead>
            <TableHead className="w-[140px]">Phone</TableHead>
            <TableHead className="w-[90px]">Status</TableHead>
            <TableHead className="w-[70px]"><span className="sr-only">Actions</span></TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {isLoading ? (
            Array.from({ length: 5 }).map((_, i) => (
              <TableRow key={`sk-${i}`}>
                <TableCell><Skeleton className="h-5 w-28" /></TableCell>
                <TableCell><Skeleton className="h-5 w-48" /></TableCell>
                <TableCell><Skeleton className="h-5 w-24" /></TableCell>
                <TableCell><Skeleton className="h-5 w-16" /></TableCell>
                <TableCell><Skeleton className="h-8 w-8 rounded-md" /></TableCell>
              </TableRow>
            ))
          ) : filteredCustomers.length === 0 ? (
            <TableRow>
              <TableCell colSpan={5} className="py-12 text-center">
                <div className="flex flex-col items-center gap-3 text-muted-foreground">
                  <UserCircle className="size-10 opacity-40" />
                  <div>
                    <p className="font-medium">No customers found</p>
                    <p className="text-sm">Customers appear here after their first booking or chat</p>
                  </div>
                </div>
              </TableCell>
            </TableRow>
          ) : (
            filteredCustomers.map((cust) => (
              <TableRow key={cust.id} onClick={() => setSelectedCustomer(cust)} className="cursor-pointer">
                <TableCell className="font-medium">
                  <div className="flex items-center gap-2 min-w-0">
                    <span className="truncate">{cust.name}</span>
                    {cust.linked_to && (
                      <Badge variant="outline" className="shrink-0 text-xs text-blue-600 border-blue-300">
                        ↳ {cust.linked_to.name}
                      </Badge>
                    )}
                  </div>
                </TableCell>
                <TableCell className="truncate max-w-[260px]">{cust.email}</TableCell>
                <TableCell>{cust.phone || "—"}</TableCell>
                <TableCell>
                  <Badge variant={cust.is_active ? "success" : "destructive"}>
                    {cust.is_active ? "Active" : "Inactive"}
                  </Badge>
                </TableCell>
                <TableCell>
                  <div onClick={(e) => e.stopPropagation()}>
                    <DropdownMenu>
                      <DropdownMenuTrigger asChild>
                        <Button variant="ghost" size="icon" className="size-8">
                          <MoreHorizontal className="size-4" />
                          <span className="sr-only">Actions</span>
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        <DropdownMenuItem onClick={() => setChatHistoryCustomer(cust)}>
                          View History
                        </DropdownMenuItem>
                        <DropdownMenuItem onClick={() => setSelectedCustomer(cust)}>
                          View Details
                        </DropdownMenuItem>
                        <DropdownMenuSeparator />
                        {cust.is_active ? (
                          <DropdownMenuItem
                            variant="destructive"
                            onClick={() => toggleActive(cust)}
                          >
                            Deactivate
                          </DropdownMenuItem>
                        ) : (
                          <DropdownMenuItem onClick={() => toggleActive(cust)}>
                            Reactivate
                          </DropdownMenuItem>
                        )}
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </div>
                </TableCell>
              </TableRow>
            ))
          )}
        </TableBody>
      </Table>

      <Sheet
        open={!!selectedCustomer}
        onClose={() => setSelectedCustomer(null)}
        title={selectedCustomer?.name ?? "Customer Details"}
      >
        {selectedCustomer && (
          <div className="space-y-6">
            <div>
              {editingProfile ? (
                <div className="flex flex-col gap-3">
                  {editProfileError && (
                    <p className="text-sm text-destructive">{editProfileError}</p>
                  )}
                  <div>
                    <label className="block text-xs font-medium text-muted-foreground mb-1">Name</label>
                    <Input
                      value={editName}
                      onChange={(e) => setEditName(e.target.value)}
                      placeholder="Name"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-muted-foreground mb-1">Email</label>
                    <Input
                      value={editEmail}
                      onChange={(e) => setEditEmail(e.target.value)}
                      placeholder="Email"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-muted-foreground mb-1">Phone</label>
                    <Input
                      value={editPhone}
                      onChange={(e) => setEditPhone(e.target.value)}
                      placeholder="Phone"
                    />
                  </div>
                  <div className="flex gap-2">
                    <Button
                      size="sm"
                      onClick={async () => {
                        if (!selectedCustomer) return;
                        setSavingProfile(true);
                        setEditProfileError("");
                        try {
                          const res = await api.patch(`/customers/${selectedCustomer.id}`, {
                            name: editName,
                            email: editEmail,
                            phone: editPhone || null,
                          });
                          setSelectedCustomer(res.data);
                          setEditingProfile(false);
                          fetchCustomers();
                        } catch (err: unknown) {
                          const msg = (err as { response?: { data?: { detail?: { message?: string } } } })?.response?.data?.detail?.message ?? "Failed to save";
                          setEditProfileError(msg);
                        } finally {
                          setSavingProfile(false);
                        }
                      }}
                      disabled={savingProfile}
                    >
                      {savingProfile ? "Saving..." : "Save"}
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setEditingProfile(false)}
                    >
                      Cancel
                    </Button>
                  </div>
                </div>
              ) : (
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <h2 className="text-lg font-semibold">{selectedCustomer.name}</h2>
                    <Badge variant={selectedCustomer.is_active ? "success" : "destructive"}>
                      {selectedCustomer.is_active ? "Active" : "Inactive"}
                    </Badge>
                  </div>
                  <p className="text-sm text-gray-600">{selectedCustomer.email}</p>
                  {selectedCustomer.phone && (
                    <p className="text-sm text-gray-600">{selectedCustomer.phone}</p>
                  )}
                  <Button
                    variant="ghost"
                    size="sm"
                    className="mt-1"
                    onClick={() => {
                      setEditName(selectedCustomer.name);
                      setEditEmail(selectedCustomer.email);
                      setEditPhone(selectedCustomer.phone || "");
                      setEditProfileError("");
                      setEditingProfile(true);
                    }}
                  >
                    ✎ Edit
                  </Button>
                </div>
              )}
              {selectedCustomer.linked_to && (
                <div className="mt-2 flex items-center gap-1 text-sm text-blue-600 bg-blue-50 rounded-md px-2 py-1 w-fit">
                  <Link2 className="size-3" />
                  Linked to {selectedCustomer.linked_to.name}
                </div>
              )}
            </div>

            {(selectedCustomer.whatsapp_id || selectedCustomer.messenger_id || selectedCustomer.instagram_id) && (
              <>
                <Separator />
                <div>
                  <h3 className="text-sm font-semibold text-gray-900 mb-2">Platform Identities</h3>
                  <div className="space-y-1.5">
                    {selectedCustomer.whatsapp_id && (
                      <div className="flex items-center gap-2 text-sm">
                        <span className="inline-flex items-center rounded-full bg-green-50 px-2 py-0.5 text-xs font-medium text-green-700 border border-green-200">WhatsApp</span>
                        <span className="text-muted-foreground text-xs font-mono">{selectedCustomer.whatsapp_id}</span>
                      </div>
                    )}
                    {selectedCustomer.messenger_id && (
                      <div className="flex items-center gap-2 text-sm">
                        <span className="inline-flex items-center rounded-full bg-blue-50 px-2 py-0.5 text-xs font-medium text-blue-700 border border-blue-200">Messenger</span>
                        <span className="text-muted-foreground text-xs font-mono">{selectedCustomer.messenger_id}</span>
                      </div>
                    )}
                    {selectedCustomer.instagram_id && (
                      <div className="flex items-center gap-2 text-sm">
                        <span className="inline-flex items-center rounded-full bg-pink-50 px-2 py-0.5 text-xs font-medium text-pink-700 border border-pink-200">Instagram</span>
                        <span className="text-muted-foreground text-xs font-mono">{selectedCustomer.instagram_id}</span>
                      </div>
                    )}
                  </div>
                </div>
              </>
            )}

            <Separator />

            <PreferredChannelSection
              customer={selectedCustomer}
              onCustomerUpdate={(updated) => {
                setSelectedCustomer(updated);
              }}
            />

            <Separator />

            <LinkedAccountsSection
              customer={selectedCustomer}
              refreshKey={linkedRefreshKey}
              onRefresh={() => {
                fetchCustomers();
              }}
            />

            <Button
              variant="outline"
              className="w-full"
              size="sm"
              onClick={() => setShowMergeDialog(true)}
            >
              <Link2 className="size-4 mr-2" />
              Link Another Account
            </Button>

            <Separator />

            <OptOutSection customerId={selectedCustomer.id} />

            <Separator />

            <InsightsPanel customerId={selectedCustomer.id} />

            <Separator />

            <NotesPanel customerId={selectedCustomer.id} />

            {selectedCustomer.is_active ? (
              <>
                <Separator />
                <Button
                  variant="destructive"
                  className="w-full"
                  onClick={async () => {
                    await api.delete(`/customers/${selectedCustomer.id}`);
                    setSelectedCustomer(null);
                    fetchCustomers();
                  }}
                >
                  Deactivate Customer
                </Button>
              </>
            ) : (
              <>
                <Separator />
                <Button
                  variant="outline"
                  className="w-full"
                  onClick={async () => {
                    await api.post(`/customers/${selectedCustomer.id}/reactivate`);
                    const updated = { ...selectedCustomer, is_active: true };
                    setSelectedCustomer(updated);
                    fetchCustomers();
                  }}
                >
                  Reactivate Customer
                </Button>
              </>
            )}
          </div>
        )}
      </Sheet>

      {chatHistoryCustomer && (
        <CustomerChatHistorySheet
          customer={chatHistoryCustomer}
          onClose={() => setChatHistoryCustomer(null)}
        />
      )}

      {showMergeDialog && selectedCustomer && (
        <MergeDialog
          customer={selectedCustomer}
          onRefresh={() => {
            fetchCustomers();
            setLinkedRefreshKey((k) => k + 1);
          }}
          onClose={() => setShowMergeDialog(false)}
        />
      )}

      {showSuggestedMerges && (
        <SuggestedMergesDialog
          onClose={() => setShowSuggestedMerges(false)}
          onRefresh={() => {
            fetchCustomers();
            setLinkedRefreshKey((k) => k + 1);
          }}
        />
      )}
    </div>
  );
}
