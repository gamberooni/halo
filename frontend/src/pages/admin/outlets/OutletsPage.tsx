import { toast } from "sonner";
import { useState, useEffect, useMemo, type FormEvent } from "react";
import Fuse from "fuse.js";
import { Building2 } from "lucide-react";
import { useNavigate } from "react-router-dom";
import api from "../../../api/axios-instance";
import { Button, Input, Badge, Sheet, Skeleton, Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "../../../components/ui";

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

export default function OutletsPage() {
  const navigate = useNavigate();
  const [outlets, setOutlets] = useState<Outlet[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [sheetOpen, setSheetOpen] = useState(false);
  const [editOutlet, setEditOutlet] = useState<Outlet | null>(null);
  const [name, setName] = useState("");
  const [address, setAddress] = useState("");
  const [searchQuery, setSearchQuery] = useState("");

  // Detail state
  const [detailOutlet, setDetailOutlet] = useState<Outlet | null>(null);
  const [assignedEmployeeIds, setAssignedEmployeeIds] = useState<Set<string>>(new Set());
  const [unassignedEmployees, setUnassignedEmployees] = useState<Employee[]>([]);

  const fuse = useMemo(
    () => new Fuse(outlets, { keys: ["name", "address"], threshold: 0.3 }),
    [outlets],
  );
  const displayedOutlets = searchQuery ? fuse.search(searchQuery).map((r) => r.item) : outlets;

  async function fetchOutlets() {
    setIsLoading(true);
    try {
      const res = await api.get("/outlets", { params: { include_inactive: true } });
      setOutlets(res.data);
    } catch {
      toast.error("Failed to load outlets");
    } finally {
      setIsLoading(false);
    }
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

  async function openDetail(outlet: Outlet) {
    setDetailOutlet(outlet);
    try {
      const empRes = await api.get<string[]>(`/outlets/${outlet.id}/employees`);
      const assigned = new Set<string>(empRes.data);
      setAssignedEmployeeIds(assigned);
      setUnassignedEmployees(employees.filter((e) => !assigned.has(e.id)));
    } catch {
      setAssignedEmployeeIds(new Set());
      setUnassignedEmployees([]);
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

      {displayedOutlets.length === 0 && !isLoading ? (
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
            {isLoading ? (
              Array.from({ length: 5 }).map((_, i) => (
                <TableRow key={i}>
                  <TableCell colSpan={4}>
                    <Skeleton className="h-10 w-full" />
                  </TableCell>
                </TableRow>
              ))
            ) : displayedOutlets.length === 0 ? (
              <TableRow>
                <TableCell colSpan={4} className="py-12 text-center">
                  <div className="flex flex-col items-center gap-3 text-muted-foreground">
                    <Building2 className="size-10 opacity-40" />
                    <div>
                      <p className="font-medium">No outlets found</p>
                      <p className="text-sm">Add an outlet to get started</p>
                    </div>
                  </div>
                </TableCell>
              </TableRow>
            ) : (
            displayedOutlets.map((outlet) => (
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
                    <Button
                      variant="default"
                      onClick={() => {
                        sessionStorage.setItem("admin_outlet_override", outlet.id);
                        navigate("/outlet/appointments");
                      }}
                    >
                      Enter outlet view →
                    </Button>
                    <Button variant="ghost" onClick={() => openDetail(outlet)}>Manage</Button>
                    <Button variant="ghost" onClick={() => openEdit(outlet)}>Edit</Button>
                    <Button variant="ghost" onClick={() => toggleActive(outlet)}>
                      {outlet.is_active ? "Deactivate" : "Reactivate"}
                    </Button>
                  </div>
                </TableCell>
              </TableRow>
            ))
            )}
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
              {assignedEmployeeIds.size === 0 ? (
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
                  onChange={(e) => { if (e.target.value) assignEmployee(e.target.value); }}
                  value=""
                >
                  <option value="">Select an employee...</option>
                  {unassignedEmployees.map((e) => (
                    <option key={e.id} value={e.id}>{e.name}</option>
                  ))}
                </select>
              </div>
            )}

            {/* Closures — managed from dedicated page */}
            <div className="rounded-md border border-gray-200 p-3 flex items-center justify-between">
              <div>
                <p className="text-sm font-medium">Closures</p>
                <p className="text-xs text-gray-500 mt-0.5">Manage this outlet's closures from the Closures page.</p>
              </div>
              <Button variant="outline" onClick={() => { closeDetail(); navigate("/admin/closures"); }}>
                Go to Closures →
              </Button>
            </div>
          </div>
        </Sheet>
      )}
    </div>
  );
}
