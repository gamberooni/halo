import { useState, useEffect, useMemo, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import Fuse from "fuse.js";
import api from "../../../api/axios-instance";
import {
  Button, Input, Badge, Sheet,
  Table, TableHeader, TableBody, TableRow, TableHead, TableCell,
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

interface InsightCategory {
  key: string;
  icon: string;
  label: string;
}

const INSIGHT_CATEGORIES: InsightCategory[] = [
  { key: "visit_frequency", icon: "📅", label: "Visit frequency" },
  { key: "preferred_services", icon: "💆", label: "Preferred services" },
  { key: "preferred_employee", icon: "👤", label: "Preferred employee" },
  { key: "preferred_time_slots", icon: "🕐", label: "Preferred time" },
  { key: "cancellation_rate", icon: "❌", label: "Cancellation rate" },
  { key: "pain_points", icon: "⚠️", label: "Pain points" },
  { key: "booking_lead_time", icon: "📋", label: "Booking lead time" },
  { key: "no_show_count", icon: "🚫", label: "No-show count" },
  { key: "lifetime_value", icon: "💰", label: "Lifetime value" },
];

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
        <Button variant="ghost" onClick={handleRefresh} disabled={refreshing} className="text-xs h-7 px-2">
          {refreshing ? "Refreshing..." : "↻ Refresh"}
        </Button>
      </div>
      {loading ? (
        <p className="text-xs text-gray-400">Loading insights...</p>
      ) : insights === null ? (
        <div className="space-y-2">
          <p className="text-xs text-gray-400">No insights yet.</p>
          <Button variant="outline" onClick={handleRefresh} disabled={refreshing} className="text-xs h-7">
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
    if (!confirm("Delete this note?")) return;
    await api.delete(`/customers/${customerId}/notes/${noteId}`);
    loadNotes();
  }

  return (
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
                  <Button onClick={() => handleSaveEdit(note.id)} className="text-xs h-7 px-3">Save</Button>
                  <Button variant="ghost" onClick={() => setEditingId(null)} className="text-xs h-7 px-3">Cancel</Button>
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
                    <Button variant="ghost" className="text-xs h-6 px-2" onClick={() => { setEditingId(note.id); setEditContent(note.content); }}>✏️</Button>
                    <Button variant="ghost" className="text-xs h-6 px-2" onClick={() => handleDelete(note.id)}>🗑️</Button>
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
              <Button onClick={handleAdd} className="text-xs h-7 px-3">Save</Button>
              <Button variant="ghost" onClick={() => { setAddingNote(false); setNewContent(""); }} className="text-xs h-7 px-3">Cancel</Button>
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
            className="text-xs h-7 px-2"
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

export default function CustomersPage() {
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedCustomer, setSelectedCustomer] = useState<Customer | null>(null);
  const navigate = useNavigate();

  const fuse = useMemo(
    () => new Fuse(customers, { keys: ["name", "email", "phone"], threshold: 0.3 }),
    [customers],
  );
  const displayedCustomers = searchQuery ? fuse.search(searchQuery).map((r) => r.item) : customers;

  async function fetchCustomers() {
    const res = await api.get("/customers", { params: { include_inactive: true } });
    setCustomers(res.data);
  }

  useEffect(() => { fetchCustomers(); }, []);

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
      {displayedCustomers.length === 0 ? (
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
            {displayedCustomers.map((cust) => (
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
                    <Button variant="ghost" onClick={() => navigate(`/admin/chat-history?customer_id=${cust.id}`)}>History</Button>
                    <Button variant="ghost" onClick={(e) => toggleActive(cust, e)}>{cust.is_active ? "Deactivate" : "Reactivate"}</Button>
                  </div>
                </TableCell>
              </TableRow>
            ))}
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
            {/* Customer header */}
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

            {/* Preferred Channel */}
            <PreferredChannelSection
              customer={selectedCustomer}
              onCustomerUpdate={(updated) => {
                setSelectedCustomer(updated);
              }}
            />

            <hr className="border-gray-200" />

            {/* AI Insights */}
            <InsightsPanel customerId={selectedCustomer.id} />

            <hr className="border-gray-200" />

            {/* Staff Notes */}
            <NotesPanel customerId={selectedCustomer.id} />
          </div>
        )}
      </Sheet>
    </div>
  );
}
