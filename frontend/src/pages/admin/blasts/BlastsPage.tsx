import { useState, useEffect } from "react";
import { Megaphone } from "lucide-react";
import api from "../../../api/axios-instance";
import type { CustomerRef } from "../../../types/models";
import {
  Button, Input, Dialog, Skeleton,
  Table, TableHeader, TableBody, TableRow, TableHead, TableCell,
} from "../../../components/ui";
import type { Blast, BlastDetail } from "./types";
import { PLATFORMS, MESSAGE_TYPES, DISABLED_FOR_WHATSAPP, DISABLED_FOR_NON_WHATSAPP, statusBadge } from "./constants";
import { SendConfirmDialog } from "./SendConfirmDialog";
import { BlastDetailSheet } from "./BlastDetailSheet";

/**
 * Admin page for managing bulk message blasts.
 *
 * Allows creating, previewing, and sending broadcast messages to customer
 * segments via WhatsApp, Messenger, or Instagram. Displays a table of past
 * blasts with send analytics and per-recipient delivery status via a detail
 * sheet. Supports text messages, HSM templates, and media types.
 */
export default function BlastsPage() {
  const [tab, setTab] = useState<"drafts" | "history">("drafts");
  const [blasts, setBlasts] = useState<Blast[]>([]);
  const [loading, setLoading] = useState(false);
  const [composeOpen, setComposeOpen] = useState(false);

  // Compose state
  const [platform, setPlatform] = useState("");
  const [messageType, setMessageType] = useState("");
  const [messageBody, setMessageBody] = useState("");
  const [templateName, setTemplateName] = useState("");
  const [templateVars, setTemplateVars] = useState("");
  const [mediaUrl, setMediaUrl] = useState("");
  const [mediaId, setMediaId] = useState("");
  const [buttons, setButtons] = useState<{ type: string; title: string; url?: string; payload?: string }[]>([]);
  const [cards, setCards] = useState<{
    title: string; subtitle: string; image_url: string;
    buttons: { type: string; title: string; url?: string }[];
  }[]>([]);
  const [filterCriteria, setFilterCriteria] = useState("");
  const [composing, setComposing] = useState(false);

  // Detail state
  const [detail, setDetail] = useState<BlastDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);

  // Send confirmation
  const [sendTarget, setSendTarget] = useState<Blast | null>(null);

  // Media upload
  const [uploading, setUploading] = useState(false);

  // Recipient preview
  const [recipientCount, setRecipientCount] = useState<number | null>(null);
  const [pendingManualIds, setPendingManualIds] = useState<string[] | null>(null);

  // Customers for freeform
  const [customers, setCustomers] = useState<CustomerRef[]>([]);
  const [customersLoaded, setCustomersLoaded] = useState(false);
  const [customerSearch, setCustomerSearch] = useState("");
  const [selectedCustomers, setSelectedCustomers] = useState<CustomerRef[]>([]);

  async function fetchCustomers() {
    if (customersLoaded) return;
    try {
      const res = await api.get("/customers");
      setCustomers(res.data);
      setCustomersLoaded(true);
    } catch {
      // customer list is optional for manual selection
    }
  }

  useEffect(() => {
    if (composeOpen) {
      void fetchCustomers();
    }
  }, [composeOpen]);

  useEffect(() => {
    if (pendingManualIds && customers.length > 0) {
      setSelectedCustomers(customers.filter(c => pendingManualIds.includes(c.id)));
      setPendingManualIds(null);
    }
  }, [pendingManualIds, customers]);

  async function fetchBlasts() {
    setLoading(true);
    try {
      const status = tab === "drafts" ? "draft" : undefined;
      const params: Record<string, string | number> = { limit: 100 };
      if (status) params.status = status;
      if (tab === "history") {
        const res = await api.get("/blasts", { params: { limit: 100 } });
        setBlasts(res.data.filter((b: Blast) => b.status !== "draft"));
      } else {
        const res = await api.get("/blasts", { params });
        setBlasts(res.data);
      }
    } catch {
      // blasts table will remain at previous state
    }
    setLoading(false);
  }

  useEffect(() => { fetchBlasts(); }, [tab]);

  function openCompose(blast?: Blast) {
    setSelectedCustomers([]);
    if (blast) {
      setPlatform(blast.platform);
      setMessageType(blast.message_type);
      setMessageBody(blast.message_body || "");
      setTemplateName(blast.template_name || "");
      setTemplateVars(blast.template_variables ? JSON.stringify(blast.template_variables) : "");
      setMediaUrl(blast.media_url || "");
      setMediaId(blast.media_id || "");
      setButtons(blast.buttons || []);
      setCards(blast.cards || []);
      setFilterCriteria(blast.filter_criteria ? JSON.stringify(blast.filter_criteria) : "");
      setPendingManualIds(blast.manual_customer_ids ?? null);
      setRecipientCount(blast.recipient_count);
    } else {
      setPlatform("");
      setMessageType("");
      setMessageBody("");
      setTemplateName("");
      setTemplateVars("");
      setMediaUrl("");
      setMediaId("");
      setButtons([]);
      setCards([]);
      setFilterCriteria("");
      setRecipientCount(null);
    }
    setComposeOpen(true);
  }

  function getAvailableTypes() {
    let types = [...MESSAGE_TYPES];
    if (platform === "whatsapp") {
      types = types.filter(t => !(DISABLED_FOR_WHATSAPP as readonly string[]).includes(t));
    } else {
      types = types.filter(t => !(DISABLED_FOR_NON_WHATSAPP as readonly string[]).includes(t));
    }
    return types;
  }

  async function handleUpload(file: File) {
    setUploading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await api.post("/blasts/media", form);
      setMediaUrl(res.data.media_url);
      if (res.data.media_id) setMediaId(res.data.media_id);
    } catch (err) {
      console.warn("Media upload failed", err);
    }
    setUploading(false);
  }

  async function handleSave(draft: boolean) {
    if (!platform || !messageType) return;
    setComposing(true);
    try {
      let parsedFilter: Record<string, string> | null = null;
      try { parsedFilter = filterCriteria ? JSON.parse(filterCriteria) : null; } catch (e) { console.error("Failed to parse filterCriteria JSON", e); }
      let parsedVars: Record<string, string> | null = null;
      try { parsedVars = templateVars ? JSON.parse(templateVars) : null; } catch (e) { console.error("Failed to parse templateVars JSON", e); }

      const payload = {
        platform,
        message_type: messageType,
        message_body: messageBody || null,
        template_name: templateName || null,
        template_variables: parsedVars,
        media_url: mediaUrl || null,
        media_id: mediaId || null,
        buttons: buttons.length > 0 ? buttons : null,
        cards: cards.length > 0 ? cards : null,
        filter_criteria: parsedFilter,
        manual_customer_ids: selectedCustomers.map(c => c.id),
        draft,
      };

      await api.post("/blasts", payload);
      setComposeOpen(false);
      await fetchBlasts();
    } catch {
      // compose dialog remains open if save failed
    }
    setComposing(false);
  }

  async function confirmSend() {
    if (!sendTarget) return;
    try {
      await api.post(`/blasts/${sendTarget.id}/send`);
      setSendTarget(null);
      fetchBlasts();
    } catch {
      // send failure handled by toast elsewhere
    }
  }

  async function openDetail(blast: Blast) {
    setDetailLoading(true);
    try {
      const res = await api.get(`/blasts/${blast.id}`);
      setDetail(res.data);
    } catch {
      // detail sheet will remain closed
    }
    setDetailLoading(false);
  }

  function addButton() {
    setButtons([...buttons, { type: "quick_reply", title: "", payload: "" }]);
  }

  function addCard() {
    setCards([...cards, { title: "", subtitle: "", image_url: "", buttons: [] }]);
  }

  const filteredCustomers = customers.filter(c =>
    c.name.toLowerCase().includes(customerSearch.toLowerCase()) ||
    (c.email && c.email.toLowerCase().includes(customerSearch.toLowerCase()))
  );

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Blasts</h1>
        <div className="flex gap-2">
          <button
            className={`h-9 rounded-md border px-4 text-sm font-medium transition-colors ${tab === "drafts" ? "bg-primary text-primary-foreground border-primary" : "bg-background text-foreground border-border hover:bg-muted"}`}
            onClick={() => setTab("drafts")}
          >
            Drafts
          </button>
          <button
            className={`h-9 rounded-md border px-4 text-sm font-medium transition-colors ${tab === "history" ? "bg-primary text-primary-foreground border-primary" : "bg-background text-foreground border-border hover:bg-muted"}`}
            onClick={() => setTab("history")}
          >
            History
          </button>
          <Button size="lg" onClick={() => openCompose()}>New Blast</Button>
        </div>
      </div>

      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Date</TableHead>
            <TableHead>Platform</TableHead>
            <TableHead>Type</TableHead>
            <TableHead>Recipients</TableHead>
            {tab === "history" && (
              <>
                <TableHead>Sent</TableHead>
                <TableHead>Delivered</TableHead>
                <TableHead>Read</TableHead>
                <TableHead>Failed</TableHead>
                <TableHead>Skipped</TableHead>
                <TableHead>Status</TableHead>
              </>
            )}

          </TableRow>
        </TableHeader>
        <TableBody>
          {loading ? (
            Array.from({ length: 5 }).map((_, i) => (
              <TableRow key={i}>
                <TableCell colSpan={tab === "drafts" ? 4 : 10}>
                  <Skeleton className="h-10 w-full" />
                </TableCell>
              </TableRow>
            ))
          ) : blasts.length === 0 ? (
            <TableRow>
              <TableCell colSpan={tab === "drafts" ? 4 : 10} className="py-12 text-center">
                <div className="flex flex-col items-center gap-3 text-muted-foreground">
                  <Megaphone className="size-10 opacity-40" />
                  <div>
                    <p className="font-medium">No blasts yet</p>
                    <p className="text-sm">Create a blast to message your customers</p>
                  </div>
                </div>
              </TableCell>
            </TableRow>
          ) : (
          blasts.map((b) => (
            <TableRow key={b.id} className="cursor-pointer" onClick={() => b.status === "draft" ? openCompose(b) : openDetail(b)}>
              <TableCell>{new Date(b.created_at).toLocaleDateString()}</TableCell>
              <TableCell className="capitalize">{b.platform}</TableCell>
              <TableCell>{b.message_type}</TableCell>
              <TableCell>{b.recipient_count}</TableCell>
              {tab === "history" && (
                <>
                  <TableCell>{b.sent_count}</TableCell>
                  <TableCell>-</TableCell>
                  <TableCell>-</TableCell>
                  <TableCell>{b.failed_count}</TableCell>
                  <TableCell>{b.skipped_count}</TableCell>
                  <TableCell>{statusBadge(b.status)}</TableCell>
                </>
              )}
            </TableRow>
          ))
          )}
        </TableBody>
      </Table>

      {/* Compose Dialog */}
      <Dialog open={composeOpen} onClose={() => setComposeOpen(false)} className="sm:max-w-7xl !pt-8 !pr-14">
        <div className="flex gap-6 h-[85vh]">
          {/* LEFT COLUMN — message config */}
          <div className="flex-1 flex flex-col min-h-0">
            <div className="overflow-y-auto pr-2 space-y-4 flex-1 flex flex-col min-h-0">
            {/* Platform */}
            <div>
              <label className="block text-sm font-medium mb-1">Platform</label>
              <div className="flex gap-2">
                {PLATFORMS.map(p => (
                  <button
                    key={p}
                    onClick={() => { setPlatform(p); setMessageType(""); }}
                    className={`px-3 py-1.5 rounded-md text-sm border ${platform === p ? "bg-primary text-primary-foreground border-primary" : "bg-background text-foreground border-border"}`}
                  >
                    {p.charAt(0).toUpperCase() + p.slice(1)}
                  </button>
                ))}
              </div>
            </div>

            {/* Message Type */}
            {platform && (
              <div>
                <label className="block text-sm font-medium mb-1">Message Type</label>
                <div className="flex flex-wrap gap-2">
                  {getAvailableTypes().map(t => (
                    <button
                      key={t}
                      onClick={() => setMessageType(t)}
                      className={`px-3 py-1.5 rounded-md text-sm border ${messageType === t ? "bg-primary text-primary-foreground border-primary" : "bg-background text-foreground border-border"}`}
                    >
                      {t.replace("_", " ")}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Message body */}
            {(messageType === "text" || messageType === "interactive") && (
              <div className="flex flex-col flex-1 min-h-0">
                <label className="block text-sm font-medium mb-1">Message</label>
                <textarea
                  className="w-full flex-1 min-h-0 rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-500 resize-none"
                  value={messageBody}
                  onChange={(e) => setMessageBody(e.target.value)}
                />
              </div>
            )}

            {/* Template */}
            {(messageType === "template" || messageType === "template_media") && (
              <>
                <div>
                  <label className="block text-sm font-medium mb-1">Template Name</label>
                  <Input value={templateName} onChange={(e) => setTemplateName(e.target.value)} />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Variables (JSON)</label>
                  <textarea
                    className="w-full min-h-32 rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-500 resize-none"
                    value={templateVars}
                    onChange={(e) => setTemplateVars(e.target.value)}
                    placeholder='{"1": "John", "2": "2pm"}'
                  />
                </div>
              </>
            )}

            {/* Media upload */}
            {(messageType === "image" || messageType === "video" || messageType === "document" || messageType === "template_media") && (
              <div>
                <label className="block text-sm font-medium mb-1">Media</label>
                <input
                  type="file"
                  onChange={(e) => { if (e.target.files?.[0]) handleUpload(e.target.files[0]); }}
                  className="text-sm"
                />
                {uploading && <p className="text-xs text-gray-400 mt-1">Uploading...</p>}
                {mediaUrl && <p className="text-xs text-gray-500 mt-1 truncate">{mediaUrl}</p>}
                {messageType === "image" && (
                  <div>
                    <label className="block text-sm font-medium mb-1 mt-2">Caption</label>
                    <Input value={messageBody} onChange={(e) => setMessageBody(e.target.value)} />
                  </div>
                )}
              </div>
            )}

            {/* Interactive buttons */}
            {messageType === "interactive" && (
              <div>
                <label className="block text-sm font-medium mb-1">Buttons</label>
                {buttons.map((btn, i) => (
                  <div key={i} className="flex gap-2 mb-2">
                    <Input
                      placeholder="Label"
                      value={btn.title}
                      onChange={(e) => {
                        const b = [...buttons];
                        b[i] = { ...b[i], title: e.target.value };
                        setButtons(b);
                      }}
                    />
                    <select
                      className="h-10 rounded-md border border-gray-300 text-sm px-2"
                      value={btn.type}
                      onChange={(e) => {
                        const b = [...buttons];
                        b[i] = { ...b[i], type: e.target.value };
                        setButtons(b);
                      }}
                    >
                      <option value="quick_reply">Quick Reply</option>
                      <option value="url">URL</option>
                    </select>
                    <Input
                      placeholder={btn.type === "url" ? "URL" : "Payload"}
                      value={btn.type === "url" ? (btn.url || "") : (btn.payload || "")}
                      onChange={(e) => {
                        const b = [...buttons];
                        if (btn.type === "url") b[i] = { ...b[i], url: e.target.value };
                        else b[i] = { ...b[i], payload: e.target.value };
                        setButtons(b);
                      }}
                    />
                    <Button variant="ghost" size="sm" onClick={() => setButtons(buttons.filter((_, j) => j !== i))}>x</Button>
                  </div>
                ))}
                <Button variant="outline" onClick={addButton}>+ Add Button</Button>
              </div>
            )}

            {/* Carousel cards */}
            {messageType === "carousel" && (
              <div>
                <label className="block text-sm font-medium mb-1">Cards</label>
                {cards.map((card, i) => (
                  <div key={i} className="border rounded-md p-3 mb-2 space-y-2">
                    <Input
                      placeholder="Title"
                      value={card.title}
                      onChange={(e) => {
                        const c = [...cards];
                        c[i] = { ...c[i], title: e.target.value };
                        setCards(c);
                      }}
                    />
                    <Input
                      placeholder="Subtitle"
                      value={card.subtitle}
                      onChange={(e) => {
                        const c = [...cards];
                        c[i] = { ...c[i], subtitle: e.target.value };
                        setCards(c);
                      }}
                    />
                    <Input
                      placeholder="Image URL"
                      value={card.image_url}
                      onChange={(e) => {
                        const c = [...cards];
                        c[i] = { ...c[i], image_url: e.target.value };
                        setCards(c);
                      }}
                    />
                    <Button variant="ghost" size="sm" onClick={() => setCards(cards.filter((_, j) => j !== i))}>Remove Card</Button>
                  </div>
                ))}
                <Button variant="outline" onClick={addCard}>+ Add Card</Button>
              </div>
            )}
            </div>

            {/* Action buttons — pinned to bottom of left column */}
            <div className="flex gap-2 pt-4 border-t mt-4 shrink-0">
              <Button onClick={() => handleSave(true)} disabled={!platform || !messageType || composing}>
                Save as Draft
              </Button>
              <Button variant="outline" onClick={() => handleSave(false)} disabled={!platform || !messageType || composing}>
                Send Now
              </Button>
            </div>
          </div>

          {/* RIGHT COLUMN — recipients */}
          <div className="w-80 shrink-0 flex flex-col border-l pl-6 min-h-0">
            <h3 className="text-sm font-semibold mb-3">Recipients</h3>

            <div className="mb-3">
              <label className="block text-xs text-gray-500 mb-1">Filter Criteria (JSON)</label>
              <textarea
                className="w-full h-16 rounded-md border border-gray-300 px-3 py-2 text-xs focus:outline-none focus:ring-2 focus:ring-gray-500 resize-none"
                value={filterCriteria}
                onChange={(e) => setFilterCriteria(e.target.value)}
                placeholder='{"service_id": "...", "booked_after": "2026-01-01"}'
              />
            </div>

            <div className="flex-1 flex flex-col min-h-0">
              <div className="flex items-center justify-between mb-1">
                <label className="block text-xs text-gray-500">Manual Recipients</label>
                {selectedCustomers.length > 0 && (
                  <button
                    className="text-xs text-muted-foreground hover:text-foreground underline"
                    onClick={() => setSelectedCustomers([])}
                  >
                    Clear ({selectedCustomers.length})
                  </button>
                )}
              </div>
              <Input
                placeholder="Search customers..."
                value={customerSearch}
                onChange={(e) => setCustomerSearch(e.target.value)}
                className="mb-2 h-8 text-sm"
              />
              {/* Checkbox customer list */}
              <div className="border rounded-md flex-1 overflow-y-auto">
                {/* Select/Deselect All */}
                {(customerSearch ? filteredCustomers : customers).length > 0 && (
                  <label className="flex items-center gap-2 px-3 py-1.5 text-xs text-gray-500 border-b border-gray-100">
                    <input
                      type="checkbox"
                      checked={(customerSearch ? filteredCustomers : customers).every(c => selectedCustomers.find(s => s.id === c.id))}
                      onChange={() => {
                        const visible = customerSearch ? filteredCustomers : customers;
                        const allSelected = visible.every(c => selectedCustomers.find(s => s.id === c.id));
                        if (allSelected) {
                          setSelectedCustomers(selectedCustomers.filter(s => !visible.find(c => c.id === s.id)));
                        } else {
                          const existingIds = new Set(selectedCustomers.map(s => s.id));
                          const toAdd = visible.filter(c => !existingIds.has(c.id));
                          setSelectedCustomers([...selectedCustomers, ...toAdd]);
                        }
                      }}
                      className="h-4 w-4 rounded border-gray-300"
                    />
                    <span>Select / Deselect All</span>
                  </label>
                )}
                {customers.length === 0 ? (
                  <p className="text-xs text-gray-400 px-3 py-2">Loading customers...</p>
                ) : (customerSearch ? filteredCustomers : customers).length === 0 ? (
                  <p className="text-xs text-gray-400 px-3 py-2">No customers found</p>
                ) : (
                  (customerSearch ? filteredCustomers : customers).map(c => {
                    const checked = !!selectedCustomers.find(s => s.id === c.id);
                    return (
                      <label
                        key={c.id}
                        className="flex items-center gap-2 px-3 py-2 border-b last:border-0 cursor-pointer hover:bg-gray-50 transition-colors"
                      >
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => {
                            if (checked) {
                              setSelectedCustomers(selectedCustomers.filter(s => s.id !== c.id));
                            } else {
                              setSelectedCustomers([...selectedCustomers, c]);
                            }
                          }}
                          className="h-4 w-4 rounded border-gray-300"
                        />
                        <div className="min-w-0">
                          <p className="text-sm font-medium truncate">{c.name}</p>
                          {c.email && <p className="text-xs text-gray-400 truncate">{c.email}</p>}
                        </div>
                      </label>
                    );
                  })
                )}
              </div>
              <p className="text-xs text-gray-400 mt-1">
                {selectedCustomers.length > 0 ? `${selectedCustomers.length} selected` : "Select recipients below"}
                {recipientCount !== null ? ` • ${recipientCount} total` : ""}
              </p>
            </div>
          </div>
        </div>
      </Dialog>

      <BlastDetailSheet
        detail={detail}
        detailLoading={detailLoading}
        customers={customers}
        onClose={() => setDetail(null)}
      />

      <SendConfirmDialog
        sendTarget={sendTarget}
        onClose={() => setSendTarget(null)}
        onConfirm={confirmSend}
      />
    </div>
  );
}
