import { useState, useEffect } from "react";
import { Megaphone } from "lucide-react";
import api from "../../../api/axios-instance";
import {
  Button, Input, Badge, Dialog, Sheet, Skeleton,
  Table, TableHeader, TableBody, TableRow, TableHead, TableCell,
} from "../../../components/ui";

interface Blast {
  id: string;
  platform: string;
  message_type: string;
  message_body: string | null;
  template_name: string | null;
  template_variables: Record<string, string> | null;
  media_url: string | null;
  media_id: string | null;
  buttons: { type: string; title: string; url?: string; payload?: string }[] | null;
  cards: {
    title: string; subtitle: string; image_url: string;
    buttons: { type: string; title: string; url?: string }[];
  }[] | null;
  filter_criteria: Record<string, string> | null;
  status: string;
  recipient_count: number;
  sent_count: number;
  failed_count: number;
  skipped_count: number;
  created_by: string | null;
  created_at: string;
  updated_at: string;
}

interface BlastRecipient {
  id: string;
  blast_id: string;
  customer_id: string | null;
  platform_conversation_id: string | null;
  source: string;
  status: string;
  error: string | null;
  sent_at: string | null;
  meta_message_id: string | null;
  delivery_status: string | null;
  delivered_at: string | null;
  read_at: string | null;
  created_at: string;
}

interface BlastDetail {
  blast: Blast;
  recipients: BlastRecipient[];
  analytics_summary: {
    sent_count: number;
    delivered_count: number;
    read_count: number;
    failed_count: number;
    skipped_count: number;
    delivered_pct: number;
    read_pct: number;
  };
}

interface Customer {
  id: string;
  name: string;
  email: string;
  phone: string | null;
}

const PLATFORMS = ["whatsapp", "messenger", "instagram"] as const;
const MESSAGE_TYPES = ["text", "template", "image", "video", "document", "template_media", "interactive", "carousel"] as const;
const DISABLED_FOR_WHATSAPP = ["text", "carousel"];
const DISABLED_FOR_NON_WHATSAPP = ["template_media"];

