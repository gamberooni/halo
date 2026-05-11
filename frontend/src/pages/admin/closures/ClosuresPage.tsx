import { toast } from "sonner";
import { useState, useEffect, useCallback } from "react";
import { CalendarOff, MoreHorizontal } from "lucide-react";
import api from "../../../api/axios-instance";
import { Button, Input, Skeleton, Table, TableHeader, TableBody, TableRow, TableHead, TableCell, Badge, Sheet, AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from "../../../components/ui";
import { DATE_RANGE_MIN, DATE_RANGE_MAX } from "../../../lib/constants";

interface Outlet {
  id: string;
  name: string;
}

interface Closure {
  id: string;
  outlet_id: string;
  from_datetime: string;
  to_datetime: string;
  name: string;
  closure_type: string;
  notes: string | null;
}

function formatDatetime(iso: string): string {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toLocaleString(undefined, {
    year: "numeric", month: "short", day: "numeric",
    hour: "2-digit", minute: "2-digit", hour12: false,
  });
}

// Convert ISO datetime string to datetime-local input value (YYYY-MM-DDTHH:MM)
function toDatetimeLocal(iso: string): string {
  if (!iso) return "";
  const d = new Date(iso);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

// Convert datetime-local value to ISO string (assume local time, send with Z offset)
function fromDatetimeLocal(val: string): string {
  if (!val) return "";
  const d = new Date(val);
  if (isNaN(d.getTime())) return "";
  return d.toISOString();
}

export default function ClosuresPage() {
  const [outlets, setOutlets] = useState<Outlet[]>([]);
  const [closures, setClosures] = useState<Closure[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [selectedOutletId, setSelectedOutletId] = useState<string>("");
  const [sheetOpen, setSheetOpen] = useState(false);
  const [editingClosure, setEditingClosure] = useState<Closure | null>(null);
  const [form, setForm] = useState({
    outlet_id: "",
    from_datetime: "",
    to_datetime: "",
    name: "",
    closure_type: "planned_closure",
    notes: "",
  });
  const [formError, setFormError] = useState("");
  const [confirmState, setConfirmState] = useState<{ open: boolean; message: string; onConfirm: () => void }>({ open: false, message: "", onConfirm: () => {} });

  useEffect(() => {
    api.get("/outlets", { params: { include_inactive: false } }).then((r) => {
      setOutlets(r.data ?? []);
    });
  }, []);

  const fetchClosures = useCallback(async () => {
    setIsLoading(true);
    try {
      const from = DATE_RANGE_MIN;
      const to = DATE_RANGE_MAX;
      if (selectedOutletId) {
        const r = await api.get(`/outlets/${selectedOutletId}/closures`, { params: { from, to } });
        setClosures(r.data ?? []);
      } else {
        const results = await Promise.all(
          outlets.map((o) =>
            api.get(`/outlets/${o.id}/closures`, { params: { from, to } })
              .then((r) => r.data ?? [])
              .catch(() => {
                return [] as Closure[];
              })
          )
        );
        setClosures(results.flat());
      }
    } catch {
      toast.error("Failed to load closures");
    } finally {
      setIsLoading(false);
    }
  }, [selectedOutletId, outlets]);

  useEffect(() => {
    if (outlets.length > 0) fetchClosures();
  }, [selectedOutletId, outlets, fetchClosures]);

  function getOutletName(id: string) {
    return outlets.find((o) => o.id === id)?.name ?? id;
  }

  function openCreate() {
    setEditingClosure(null);
    setForm({
      outlet_id: selectedOutletId || (outlets[0]?.id ?? ""),
      from_datetime: "",
      to_datetime: "",
      name: "",
      closure_type: "planned_closure",
      notes: "",
    });
    setFormError("");
    setSheetOpen(true);
  }

  function openEdit(c: Closure) {
    setEditingClosure(c);
    setForm({
      outlet_id: c.outlet_id,
      from_datetime: toDatetimeLocal(c.from_datetime),
      to_datetime: toDatetimeLocal(c.to_datetime),
      name: c.name,
      closure_type: c.closure_type,
      notes: c.notes ?? "",
    });
    setFormError("");
    setSheetOpen(true);
  }

  async function handleSubmit() {
    setFormError("");
    if (!form.outlet_id || !form.name || !form.from_datetime || !form.to_datetime) {
      setFormError("Please fill all required fields");
      return;
    }
    if (form.to_datetime <= form.from_datetime) {
      setFormError("End date/time must be after start date/time");
      return;
    }
    try {
      if (editingClosure) {
        await api.delete(`/outlets/${editingClosure.outlet_id}/closures/${editingClosure.id}`);
      }
      await api.post(`/outlets/${form.outlet_id}/closures`, {
        from_datetime: fromDatetimeLocal(form.from_datetime),
        to_datetime: fromDatetimeLocal(form.to_datetime),
        name: form.name,
        closure_type: form.closure_type,
        notes: form.notes || null,
      });
      setSheetOpen(false);
      await fetchClosures();
    } catch {
      setFormError("Failed to save closure");
    }
  }

  async function handleDelete(closure: Closure) {
    setConfirmState({
      open: true,
      message: `Delete closure "${closure.name}"?`,
      onConfirm: async () => {
        await api.delete(`/outlets/${closure.outlet_id}/closures/${closure.id}`);
        await fetchClosures();
      },
    });
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-semibold">Closures</h2>
        <div className="flex gap-2">
          <select
            className="h-9 rounded-md border border-border bg-background px-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
            value={selectedOutletId}
            onChange={(e) => setSelectedOutletId(e.target.value)}
          >
            <option value="">All Outlets</option>
            {outlets.map((o) => (
              <option key={o.id} value={o.id}>{o.name}</option>
            ))}
          </select>
          <Button size="lg" onClick={openCreate}>Add Closure</Button>
        </div>
      </div>

      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Outlet</TableHead>
            <TableHead>Name</TableHead>
            <TableHead>From</TableHead>
            <TableHead>To</TableHead>
            <TableHead>Type</TableHead>
            <TableHead></TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {isLoading ? (
            Array.from({ length: 5 }).map((_, i) => (
              <TableRow key={i}>
                <TableCell colSpan={6}>
                  <Skeleton className="h-10 w-full" />
                </TableCell>
              </TableRow>
            ))
          ) : closures.length === 0 ? (
            <TableRow>
              <TableCell colSpan={6} className="py-12 text-center">
                <div className="flex flex-col items-center gap-3 text-muted-foreground">
                  <CalendarOff className="size-10 opacity-40" />
                  <div>
                    <p className="font-medium">No closures scheduled</p>
                    <p className="text-sm">Add a closure to block off time</p>
                  </div>
                </div>
              </TableCell>
            </TableRow>
          ) : (
          closures.map((c) => (
            <TableRow key={c.id}>
              <TableCell>{getOutletName(c.outlet_id)}</TableCell>
              <TableCell>{c.name}</TableCell>
              <TableCell>{formatDatetime(c.from_datetime)}</TableCell>
              <TableCell>{formatDatetime(c.to_datetime)}</TableCell>
              <TableCell>
                <Badge variant={c.closure_type === "public_holiday" ? "destructive" : "default"}>
                  {c.closure_type === "public_holiday" ? "Public Holiday" : "Planned Closure"}
                </Badge>
              </TableCell>
              <TableCell>
                <Button
                  variant="ghost"
                  size="icon"
                  className="size-8"
                  onClick={() => openEdit(c)}
                >
                  <MoreHorizontal className="size-4" />
                </Button>
              </TableCell>
            </TableRow>
          ))
          )}
        </TableBody>
      </Table>

      {sheetOpen && (
        <Sheet open={sheetOpen} onClose={() => setSheetOpen(false)} title={editingClosure ? "Edit Closure" : "Add Closure"}>
          {formError && <p className="text-sm text-destructive mb-2">{formError}</p>}
          <div className="flex flex-col gap-4">
            <div>
              <label className="block text-sm font-medium mb-1.5">Outlet</label>
              <select
                className="h-9 w-full rounded-lg border border-input bg-background px-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                value={form.outlet_id}
                onChange={(e) => setForm({ ...form, outlet_id: e.target.value })}
              >
                {outlets.map((o) => (
                  <option key={o.id} value={o.id}>{o.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1.5">Name</label>
              <Input
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                placeholder="e.g. Christmas Day"
              />
            </div>
            <div className="flex gap-3">
              <div className="flex-1">
                <label className="block text-sm font-medium mb-1.5">From</label>
                <Input
                  type="datetime-local"
                  value={form.from_datetime}
                  onChange={(e) => setForm({ ...form, from_datetime: e.target.value })}
                />
              </div>
              <div className="flex-1">
                <label className="block text-sm font-medium mb-1.5">To</label>
                <Input
                  type="datetime-local"
                  value={form.to_datetime}
                  onChange={(e) => setForm({ ...form, to_datetime: e.target.value })}
                />
              </div>
            </div>
            <p className="text-xs text-muted-foreground -mt-2">
              For a full-day closure set From to 00:00 and To to 23:59.
            </p>
            <div>
              <label className="block text-sm font-medium mb-1.5">Type</label>
              <select
                className="h-9 w-full rounded-lg border border-input bg-background px-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                value={form.closure_type}
                onChange={(e) => setForm({ ...form, closure_type: e.target.value })}
              >
                <option value="planned_closure">Planned Closure</option>
                <option value="public_holiday">Public Holiday</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1.5">Notes (optional)</label>
              <textarea
                className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                value={form.notes}
                onChange={(e) => setForm({ ...form, notes: e.target.value })}
                rows={2}
              />
            </div>
            <div className="flex gap-2 pt-1">
              <Button className="flex-1" onClick={handleSubmit}>Save</Button>
              <Button variant="outline" className="flex-1" onClick={() => setSheetOpen(false)}>Cancel</Button>
            </div>
            {editingClosure && (
              <Button
                variant="destructive"
                className="w-full"
                onClick={() => {
                  setSheetOpen(false);
                  handleDelete(editingClosure);
                }}
              >
                Delete Closure
              </Button>
            )}
          </div>
        </Sheet>
      )}

      <AlertDialog open={confirmState.open} onOpenChange={(v) => !v && setConfirmState((s) => ({ ...s, open: false }))}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Closure</AlertDialogTitle>
            <AlertDialogDescription>{confirmState.message}</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={() => { confirmState.onConfirm(); setConfirmState((s) => ({ ...s, open: false })); }}>
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
