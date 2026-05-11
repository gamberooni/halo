import { useState, useEffect } from "react";
import { toast } from "sonner";
import api from "../../../api/axios-instance";
import {
  Button,
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "../../../components/ui";
import type { CustomerNote } from "./types";

export function NotesPanel({ customerId }: { customerId: string }) {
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
      toast.error("Failed to load notes");
      setNotes([]);
    }
  }

  useEffect(() => { loadNotes(); }, [customerId]);

  async function handleAdd() {
    if (!newContent.trim()) return;
    await api.post(`/customers/${customerId}/notes`, { content: newContent.trim() });
    setNewContent("");
    setAddingNote(false);
    await loadNotes();
  }

  async function handleSaveEdit(noteId: string) {
    if (!editContent.trim()) return;
    await api.patch(`/customers/${customerId}/notes/${noteId}`, { content: editContent.trim() });
    setEditingId(null);
    await loadNotes();
  }

  async function handleDelete(noteId: string) {
    setConfirmState({ open: true, noteId });
  }

  async function doDelete() {
    await api.delete(`/customers/${customerId}/notes/${confirmState.noteId}`);
    await loadNotes();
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
          <AlertDialogAction onClick={async () => { await doDelete(); setConfirmState((s) => ({ ...s, open: false })); }}>
            Delete
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
    </>
  );
}
