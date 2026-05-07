import { toast } from "sonner";
import { useState, useEffect, useMemo, useCallback } from "react";
import Fuse from "fuse.js";
import { UserCircle } from "lucide-react";
import api from "../../../api/axios-instance";
import {
  Button, Input, Badge, Sheet, Skeleton,
  Table, TableHeader, TableBody, TableRow, TableHead, TableCell,
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent,
  AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from "../../../components/ui";

interface Customer {
  id: string;
  name: string;
  email: string;
  phone: string | null;
  is_active: boolean;
  preferred_channel: string | null;
  preferred_channel_manual: boolean;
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

export default function CustomersPage({ outletId }: { outletId?: string } = {}) {
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedCustomer, setSelectedCustomer] = useState<Customer | null>(null);
  const [chatHistoryCustomer, setChatHistoryCustomer] = useState<Customer | null>(null);

  const fuse = useMemo(
    () => new Fuse(customers, { keys: ["name", "email", "phone"], threshold: 0.3 }),
    [customers],
  );
  const displayedCustomers = searchQuery ? fuse.search(searchQuery).map((r) => r.item) : customers;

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

  async function toggleActive(cust: Customer, e: React.MouseEvent) {
    e.stopPropagation();
    if (cust.is_active) {
      await api.delete(`/customers/${cust.id}`);
    } else {
      await api.post(`/customers/${cust.id}/reactivate`);
    }
    fetchCustomers();
  }

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Customers</h1>
      <div className="mb-4">
        <Input
          placeholder="Search by name, email, or phone..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
        />
      </div>
      {displayedCustomers.length === 0 && !isLoading ? (
        <p className="text-sm text-gray-500">No customers found.</p>
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Name</TableHead>
              <TableHead>Email</TableHead>
              <TableHead>Phone</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              Array.from({ length: 5 }).map((_, i) => (
                <TableRow key={i}>
                  <TableCell colSpan={5}>
                    <Skeleton className="h-10 w-full" />
                  </TableCell>
                </TableRow>
              ))
            ) : displayedCustomers.length === 0 ? (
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
            displayedCustomers.map((cust) => (
              <TableRow key={cust.id} onClick={() => setSelectedCustomer(cust)}>
                <TableCell className="font-medium">{cust.name}</TableCell>
                <TableCell>{cust.email}</TableCell>
                <TableCell>{cust.phone || "-"}</TableCell>
                <TableCell>
                  <Badge variant={cust.is_active ? "success" : "destructive"}>
                    {cust.is_active ? "Active" : "Inactive"}
                  </Badge>
                </TableCell>
                <TableCell>
                  <div className="flex gap-2" onClick={(e) => e.stopPropagation()}>
                    <Button variant="ghost" size="sm" onClick={() => setChatHistoryCustomer(cust)}>History</Button>
                  </div>
                </TableCell>
              </TableRow>
            ))
            )}
          </TableBody>
        </Table>
      )}

      <Sheet
        open={!!selectedCustomer}
        onClose={() => setSelectedCustomer(null)}
        title={selectedCustomer?.name ?? "Customer Details"}
      >
        {selectedCustomer && (
          <div className="space-y-6">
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
            </div>

            <hr className="border-gray-200" />

            <PreferredChannelSection
              customer={selectedCustomer}
              onCustomerUpdate={(updated) => {
                setSelectedCustomer(updated);
              }}
            />

            <hr className="border-gray-200" />

            <OptOutSection customerId={selectedCustomer.id} />

            <hr className="border-gray-200" />

            <InsightsPanel customerId={selectedCustomer.id} />

            <hr className="border-gray-200" />

            <NotesPanel customerId={selectedCustomer.id} />

            {selectedCustomer.is_active ? (
              <>
                <hr className="border-gray-200" />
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
                <hr className="border-gray-200" />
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
    </div>
  );
}
