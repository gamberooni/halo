import { useState, useEffect, useRef, type FormEvent } from "react";
import api from "../../../api/axios-instance";
import { Button, Badge, Dialog, DialogContent, DialogHeader, DialogTitle, Skeleton, AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from "../../../components/ui";
import type { Message, OutletRef } from "../../../types/models";
import { WS_RECONNECT_DELAY_MS } from "../../../lib/constants";

interface ReplySnippet { id: string; title: string; category: string; content: string; }

interface ConversationDetails {
  id: string;
  outlet_id: string | null;
  outlet_name: string | null;
  customer_name: string | null;
  status: string;
}

export default function TakeoverPanel({
  conversationId,
  isAdmin = false,
  outlets = [],
  outletId,
  onClose,
}: {
  conversationId: string;
  isAdmin?: boolean;
  outlets?: OutletRef[];
  outletId?: string;
  onClose: () => void;
}) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [messagesLoading, setMessagesLoading] = useState(true);
  const [reply, setReply] = useState("");
  const [snippetsOpen, setSnippetsOpen] = useState(false);
  const [snippets, setSnippets] = useState<ReplySnippet[]>([]);
  const [conv, setConv] = useState<ConversationDetails | null>(null);
  const [rerouteLoading, setRerouteLoading] = useState(false);
  const [confirmState, setConfirmState] = useState<{ open: boolean; message: string; onConfirm: () => void }>({ open: false, message: "", onConfirm: () => {} });
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => { mountedRef.current = false; };
  }, []);

  async function fetchMessages() {
    try {
      const res = await api.get(`/chat/conversations/${conversationId}/messages`);
      if (mountedRef.current) setMessages(res.data);
    } finally {
      if (mountedRef.current) setMessagesLoading(false);
    }
  }

  async function fetchConvDetails() {
    try {
      if (outletId) {
        const res = await api.get(`/outlets/${outletId}/conversations`);
        const found = (res.data as ConversationDetails[]).find((c) => c.id === conversationId);
        if (found && mountedRef.current) setConv(found);
      } else {
        const res = await api.get("/chat/conversations");
        const found = (res.data as ConversationDetails[]).find((c) => c.id === conversationId);
        if (found && mountedRef.current) setConv(found);
      }
    } catch (err) {
      if (mountedRef.current) console.warn("Failed to fetch conversation details", err);
    }
  }

  async function fetchSnippets() {
    try {
      const res = await api.get<ReplySnippet[]>("/admin/templates/snippets", {
        params: { is_active: true },
      });
      if (mountedRef.current) setSnippets(res.data);
    } catch (err) {
      if (mountedRef.current) console.warn("Failed to fetch reply snippets", err);
    }
  }

  useEffect(() => {
    fetchMessages();
    fetchSnippets();
    fetchConvDetails();
    const t = setInterval(fetchMessages, WS_RECONNECT_DELAY_MS);
    return () => clearInterval(t);
  }, [conversationId]);

  async function handleSend(e: FormEvent) {
    e.preventDefault();
    if (!reply.trim()) return;
    await api.post("/chat/staff-message", { conversation_id: conversationId, content: reply });
    setReply("");
    fetchMessages();
  }

  async function handleReturnToAgent() {
    await api.post(`/chat/conversations/${conversationId}/return-to-agent`);
    onClose();
  }

  async function handleResolve() {
    setConfirmState({
      open: true,
      message: "Mark this conversation as resolved? The customer's session will be closed.",
      onConfirm: async () => {
        await api.post(`/chat/conversations/${conversationId}/resolve`);
        onClose();
      },
    });
  }

  async function handleReroute(newOutletId: string | null) {
    setRerouteLoading(true);
    try {
      await api.patch(`/chat/conversations/${conversationId}/outlet`, {
        outlet_id: newOutletId,
      });
      await fetchConvDetails();
    } finally {
      setRerouteLoading(false);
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
    <div className="flex gap-4 h-[calc(100vh-12rem)]">
      <div className="flex-1 flex flex-col">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-3">
            <h2 className="text-lg font-semibold">Conversation</h2>
            {conv && (
              <div className="flex items-center gap-2">
                {conv.outlet_name ? (
                  <span className="text-xs text-gray-500 bg-gray-100 px-2 py-0.5 rounded-full">
                    📍 {conv.outlet_name}
                  </span>
                ) : (
                  <span className="text-xs text-amber-600 bg-amber-50 border border-amber-200 px-2 py-0.5 rounded-full">
                    Unassigned
                  </span>
                )}
                {isAdmin && outlets.length > 0 && (
                  <select
                    disabled={rerouteLoading}
                    value={conv.outlet_id ?? ""}
                    onChange={(e) => handleReroute(e.target.value || null)}
                    className="text-xs border border-gray-300 rounded px-2 py-0.5 focus:outline-none focus:ring-1 focus:ring-gray-400"
                    title="Reassign to outlet"
                  >
                    <option value="">Unassigned</option>
                    {outlets.map((o) => (
                      <option key={o.id} value={o.id}>{o.name}</option>
                    ))}
                  </select>
                )}
              </div>
            )}
          </div>
          <Button variant="outline" onClick={onClose}>Back to Queue</Button>
        </div>
        <div className="flex-1 overflow-y-auto space-y-3 bg-gray-50 rounded-lg p-4">
          {messagesLoading ? (
            <>
              <Skeleton className="h-16 w-3/4" />
              <Skeleton className="h-12 w-2/3 ml-auto" />
              <Skeleton className="h-20 w-3/4" />
              <Skeleton className="h-12 w-1/2" />
            </>
          ) : messages.map((m) => (
            <div key={m.id} className={`p-3 rounded-lg text-sm ${roleStyle(m.role)}`}>
              <p className="text-xs font-medium text-gray-500 mb-1">{m.role}</p>
              <p>{m.content}</p>
            </div>
          ))}
        </div>
      </div>
      <div className="w-80 flex flex-col">
        <h2 className="text-lg font-semibold mb-3">Reply</h2>
        <form onSubmit={handleSend} className="flex-1 flex flex-col gap-3">
          <textarea
            className="flex-1 rounded-md border border-gray-300 p-3 text-sm resize-none"
            placeholder="Type your reply..."
            value={reply}
            onChange={(e) => setReply(e.target.value)}
          />
          <div className="flex gap-2">
            <Button type="submit" className="flex-1">Send Reply</Button>
            <Button type="button" variant="outline" onClick={() => setSnippetsOpen(true)}>
              Snippets
            </Button>
          </div>
        </form>
        <Button variant="outline" className="mt-3" onClick={handleReturnToAgent}>
          Return to Agent
        </Button>
        <Button variant="destructive" className="mt-2" onClick={handleResolve}>
          Mark Resolved
        </Button>
      </div>

      <Dialog open={snippetsOpen} onOpenChange={setSnippetsOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Reply Snippets</DialogTitle>
          </DialogHeader>
          {snippets.length === 0 ? (
            <p className="text-sm text-gray-400 text-center py-4">No snippets available.</p>
          ) : (
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {snippets.map((s) => (
                <button
                  key={s.id}
                  type="button"
                  className="w-full text-left p-3 rounded-md border border-gray-200 hover:bg-gray-50 transition-colors"
                  onClick={() => { setReply(s.content); setSnippetsOpen(false); }}
                >
                  <div className="flex items-center gap-2 mb-1">
                    <span className="font-medium text-sm">{s.title}</span>
                    <Badge variant="secondary">{s.category}</Badge>
                  </div>
                  <p className="text-xs text-gray-500 truncate">{s.content}</p>
                </button>
              ))}
            </div>
          )}
        </DialogContent>
      </Dialog>

      <AlertDialog open={confirmState.open} onOpenChange={(v) => !v && setConfirmState((s) => ({ ...s, open: false }))}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Resolve Conversation</AlertDialogTitle>
            <AlertDialogDescription>{confirmState.message}</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={() => { confirmState.onConfirm(); setConfirmState((s) => ({ ...s, open: false })); }}>
              Resolve
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
