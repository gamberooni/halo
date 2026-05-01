import { useState, useEffect, useCallback } from "react";
import api from "../../../api/axios-instance";
import { Button, Card, CardHeader, CardTitle, CardContent, Table, TableHeader, TableBody, TableRow, TableHead, TableCell, Badge, Sheet } from "../../../components/ui";

interface Outlet {
  id: string;
  name: string;
}

interface Closure {
  id: string;
  outlet_id: string;
  from_date: string;
  to_date: string;
  name: string;
  closure_type: string;
  notes: string | null;
}

export default function ClosuresPage() {
  const [outlets, setOutlets] = useState<Outlet[]>([]);
  const [closures, setClosures] = useState<Closure[]>([]);
  const [selectedOutletId, setSelectedOutletId] = useState<string>("");
  const [sheetOpen, setSheetOpen] = useState(false);
  const [editingClosure, setEditingClosure] = useState<Closure | null>(null);
  const [form, setForm] = useState({
    outlet_id: "",
    from_date: "",
    to_date: "",
    name: "",
    closure_type: "planned_closure",
    notes: "",
  });
  const [formError, setFormError] = useState("");

  useEffect(() => {
    api.get("/outlets", { params: { include_inactive: false } }).then((r) => {
      setOutlets(r.data ?? []);
    });
  }, []);

  const fetchClosures = useCallback(async () => {
    const from = "2020-01-01";
    const to = "2099-12-31";
    if (selectedOutletId) {
      const r = await api.get(`/outlets/${selectedOutletId}/closures`, { params: { from, to } });
      setClosures(r.data ?? []);
    } else {
      const all: Closure[] = [];
      for (const o of outlets) {
        try {
          const r = await api.get(`/outlets/${o.id}/closures`, { params: { from, to } });
          all.push(...(r.data ?? []));
        } catch {
          // skip
        }
      }
      setClosures(all);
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
      from_date: "",
      to_date: "",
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
      from_date: c.from_date,
      to_date: c.to_date,
      name: c.name,
      closure_type: c.closure_type,
      notes: c.notes ?? "",
    });
    setFormError("");
    setSheetOpen(true);
  }

  async function handleSubmit() {
    setFormError("");
    if (!form.outlet_id || !form.name || !form.from_date || !form.to_date) {
      setFormError("Please fill all required fields");
      return;
    }
    if (form.to_date < form.from_date) {
      setFormError("End date must be on or after start date");
      return;
    }
    try {
      if (editingClosure) {
        await api.delete(`/outlets/${editingClosure.outlet_id}/closures/${editingClosure.id}`);
      }
      await api.post(`/outlets/${form.outlet_id}/closures`, {
        from_date: form.from_date,
        to_date: form.to_date,
        name: form.name,
        closure_type: form.closure_type,
        notes: form.notes || null,
      });
      setSheetOpen(false);
      fetchClosures();
    } catch {
      setFormError("Failed to save closure");
    }
  }

  async function handleDelete(closure: Closure) {
    if (!confirm(`Delete closure "${closure.name}"?`)) return;
    await api.delete(`/outlets/${closure.outlet_id}/closures/${closure.id}`);
    fetchClosures();
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-semibold">Closures</h2>
        <div className="flex gap-2">
          <select
            className="h-10 rounded-md border border-gray-300 px-3 text-sm"
            value={selectedOutletId}
            onChange={(e) => setSelectedOutletId(e.target.value)}
          >
            <option value="">All Outlets</option>
            {outlets.map((o) => (
              <option key={o.id} value={o.id}>{o.name}</option>
            ))}
          </select>
          <Button onClick={openCreate}>Add Closure</Button>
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
            <TableHead>Actions</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {closures.map((c) => (
            <TableRow key={c.id}>
              <TableCell>{getOutletName(c.outlet_id)}</TableCell>
              <TableCell>{c.name}</TableCell>
              <TableCell>{c.from_date}</TableCell>
              <TableCell>{c.to_date}</TableCell>
              <TableCell>
                <Badge variant={c.closure_type === "public_holiday" ? "destructive" : "default"}>
                  {c.closure_type === "public_holiday" ? "Public Holiday" : "Planned Closure"}
                </Badge>
              </TableCell>
              <TableCell>
                <div className="flex gap-2">
                  <Button variant="outline" onClick={() => openEdit(c)}>Edit</Button>
                  <Button variant="destructive" onClick={() => handleDelete(c)}>Delete</Button>
                </div>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>

      {sheetOpen && (
        <Sheet open={sheetOpen} onClose={() => setSheetOpen(false)} title={editingClosure ? "Edit Closure" : "Add Closure"}>
          {formError && <p className="text-sm text-red-600 mb-2">{formError}</p>}
          <div className="space-y-3">
            <div>
              <label className="block text-sm font-medium mb-1">Outlet</label>
              <select
                className="h-10 rounded-md border border-gray-300 px-3 text-sm w-full"
                value={form.outlet_id}
                onChange={(e) => setForm({ ...form, outlet_id: e.target.value })}
              >
                {outlets.map((o) => (
                  <option key={o.id} value={o.id}>{o.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Name</label>
              <input
                className="h-10 rounded-md border border-gray-300 px-3 text-sm w-full"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                placeholder="e.g. Christmas Day"
              />
            </div>
            <div className="flex gap-2">
              <div className="flex-1">
                <label className="block text-sm font-medium mb-1">From</label>
                <input
                  type="date"
                  className="h-10 rounded-md border border-gray-300 px-3 text-sm w-full"
                  value={form.from_date}
                  onChange={(e) => setForm({ ...form, from_date: e.target.value })}
                />
              </div>
              <div className="flex-1">
                <label className="block text-sm font-medium mb-1">To</label>
                <input
                  type="date"
                  className="h-10 rounded-md border border-gray-300 px-3 text-sm w-full"
                  value={form.to_date}
                  onChange={(e) => setForm({ ...form, to_date: e.target.value })}
                />
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Type</label>
              <select
                className="h-10 rounded-md border border-gray-300 px-3 text-sm w-full"
                value={form.closure_type}
                onChange={(e) => setForm({ ...form, closure_type: e.target.value })}
              >
                <option value="planned_closure">Planned Closure</option>
                <option value="public_holiday">Public Holiday</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Notes (optional)</label>
              <textarea
                className="rounded-md border border-gray-300 px-3 py-2 text-sm w-full"
                value={form.notes}
                onChange={(e) => setForm({ ...form, notes: e.target.value })}
                rows={2}
              />
            </div>
            <div className="flex gap-2 pt-2">
              <Button onClick={handleSubmit}>Save</Button>
              <Button variant="outline" onClick={() => setSheetOpen(false)}>Cancel</Button>
            </div>
          </div>
        </Sheet>
      )}
    </div>
  );
}
