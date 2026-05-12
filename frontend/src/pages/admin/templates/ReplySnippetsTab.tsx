import { toast } from "sonner";
import { useState, useEffect, useRef, type FormEvent } from "react";
import { FileText } from "lucide-react";
import api from "../../../api/axios-instance";
import {
  Button,
  Input,
  Badge,
  Dialog,
  Sheet,
  Skeleton,
  Table,
  TableHeader,
  TableBody,
  TableRow,
  TableHead,
  TableCell,
} from "../../../components/ui";

// ─── Types ────────────────────────────────────────────────────────────────────

export interface ReplySnippet {
  id: string;
  title: string;
  category: string;
  content: string;
  locale: string;
  is_active: boolean;
  created_by: string | null;
  created_at: string | null;
  updated_at: string | null;
}

interface SnippetVariable {
  name: string;
  description: string;
}

// ─── Component ────────────────────────────────────────────────────────────────

export function ReplySnippetsTab() {
  const [snippets, setSnippets] = useState<ReplySnippet[]>([]);
  const [variables, setVariables] = useState<SnippetVariable[]>([]);
  const [showInactive, setShowInactive] = useState(false);
  const [categoryFilter, setCategoryFilter] = useState("");
  const [sheetOpen, setSheetOpen] = useState(false);
  const [editSnippet, setEditSnippet] = useState<ReplySnippet | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // form fields
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("");
  const [content, setContent] = useState("");
  const [locale, setLocale] = useState("en");
  const [saving, setSaving] = useState(false);

  // delete confirm
  const [deleteTarget, setDeleteTarget] = useState<ReplySnippet | null>(null);

  async function fetchSnippets() {
    setIsLoading(true);
    try {
      const [snippetsRes, varsRes] = await Promise.all([
        api.get<ReplySnippet[]>("/admin/templates/snippets", {
          params: showInactive ? {} : { is_active: true },
        }),
        api.get<SnippetVariable[]>("/admin/templates/snippets/variables"),
      ]);
      setSnippets(snippetsRes.data);
      setVariables(varsRes.data);
    } catch {
      toast.error("Failed to load snippets");
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    fetchSnippets();
  }, [showInactive]);

  const categories = [...new Set(snippets.map((s) => s.category))].sort();
  const displayed = categoryFilter
    ? snippets.filter((s) => s.category === categoryFilter)
    : snippets;

  function openCreate() {
    setEditSnippet(null);
    setTitle("");
    setCategory("");
    setContent("");
    setLocale("en");
    setSheetOpen(true);
  }

  function openEdit(s: ReplySnippet) {
    setEditSnippet(s);
    setTitle(s.title);
    setCategory(s.category);
    setContent(s.content);
    setLocale(s.locale);
    setSheetOpen(true);
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setSaving(true);
    try {
      if (editSnippet) {
        await api.put(`/admin/templates/snippets/${editSnippet.id}`, {
          title,
          category,
          content,
          locale,
        });
      } else {
        await api.post("/admin/templates/snippets", {
          title,
          category,
          content,
          locale,
        });
      }
      setSheetOpen(false);
      await fetchSnippets();
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete() {
    if (!deleteTarget) return;
    await api.delete(`/admin/templates/snippets/${deleteTarget.id}`);
    setDeleteTarget(null);
    await fetchSnippets();
  }

  // textarea auto-resize ref
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
      textareaRef.current.style.height = `${textareaRef.current.scrollHeight}px`;
    }
  }, [content, sheetOpen]);

  return (
    <div className="space-y-4">
      {/* Toolbar */}
      <div className="flex items-center gap-3 flex-wrap">
        <Button onClick={openCreate}>+ New Snippet</Button>

        <select
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          className="border border-gray-300 rounded-md px-3 py-1.5 text-sm"
        >
          <option value="">All categories</option>
          {categories.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>

        <label className="flex items-center gap-2 text-sm text-gray-600 ml-auto">
          <input
            type="checkbox"
            checked={showInactive}
            onChange={(e) => setShowInactive(e.target.checked)}
          />
          Show inactive
        </label>
      </div>

      {/* Variables hint */}
      {variables.length > 0 && (
        <div className="rounded-md border border-gray-200 bg-gray-50 px-4 py-3 text-xs text-gray-500">
          <span className="font-medium">Available variables: </span>
          {variables.map((v) => (
            <code key={v.name} className="mr-2 bg-white px-1 py-0.5 rounded border border-gray-200">
              {`{${v.name}}`}
            </code>
          ))}
        </div>
      )}

      {/* Snippet list */}
      {displayed.length === 0 && !isLoading ? (
        <p className="text-sm text-gray-400 py-8 text-center">No snippets found.</p>
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Title</TableHead>
              <TableHead>Category</TableHead>
              <TableHead>Locale</TableHead>
              <TableHead>Status</TableHead>
              <TableHead></TableHead>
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
            ) : displayed.length === 0 ? (
              <TableRow>
                <TableCell colSpan={5} className="py-12 text-center">
                  <div className="flex flex-col items-center gap-3 text-muted-foreground">
                    <FileText className="size-10 opacity-40" />
                    <div>
                      <p className="font-medium">No snippets yet</p>
                      <p className="text-sm">Add reply snippets to speed up customer responses</p>
                    </div>
                  </div>
                </TableCell>
              </TableRow>
            ) : (
            displayed.map((s) => (
              <TableRow key={s.id} className={s.is_active ? "" : "opacity-50"}>
                <TableCell>
                  <div className="font-medium text-sm">{s.title}</div>
                  <div className="text-xs text-gray-400 truncate max-w-xs">{s.content}</div>
                </TableCell>
                <TableCell>
                  <Badge variant="secondary">{s.category}</Badge>
                </TableCell>
                <TableCell className="text-xs text-gray-500">{s.locale}</TableCell>
                <TableCell>
                  <Badge variant={s.is_active ? "success" : "destructive"}>
                    {s.is_active ? "active" : "inactive"}
                  </Badge>
                </TableCell>
                <TableCell>
                  <div className="flex gap-1">
                    <Button variant="ghost" size="sm" onClick={() => openEdit(s)}>
                      Edit
                    </Button>
                    {s.is_active && (
                      <Button
                        variant="ghost"
                        className="text-xs h-7 px-2 text-red-600 hover:text-red-700"
                        onClick={() => setDeleteTarget(s)}
                      >
                        Deactivate
                      </Button>
                    )}
                  </div>
                </TableCell>
              </TableRow>
            ))
            )}
          </TableBody>
        </Table>
      )}

      {/* Create / Edit sheet */}
      <Sheet
        open={sheetOpen}
        onClose={() => setSheetOpen(false)}
        title={editSnippet ? "Edit Snippet" : "New Snippet"}
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1">Title</label>
            <Input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
              placeholder="e.g. Greeting - Standard"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Category</label>
            <Input
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              required
              placeholder="e.g. greeting, booking, escalation"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Locale</label>
            <Input
              value={locale}
              onChange={(e) => setLocale(e.target.value)}
              required
              placeholder="e.g. en, ms, zh"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Content</label>
            <textarea
              ref={textareaRef}
              value={content}
              onChange={(e) => setContent(e.target.value)}
              required
              rows={4}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm font-mono resize-none overflow-hidden focus:outline-none focus:ring-2 focus:ring-gray-400"
              placeholder="Snippet content. Use {variable} for placeholders."
            />
            {variables.length > 0 && (
              <p className="text-xs text-gray-400 mt-1">
                Variables:{" "}
                {variables.map((v) => (
                  <code key={v.name} className="mr-1 bg-gray-100 px-1 rounded">
                    {`{${v.name}}`}
                  </code>
                ))}
              </p>
            )}
          </div>
          <div className="flex gap-2 pt-2">
            <Button
              variant="outline"
              type="button"
              onClick={() => setSheetOpen(false)}
              className="flex-1"
            >
              Cancel
            </Button>
            <Button type="submit" disabled={saving} className="flex-1">
              {saving ? "Saving…" : editSnippet ? "Update" : "Create"}
            </Button>
          </div>
          {editSnippet?.is_active && (
            <Button
              type="button"
              variant="destructive"
              className="w-full"
              onClick={() => { setSheetOpen(false); setDeleteTarget(editSnippet); }}
            >
              Deactivate Snippet
            </Button>
          )}
        </form>
      </Sheet>

      {/* Deactivate confirm dialog */}
      <Dialog
        open={!!deleteTarget}
        onClose={() => setDeleteTarget(null)}
        title="Deactivate snippet?"
      >
        <p className="text-sm text-gray-600 mb-4">
          This will mark <strong>{deleteTarget?.title}</strong> as inactive. It
          won't be deleted and can be reactivated later.
        </p>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => setDeleteTarget(null)} className="flex-1">
            Cancel
          </Button>
          <Button
            variant="destructive"
            onClick={handleDelete}
            className="flex-1"
          >
            Deactivate
          </Button>
        </div>
      </Dialog>
    </div>
  );
}
