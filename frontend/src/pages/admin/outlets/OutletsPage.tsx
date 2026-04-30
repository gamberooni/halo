import { useState, useEffect, useMemo, type FormEvent } from "react";
import Fuse from "fuse.js";
import api from "../../../api/axios-instance";
import { Button, Input, Badge, Sheet, Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "../../../components/ui";

interface Outlet {
  id: string;
  name: string;
  address: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

interface Employee {
  id: string;
  name: string;
}

interface Closure {
  id: string;
  outlet_id: string;
  date: string;
  name: string;
  closure_type: string;
  notes: string | null;
}

const CLOSURE_TYPE_OPTIONS = [
  { value: "public_holiday", label: "Public Holiday" },
  { value: "planned_closure", label: "Planned Closure" },
];

export default function OutletsPage() {
  const [outlets, setOutlets] = useState<Outlet[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [sheetOpen, setSheetOpen] = useState(false);
  const [editOutlet, setEditOutlet] = useState<Outlet | null>(null);
  const [name, setName] = useState("");
  const [address, setAddress] = useState("");
  const [searchQuery, setSearchQuery] = useState("");

  // Detail state
  const [detailOutlet, setDetailOutlet] = useState<Outlet | null>(null);
  const [assignedEmployeeIds, setAssignedEmployeeIds] = useState<Set<string>>(new Set());
  const [closures, setClosures] = useState<Closure[]>([]);
  const [unassignedEmployees, setUnassignedEmployees] = useState<Employee[]>([]);

  // Closure form state
  const [closureDate, setClosureDate] = useState("");
  const [closureName, setClosureName] = useState("");
  const [closureType, setClosureType] = useState("public_holiday");
  const [closureNotes, setClosureNotes] = useState("");

  // Closure list date range
  const [closureFrom, setClosureFrom] = useState("");
  const [closureTo, setClosureTo] = useState("");

  const fuse = useMemo(
    () => new Fuse(outlets, { keys: ["name", "address"], threshold: 0.3 }),
    [outlets],
  );
  const displayedOutlets = searchQuery ? fuse.search(searchQuery).map((r) => r.item) : outlets;

  async function fetchOutlets() {
    const res = await api.get("/outlets", { params: { include_inactive: true } });
    setOutlets(res.data);
  }

  async function fetchEmployees() {
    const res = await api.get("/employees", { params: { include_inactive: false } });
    setEmployees(res.data);
  }

  useEffect(() => {
    fetchOutlets();
    fetchEmployees();
  }, []);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (editOutlet) {
      await api.patch(`/outlets/${editOutlet.id}`, { name, address: address || null });
    } else {
      await api.post("/outlets", { name, address: address || null });
    }
    setSheetOpen(false);
    setEditOutlet(null);
    setName(""); setAddress("");
    fetchOutlets();
  }

  function openEdit(outlet: Outlet) {
    setEditOutlet(outlet);
    setName(outlet.name);
    setAddress(outlet.address || "");
    setSheetOpen(true);
  }

  function openCreate() {
    setEditOutlet(null);
    setName(""); setAddress("");
    setSheetOpen(true);
  }

  async function toggleActive(outlet: Outlet) {
    await api.patch(`/outlets/${outlet.id}`, { is_active: !outlet.is_active });
    fetchOutlets();
  }

  // Detail management
  async function openDetail(outlet: Outlet) {
    setDetailOutlet(outlet);
    try {
      const [empRes, closuresRes] = await Promise.all([
        api.get<string[]>(`/outlets/${outlet.id}/employees`),
        api.get<Closure[]>(`/outlets/${outlet.id}/closures`, {
          params: { from: "2020-01-01", to: "2099-12-31" },
        }),
      ]);
      const assigned = new Set<string>(empRes.data);
      setAssignedEmployeeIds(assigned);
      const unassigned = employees.filter((e) => !assigned.has(e.id));
      setUnassignedEmployees(unassigned);
      setClosures(closuresRes.data ?? []);
    } catch {
      setAssignedEmployeeIds(new Set());
      setUnassignedEmployees([]);
      setClosures([]);
    }
  }

  function closeDetail() {
    setDetailOutlet(null);
  }

  async function assignEmployee(employeeId: string) {
    if (!detailOutlet) return;
    await api.post(`/outlets/${detailOutlet.id}/employees/${employeeId}`);
    const next = new Set(assignedEmployeeIds);
    next.add(employeeId);
    setAssignedEmployeeIds(next);
    setUnassignedEmployees(unassignedEmployees.filter((e) => e.id !== employeeId));
  }

  async function unassignEmployee(employeeId: string) {
    if (!detailOutlet) return;
    await api.delete(`/outlets/${detailOutlet.id}/employees/${employeeId}`);
    const next = new Set(assignedEmployeeIds);
    next.delete(employeeId);
    setAssignedEmployeeIds(next);
    const emp = employees.find((e) => e.id === employeeId);
    if (emp) setUnassignedEmployees([...unassignedEmployees, emp].sort((a, b) => a.name.localeCompare(b.name)));
  }

  async function addClosure(e: FormEvent) {
    e.preventDefault();
    if (!detailOutlet || !closureDate || !closureName) return;
    await api.post(`/outlets/${detailOutlet.id}/closures`, {
      date: closureDate,
      name: closureName,
      closure_type: closureType,
      notes: closureNotes || null,
    });
    setClosureDate("");
    setClosureName("");
    setClosureType("public_holiday");
    setClosureNotes("");
    try {
      const res = await api.get<Closure[]>(`/outlets/${detailOutlet.id}/closures`, {
        params: { from: "2020-01-01", to: "2099-12-31" },
      });
      setClosures(res.data ?? []);
    } catch { /* keep existing closures on error */ }
  }

  async function deleteClosure(closureId: string) {
    if (!detailOutlet || !confirm("Delete this closure?")) return;
    await api.delete(`/outlets/${detailOutlet.id}/closures/${closureId}`);
    setClosures(closures.filter((c) => c.id !== closureId));
  }

  const selectClass =
    "h-10 rounded-md border border-gray-300 px-3 text-sm focus:outline-none focus:ring-2 focus:ring-gray-500";

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Outlets</h1>
        <Button onClick={openCreate}>Add Outlet</Button>
      </div>
      <div className="mb-4">
        <Input
          placeholder="Search by name or address..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
        />
      </div>

      {displayedOutlets.length === 0 ? (
        <p className="text-sm text-gray-500">No outlets found.</p>
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Name</TableHead>
              <TableHead>Address</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {displayedOutlets.map((outlet) => (
              <TableRow key={outlet.id} className={!outlet.is_active ? "opacity-50" : ""}>
                <TableCell className="font-medium">{outlet.name}</TableCell>
                <TableCell>{outlet.address || "-"}</TableCell>
                <TableCell>
                  <Badge variant={outlet.is_active ? "success" : "destructive"}>
                    {outlet.is_active ? "Active" : "Inactive"}
                  </Badge>
                </TableCell>
                <TableCell>
                  <div className="flex gap-2">
                    <Button variant="ghost" onClick={() => openDetail(outlet)}>Manage</Button>
                    <Button variant="ghost" onClick={() => openEdit(outlet)}>Edit</Button>
                    <Button variant="ghost" onClick={() => toggleActive(outlet)}>
                      {outlet.is_active ? "Deactivate" : "Reactivate"}
                    </Button>
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}

      {/* Create/Edit Sheet */}
      <Sheet open={sheetOpen} onClose={() => setSheetOpen(false)} title={editOutlet ? "Edit Outlet" : "Add Outlet"}>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1">Name</label>
            <Input value={name} onChange={(e) => setName(e.target.value)} required />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Address</label>
            <Input value={address} onChange={(e) => setAddress(e.target.value)} />
          </div>
          <Button type="submit" className="w-full">
            {editOutlet ? "Update" : "Create"}
          </Button>
        </form>
      </Sheet>

      {/* Detail Sheet */}
      {detailOutlet && (
        <Sheet open={true} onClose={closeDetail} title={`Outlet: ${detailOutlet.name}`}>
          <div className="space-y-6">
            <div>
              <h3 className="text-sm font-semibold text-gray-500 mb-1">Info</h3>
              <p className="text-sm">Address: {detailOutlet.address || "—"}</p>
              <p className="text-sm">
                Status:{" "}
                <Badge variant={detailOutlet.is_active ? "success" : "destructive"}>
                  {detailOutlet.is_active ? "Active" : "Inactive"}
                </Badge>
              </p>
            </div>

            {/* Assigned Employees */}
            <div>
              <h3 className="text-sm font-semibold text-gray-500 mb-2">
                Assigned Employees ({assignedEmployeeIds.size})
              </h3>
              {[...assignedEmployeeIds].length === 0 ? (
                <p className="text-sm text-gray-400">No employees assigned</p>
              ) : (
                <ul className="space-y-1">
                  {[...assignedEmployeeIds].map((empId) => (
                    <li key={empId} className="flex items-center justify-between text-sm">
                      <span>{employees.find((e) => e.id === empId)?.name ?? empId}</span>
                      <Button variant="ghost" onClick={() => unassignEmployee(empId)}>
                        Remove
                      </Button>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            {/* Assign employee */}
            {unassignedEmployees.length > 0 && (
              <div>
                <h3 className="text-sm font-semibold text-gray-500 mb-2">Assign Employee</h3>
                <select
                  className={selectClass + " w-full"}
                  onChange={(e) => {
                    if (e.target.value) assignEmployee(e.target.value);
                  }}
                  value=""
                >
                  <option value="">Select an employee...</option>
                  {unassignedEmployees.map((e) => (
                    <option key={e.id} value={e.id}>{e.name}</option>
                  ))}
                </select>
              </div>
            )}

            {/* Closures */}
            <div>
              <h3 className="text-sm font-semibold text-gray-500 mb-2">Closures</h3>

              {/* Add closure form */}
              <form onSubmit={addClosure} className="space-y-2 mb-4 p-3 border rounded-md border-gray-200">
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="block text-xs text-gray-500 mb-0.5">Date</label>
                    <input
                      type="date"
                      className={selectClass + " w-full"}
                      value={closureDate}
                      onChange={(e) => setClosureDate(e.target.value)}
                      required
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-gray-500 mb-0.5">Type</label>
                    <select
                      className={selectClass + " w-full"}
                      value={closureType}
                      onChange={(e) => setClosureType(e.target.value)}
                    >
                      {CLOSURE_TYPE_OPTIONS.map((o) => (
                        <option key={o.value} value={o.value}>{o.label}</option>
                      ))}
                    </select>
                  </div>
                </div>
                <div>
                  <label className="block text-xs text-gray-500 mb-0.5">Name</label>
                  <Input
                    value={closureName}
                    onChange={(e) => setClosureName(e.target.value)}
                    placeholder="e.g. Christmas Day"
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs text-gray-500 mb-0.5">Notes (optional)</label>
                  <Input
                    value={closureNotes}
                    onChange={(e) => setClosureNotes(e.target.value)}
                    placeholder="Optional notes"
                  />
                </div>
                <Button type="submit" variant="outline" className="w-full text-sm">Add Closure</Button>
              </form>

              {/* Closure list */}
              {closures.length === 0 ? (
                <p className="text-sm text-gray-400">No closures</p>
              ) : (
                <ul className="space-y-1">
                  {closures.map((c) => (
                    <li key={c.id} className="flex items-center justify-between text-sm">
                      <span>
                        <span className="text-gray-700">{c.date}</span> — {c.name}{" "}
                        <Badge variant="secondary">{c.closure_type}</Badge>
                      </span>
                      <Button variant="ghost" onClick={() => deleteClosure(c.id)}>
                        ✕
                      </Button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </Sheet>
      )}
    </div>
  );
}