function statusBadge(status: string) {
  const map: Record<string, "default" | "success" | "warning" | "destructive" | "secondary"> = {
    draft: "secondary",
    pending: "warning",
    sending: "warning",
    complete: "success",
    failed: "destructive",
  };
  return <Badge variant={map[status] || "default"}>{status}</Badge>;
}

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

  // Customers for freeform
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [customerSearch, setCustomerSearch] = useState("");
  const [selectedCustomers, setSelectedCustomers] = useState<Customer[]>([]);

  useEffect(() => { fetchCustomers(); }, []);

  async function fetchCustomers() {
    try {
      const res = await api.get("/customers");
      setCustomers(res.data);
    } catch (err) {
      console.warn("Failed to fetch customers for blasts", err);
    }
  }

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
    } catch (err) {
      console.warn("Failed to fetch blasts", err);
    }
    setLoading(false);
  }

  useEffect(() => { fetchBlasts(); }, [tab]);

  function openCompose(blast?: Blast) {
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
      setSelectedCustomers([]);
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
      setSelectedCustomers([]);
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
      try { parsedFilter = filterCriteria ? JSON.parse(filterCriteria) : null; } catch { /* */ }
      let parsedVars: Record<string, string> | null = null;
      try { parsedVars = templateVars ? JSON.parse(templateVars) : null; } catch { /* */ }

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
      fetchBlasts();
    } catch (err) {
      console.warn("Failed to save blast", err);
    }
    setComposing(false);
  }

  async function handleSendDraft(blast: Blast) {
    setSendTarget(blast);
  }

  async function confirmSend() {
    if (!sendTarget) return;
    try {
      await api.post(`/blasts/${sendTarget.id}/send`);
      setSendTarget(null);
      fetchBlasts();
    } catch (err) {
      console.warn("Failed to send blast", err);
    }
  }

  async function openDetail(blast: Blast) {
    setDetailLoading(true);
    try {
      const res = await api.get(`/blasts/${blast.id}`);
      setDetail(res.data);
    } catch (err) {
      console.warn("Failed to fetch blast detail", err);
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
            <TableHead>Actions</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {loading ? (
            Array.from({ length: 5 }).map((_, i) => (
              <TableRow key={i}>
                <TableCell colSpan={tab === "drafts" ? 5 : 11}>
                  <Skeleton className="h-10 w-full" />
                </TableCell>
              </TableRow>
            ))
          ) : blasts.length === 0 ? (
            <TableRow>
              <TableCell colSpan={tab === "drafts" ? 5 : 11} className="py-12 text-center">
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
            <TableRow key={b.id} className="cursor-pointer" onClick={() => openDetail(b)}>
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
              <TableCell>
                <div className="flex gap-1" onClick={(e) => e.stopPropagation()}>
                  {b.status === "draft" && (
                    <>
                      <Button variant="ghost" size="sm" onClick={() => openCompose(b)}>Edit</Button>
                      <Button variant="outline" size="sm" onClick={() => handleSendDraft(b)}>Send</Button>
                    </>
                  )}
                </div>
              </TableCell>
            </TableRow>
          ))
          )}
        </TableBody>
      </Table>

      {/* Compose Dialog */}
      <Dialog open={composeOpen} onClose={() => setComposeOpen(false)} title="Compose Blast">
        <div className="space-y-4 max-h-[70vh] overflow-y-auto">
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
            <div>
              <label className="block text-sm font-medium mb-1">Message</label>
              <textarea
                className="w-full h-24 rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-500"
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
                  className="w-full h-16 rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-500"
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

          {/* Recipient Builder */}
          <div className="border-t pt-4">
            <h3 className="text-sm font-semibold mb-2">Recipients</h3>

            {/* Filter */}
            <div className="mb-3">
              <label className="block text-xs text-gray-500 mb-1">Filter Criteria (JSON)</label>
              <textarea
                className="w-full h-16 rounded-md border border-gray-300 px-3 py-2 text-xs focus:outline-none focus:ring-2 focus:ring-gray-500"
                value={filterCriteria}
                onChange={(e) => setFilterCriteria(e.target.value)}
                placeholder='{"service_id": "...", "booked_after": "2026-01-01"}'
              />
            </div>

            {/* Freeform */}
            <div>
              <label className="block text-xs text-gray-500 mb-1">Manual Recipients</label>
              <div className="flex gap-2 mb-2">
                <Input
                  placeholder="Search customers..."
                  value={customerSearch}
                  onChange={(e) => setCustomerSearch(e.target.value)}
                />
              </div>
              {customerSearch && (
                <div className="border rounded-md max-h-32 overflow-y-auto mb-2">
                  {filteredCustomers.slice(0, 20).map(c => (
                    <button
                      key={c.id}
                      className="w-full text-left px-3 py-1.5 text-sm hover:bg-gray-50 border-b last:border-0"
                      onClick={() => {
                        if (!selectedCustomers.find(s => s.id === c.id)) {
                          setSelectedCustomers([...selectedCustomers, c]);
                        }
                        setCustomerSearch("");
                      }}
                    >
                      {c.name} ({c.email})
                    </button>
                  ))}
                </div>
              )}
              {selectedCustomers.length > 0 && (
                <div className="space-y-1">
                  {selectedCustomers.map(c => (
                    <div key={c.id} className="flex items-center justify-between text-sm bg-gray-50 rounded px-2 py-1">
                      <span>{c.name}</span>
                      <button
                        onClick={() => setSelectedCustomers(selectedCustomers.filter(s => s.id !== c.id))}
                        className="text-gray-400 hover:text-red-500"
                      >
                        x
                      </button>
                    </div>
                  ))}
                </div>
              )}
              <p className="text-xs text-gray-400 mt-1">
                {recipientCount !== null ? `${recipientCount} recipients` : ""}
                {selectedCustomers.length > 0 ? ` (${selectedCustomers.length} manual)` : ""}
              </p>
            </div>
          </div>

          <div className="flex gap-2 pt-2">
            <Button onClick={() => handleSave(true)} disabled={!platform || !messageType || composing}>
              Save as Draft
            </Button>
            <Button variant="outline" onClick={() => handleSave(false)} disabled={!platform || !messageType || composing}>
              Send Now
            </Button>
          </div>
        </div>
      </Dialog>

      {/* Send confirmation dialog */}
      <Dialog open={!!sendTarget} onClose={() => setSendTarget(null)} title="Send Blast">
        {sendTarget && (
          <div className="space-y-4">
            <p className="text-sm">
              Send to <strong>{sendTarget.recipient_count}</strong> recipients on{" "}
              <strong className="capitalize">{sendTarget.platform}</strong>?
            </p>
            <p className="text-xs text-gray-500">
              Type: {sendTarget.message_type}
            </p>
            <div className="flex justify-end gap-2">
              <Button variant="outline" onClick={() => setSendTarget(null)}>Cancel</Button>
              <Button onClick={confirmSend}>Confirm</Button>
            </div>
          </div>
        )}
      </Dialog>

      {/* Blast detail Sheet */}
      <Sheet
        open={!!detail}
        onClose={() => setDetail(null)}
        title="Blast Detail"
      >
        {detailLoading && <p className="text-sm text-gray-400">Loading...</p>}
        {detail && (
          <div className="space-y-4">
            {/* Analytics Summary */}
            <div className="bg-muted rounded-md p-3 grid grid-cols-5 gap-2 text-center text-sm">
              <div>
                <div className="font-bold">{detail.analytics_summary.sent_count}</div>
                <div className="text-xs text-muted-foreground">Sent</div>
              </div>
              <div>
                <div className="font-bold">{detail.analytics_summary.delivered_count} ({detail.analytics_summary.delivered_pct}%)</div>
                <div className="text-xs text-muted-foreground">Delivered</div>
              </div>
              <div>
                <div className="font-bold">{detail.analytics_summary.read_count} ({detail.analytics_summary.read_pct}%)</div>
                <div className="text-xs text-muted-foreground">Read</div>
              </div>
              <div>
                <div className="font-bold text-destructive">{detail.analytics_summary.failed_count}</div>
                <div className="text-xs text-muted-foreground">Failed</div>
              </div>
              <div>
                <div className="font-bold text-warning">{detail.analytics_summary.skipped_count}</div>
                <div className="text-xs text-muted-foreground">Skipped</div>
              </div>
            </div>

            {/* Recipient Table */}
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Customer</TableHead>
                  <TableHead>Source</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Delivery</TableHead>
                  <TableHead>Read</TableHead>
                  <TableHead>Error</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {detail.recipients.map((r) => {
                  const cust = r.customer_id ? customers.find((c) => c.id === r.customer_id) : null;
                  return (
                  <TableRow key={r.id}>
                    <TableCell>
                      {cust ? (
                        <div>
                          <div className="text-sm font-medium">{cust.name}</div>
                          <div className="text-xs text-muted-foreground">{cust.phone || cust.email}</div>
                        </div>
                      ) : (
                        <span className="text-xs text-muted-foreground">{r.customer_id || "-"}</span>
                      )}
                    </TableCell>
                    <TableCell>{r.source}</TableCell>
                    <TableCell>
                      <Badge variant={
                        r.status === "sent" ? "success" :
                        r.status === "failed" ? "destructive" :
                        r.status === "skipped" ? "warning" : "default"
                      }>
                        {r.status}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-xs">
                      {r.delivery_status || "-"}
                    </TableCell>
                    <TableCell className="text-xs">
                      {r.read_at ? new Date(r.read_at).toLocaleString() : "-"}
                    </TableCell>
                    <TableCell className="text-xs text-destructive max-w-[120px] truncate">
                      {r.error || "-"}
                    </TableCell>
                  </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          </div>
        )}
      </Sheet>
    </div>
  );
}
