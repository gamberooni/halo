import { useState, useEffect, useMemo } from "react";
import Fuse from "fuse.js";
import api from "../../../api/axios-instance";
import { Badge, Input, Sheet, Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "../../../components/ui";

interface Conversation {
  id: string;
  customer_id: string;
  customer_name: string | null;
  customer_email: string | null;
  customer_phone: string | null;
  platform: string;
  status: string;
  created_at: string;
  updated_at: string;
}

interface Message {
  id: string;
  role: string;
  content: string;
  created_at: string;
}

const STATUS_TABS = ["all", "active", "pending_human", "human_active", "resolved"] as const;
type StatusTab = (typeof STATUS_TABS)[number];

export default function ChatHistoryPage() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [selectedConv, setSelectedConv] = useState<Conversation | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [statusTab, setStatusTab] = useState<StatusTab>("all");

  useEffect(() => {
    api.get("/chat/conversations")
      .then((r) => setConversations(Array.isArray(r.data) ? r.data : []))
      .catch(() => {});
  }, []);

  const fuse = useMemo(
    () =>
      new Fuse(conversations, {
        keys: ["customer_name", "customer_email", "customer_phone"],
        threshold: 0.3,
      }),
    [conversations],
  );

  const displayedConversations = useMemo(() => {
    let list = conversations;
    if (statusTab !== "all") {
      list = list.filter((c) => c.status === statusTab);
    }
    if (searchQuery) {
      const fuseInput = statusTab !== "all" ? list : conversations;
      const fuseInstance = statusTab !== "all"
        ? new Fuse(fuseInput, { keys: ["customer_name", "customer_email", "customer_phone"], threshold: 0.3 })
        : fuse;
      list = fuseInstance.search(searchQuery).map((r) => r.item);
    }
    return list;
  }, [conversations, searchQuery, statusTab, fuse]);

  async function openMessages(conv: Conversation) {
    setSelectedConv(conv);
    const res = await api.get(`/chat/conversations/${conv.id}/messages`);
    setMessages(res.data);
  }

  const statusVariant = (s: string) => {
    switch (s) {
      case "active": return "success";
      case "pending_human": return "warning";
      case "human_active": return "secondary";
      case "resolved": return "default";
      default: return "default";
    }
  };

  const tabLabel = (tab: StatusTab) => {
    switch (tab) {
      case "all": return "All";
      case "active": return "Active";
      case "pending_human": return "Pending";
      case "human_active": return "In Progress";
      case "resolved": return "Resolved";
    }
  };

  return (
    <div>
      <h1 className="text-2xl font-bold mb-4">Chat History</h1>
      <div className="mb-3">
        <Input
          placeholder="Search by name, email, or phone..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
        />
      </div>
      <div className="flex gap-1 mb-4">
        {STATUS_TABS.map((tab) => (
          <button
            key={tab}
            onClick={() => setStatusTab(tab)}
            className={`px-3 py-1.5 text-sm font-medium rounded-md transition-colors ${
              statusTab === tab
                ? "bg-gray-900 text-white"
                : "bg-white text-gray-700 border border-gray-300 hover:bg-gray-50"
            }`}
          >
            {tabLabel(tab)}
          </button>
        ))}
      </div>
      {displayedConversations.length === 0 ? (
        <p className="text-sm text-gray-500">No conversations found.</p>
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Customer</TableHead>
              <TableHead>Platform</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Last Updated</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {displayedConversations.map((c) => (
              <TableRow key={c.id} onClick={() => openMessages(c)}>
                <TableCell>
                  <div>
                    <span className="font-medium">{c.customer_name ?? c.customer_id.slice(0, 8) + "…"}</span>
                    {c.customer_email && (
                      <p className="text-xs text-gray-500">{c.customer_email}</p>
                    )}
                  </div>
                </TableCell>
                <TableCell>{c.platform}</TableCell>
                <TableCell><Badge variant={statusVariant(c.status)}>{c.status.replace("_", " ")}</Badge></TableCell>
                <TableCell>{new Date(c.updated_at).toLocaleString()}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
      <Sheet open={!!selectedConv} onClose={() => setSelectedConv(null)} title={selectedConv?.customer_name ? `Chat — ${selectedConv.customer_name}` : "Conversation"}>
        <div className="space-y-3 max-h-[calc(100vh-8rem)] overflow-y-auto">
          {messages.length === 0 && <p className="text-sm text-gray-400 text-center mt-4">No messages.</p>}
          {messages.map((m) => (
            <div key={m.id} className={`p-3 rounded-lg text-sm ${m.role === "customer" ? "bg-blue-50 ml-8" : m.role === "staff" ? "bg-purple-50 mr-8" : "bg-gray-50 mr-8"}`}>
              <p className="text-xs font-medium text-gray-500 mb-1 capitalize">{m.role}</p>
              <p>{m.content}</p>
              <p className="text-xs text-gray-400 mt-1">{new Date(m.created_at).toLocaleTimeString()}</p>
            </div>
          ))}
        </div>
      </Sheet>
    </div>
  );
}
