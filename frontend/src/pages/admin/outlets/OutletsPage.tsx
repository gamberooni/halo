import { toast } from "sonner";
import { useState, useEffect, useMemo, type FormEvent } from "react";
import Fuse from "fuse.js";
import { Building2 } from "lucide-react";
import { useNavigate } from "react-router-dom";
import api from "../../../api/axios-instance";
import { Button, Input, Badge, Sheet, Skeleton, Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "../../../components/ui";
import type { EmployeeRef } from "../../../types/models";
import { FUSE_THRESHOLD } from "../../../lib/constants";

interface Outlet {
  id: string;
  name: string;
  address: string | null;
  phone: string | null;
  is_active: boolean;
  outlet_admin_email: string | null;
  created_at: string;
  updated_at: string;
}

interface AdminUser {
  id: string;
  email: string;
  employee_id: string | null;
}

export default function OutletsPage() {
  const navigate = useNavigate();
  const [outlets, setOutlets] = useState<Outlet[]>([]);
  const [employees, setEmployees] = useState<EmployeeRef[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");

  // Create sheet
  const [createOpen, setCreateOpen] = useState(false);
  const [createName, setCreateName] = useState("");
  const [createAddress, setCreateAddress] = useState("");
  const [createPhone, setCreatePhone] = useState("");

  // Manage / detail sheet
  const [detailOutlet, setDetailOutlet] = useState<Outlet | null>(null);
  const [assignedEmployeeIds, setAssignedEmployeeIds] = useState<Set<string>>(new Set());
  const [unassignedEmployees, setUnassignedEmployees] = useState<EmployeeRef[]>([]);
  const [outletAdminUsers, setOutletAdminUsers] = useState<AdminUser[]>([]);
  const [changingAdmin, setChangingAdmin] = useState(false);

  // Inline edit state within manage sheet
  const [editName, setEditName] = useState("");
  const [editAddress, setEditAddress] = useState("");
  const [editPhone, setEditPhone] = useState("");
  const [editError, setEditError] = useState("");

  const fuse = useMemo(
    () => new Fuse(outlets, { keys: ["name", "address"], threshold: FUSE_THRESHOLD }),
    [outlets],
  );
  const displayedOutlets = searchQuery ? fuse.search(searchQuery).map((r) => r.item) : outlets;

  async function fetchOutlets() {
    setIsLoading(true);
    try {
      const res = await api.get("/outlets", { params: { include_inactive: true } });
      setOutlets(res.data);
    } catch (e) {
      console.error("Failed to load outlets", e);
      toast.error("Failed to load outlets");
    } finally {
      setIsLoading(false);
    }
  }

  async function fetchEmployees() {
    try {
      const res = await api.get("/employees", { params: { include_inactive: false } });
      setEmployees(res.data);
    } catch (e) {
      console.error("Failed to load employees", e);
      toast.error("Failed to load employees");
    }
  }

  useEffect(() => {
    fetchOutlets();
    fetchEmployees();
  }, []);

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    await api.post("/outlets", { name: createName, address: createAddress || null, phone: createPhone || null });
    setCreateOpen(false);
    setCreateName(""); setCreateAddress(""); setCreatePhone("");
    fetchOutlets();
    toast("Outlet created");
  }

  async function handleEditSave(e: FormEvent) {
    e.preventDefault();
    if (!detailOutlet) return;
    setEditError("");
    try {
      await api.patch(`/outlets/${detailOutlet.id}`, {
        name: editName,
        address: editAddress || null,
        phone: editPhone || null,
      });
      const updated = { ...detailOutlet, name: editName, address: editAddress || null, phone: editPhone || null };
      setDetailOutlet(updated);
      setOutlets((prev) => prev.map((o) => (o.id === updated.id ? updated : o)));
      toast("Outlet updated");
    } catch (e) {
      console.error("Failed to save outlet changes", e);
      setEditError("Failed to save changes");
    }
  }

  async function openDetail(outlet: Outlet) {
    setDetailOutlet(outlet);
    setEditName(outlet.name);
    setEditAddress(outlet.address || "");
    setEditPhone(outlet.phone || "");
    setEditError("");
    try {
      const empRes = await api.get<string[]>(`/outlets/${outlet.id}/employees`);
      const assigned = new Set<string>(empRes.data);
      setAssignedEmployeeIds(assigned);
      setUnassignedEmployees(employees.filter((e) => !assigned.has(e.id)));
    } catch (e) {
      console.error("Failed to load assigned employees", e);
      toast.error("Failed to load assigned employees");
      setAssignedEmployeeIds(new Set());
      setUnassignedEmployees([]);
    }
    try {
      const usersRes = await api.get<{ id: string; email: string; role: string; employee_id: string | null }[]>("/admin/users");
      const admins = usersRes.data
        .filter((u) => u.role === "outlet_admin")
        .map((u) => ({ id: u.id, email: u.email, employee_id: u.employee_id }));
      setOutletAdminUsers(admins);
    } catch (e) {
      console.error("Failed to load admin users", e);
      toast.error("Failed to load admin users");
      setOutletAdminUsers([]);
    }
  }

  function closeDetail() {
    setDetailOutlet(null);
  }

  async function toggleActive(outlet: Outlet) {
    await api.patch(`/outlets/${outlet.id}`, { is_active: !outlet.is_active });
    closeDetail();
    fetchOutlets();
    toast(outlet.is_active ? "Outlet deactivated" : "Outlet reactivated");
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

  async function handleChangeAdmin(newAdminUserId: string) {
    if (!detailOutlet || !newAdminUserId) return;
    setChangingAdmin(true);
    try {
      const currentAdmin = outletAdminUsers.find((u) => u.email === detailOutlet.outlet_admin_email);
      if (currentAdmin?.employee_id) {
        try {
          await api.delete(`/outlets/${detailOutlet.id}/employees/${currentAdmin.employee_id}`);
        } catch (err: unknown) {
          // Ignore 404 — old assignment may already not exist
          const status = (err as { response?: { status?: number } })?.response?.status;
          if (status !== 404) throw err;
        }
      }

      const newAdmin = outletAdminUsers.find((u) => u.id === newAdminUserId);
      if (newAdmin?.employee_id) {
        await api.post(`/outlets/${detailOutlet.id}/employees/${newAdmin.employee_id}`);
      }

      const updated = { ...detailOutlet, outlet_admin_email: newAdmin?.email ?? null };
      setDetailOutlet(updated);
      setOutlets((prev) => prev.map((o) => (o.id === updated.id ? updated : o)));
      toast.success(`Outlet admin changed to ${newAdmin?.email ?? "none"}`);

      const empRes = await api.get<string[]>(`/outlets/${detailOutlet.id}/employees`);
      const assigned = new Set<string>(empRes.data);
      setAssignedEmployeeIds(assigned);
      setUnassignedEmployees(employees.filter((e) => !assigned.has(e.id)));
    } catch (e) {
      console.error("Failed to change outlet admin", e);
      toast.error("Failed to change outlet admin");
    } finally {
      setChangingAdmin(false);
    }
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Outlets</h1>
        <Button size="lg" onClick={() => { setCreateName(""); setCreateAddress(""); setCreateOpen(true); }}>
          Add Outlet
        </Button>
      </div>
      <div className="mb-4">
        <Input
          placeholder="Search by name or address..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
        />
      </div>

      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Name</TableHead>
            <TableHead>Address</TableHead>
            <TableHead>Phone</TableHead>
            <TableHead>Admin</TableHead>
            <TableHead>Status</TableHead>
            <TableHead>Actions</TableHead>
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
          ) : displayedOutlets.length === 0 ? (
            <TableRow>
              <TableCell colSpan={6} className="py-12 text-center">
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
                <TableCell>{outlet.phone || "-"}</TableCell>
                <TableCell>
                  {outlet.outlet_admin_email ? (
                    <span className="text-sm">{outlet.outlet_admin_email}</span>
                  ) : (
                    <span className="text-muted-foreground">—</span>
                  )}
                </TableCell>
                <TableCell>
                  <Badge variant={outlet.is_active ? "status-active" : "status-cancelled"}>
                    {outlet.is_active ? "Active" : "Inactive"}
                  </Badge>
                </TableCell>
                <TableCell>
                  <div className="flex gap-2">
                    <Button
                      variant="default"
                      size="sm"
                      onClick={() => {
                        sessionStorage.setItem("admin_outlet_override", outlet.id);
                        navigate("/outlet/appointments");
                      }}
                    >
                      Enter outlet view →
                    </Button>
                    <Button variant="ghost" size="sm" onClick={() => openDetail(outlet)}>Manage</Button>
                  </div>
                </TableCell>
              </TableRow>
            ))
          )}
        </TableBody>
      </Table>

      {/* Create Sheet */}
      <Sheet open={createOpen} onClose={() => setCreateOpen(false)} title="Add Outlet">
        <form onSubmit={handleCreate} className="flex flex-col gap-4">
          <div>
            <label className="block text-sm font-medium mb-1.5">Name</label>
            <Input value={createName} onChange={(e) => setCreateName(e.target.value)} required placeholder="e.g. Orchard Branch" />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1.5">Address</label>
            <Input value={createAddress} onChange={(e) => setCreateAddress(e.target.value)} placeholder="e.g. 123 Orchard Road" />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1.5">Phone</label>
            <Input value={createPhone} onChange={(e) => setCreatePhone(e.target.value)} placeholder="e.g. +60 3-2382 8800" type="tel" />
          </div>
          <Button type="submit" className="w-full">Create Outlet</Button>
        </form>
      </Sheet>

      {/* Manage / Detail Sheet */}
      {detailOutlet && (
        <Sheet open={true} onClose={closeDetail} title={`Manage: ${detailOutlet.name}`}>
          <div className="flex flex-col gap-6">

            {/* Edit name, address & phone */}
            <div>
              <p className="text-sm font-semibold mb-3">Details</p>
              <form onSubmit={handleEditSave} className="flex flex-col gap-3">
                {editError && (
                  <p className="text-sm text-destructive">{editError}</p>
                )}
                <div>
                  <label className="block text-sm font-medium mb-1.5">Name</label>
                  <Input value={editName} onChange={(e) => setEditName(e.target.value)} required />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1.5">Address</label>
                  <Input value={editAddress} onChange={(e) => setEditAddress(e.target.value)} placeholder="Optional" />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1.5">Phone</label>
                  <Input value={editPhone} onChange={(e) => setEditPhone(e.target.value)} placeholder="Optional" type="tel" />
                </div>
                <Button type="submit" variant="outline" className="w-full">Save Changes</Button>
              </form>
            </div>

            <hr className="border-border" />

            {/* Outlet Admin */}
            <div>
              <p className="text-sm font-semibold mb-2">Outlet Admin</p>
              {outletAdminUsers.length === 0 ? (
                <p className="text-sm text-muted-foreground">
                  No outlet admin users available. Create one in User Management.
                </p>
              ) : (
                <select
                  className="h-9 w-full rounded-lg border border-input bg-background px-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring disabled:opacity-50"
                  value={outletAdminUsers.find((u) => u.email === detailOutlet.outlet_admin_email)?.id ?? ""}
                  onChange={(e) => handleChangeAdmin(e.target.value)}
                  disabled={changingAdmin}
                >
                  <option value="" disabled>
                    {changingAdmin ? "Changing..." : "Select outlet admin..."}
                  </option>
                  {outletAdminUsers.map((u) => (
                    <option key={u.id} value={u.id}>
                      {u.email}
                      {!u.employee_id ? " (no employee linked)" : ""}
                    </option>
                  ))}
                </select>
              )}
              {!detailOutlet.outlet_admin_email && (
                <p className="text-xs text-muted-foreground mt-1">
                  No admin assigned — select one above.
                </p>
              )}
            </div>

            <hr className="border-border" />

            {/* Assigned Employees */}
            <div>
              <p className="text-sm font-semibold mb-2">
                Assigned Employees ({assignedEmployeeIds.size})
              </p>
              {assignedEmployeeIds.size === 0 ? (
                <p className="text-sm text-muted-foreground">No employees assigned</p>
              ) : (
                <ul className="flex flex-col gap-1">
                  {[...assignedEmployeeIds].map((empId) => (
                    <li key={empId} className="flex items-center justify-between text-sm">
                      <span>{employees.find((e) => e.id === empId)?.name ?? empId}</span>
                      <Button variant="ghost" size="sm" onClick={() => unassignEmployee(empId)}>
                        Remove
                      </Button>
                    </li>
                  ))}
                </ul>
              )}
              {unassignedEmployees.length > 0 && (
                <div className="mt-3">
                  <select
                    className="h-9 w-full rounded-lg border border-input bg-background px-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                    onChange={(e) => { if (e.target.value) assignEmployee(e.target.value); }}
                    value=""
                  >
                    <option value="">Assign an employee...</option>
                    {unassignedEmployees.map((e) => (
                      <option key={e.id} value={e.id}>{e.name}</option>
                    ))}
                  </select>
                </div>
              )}
            </div>

            <hr className="border-border" />

            {/* Closures */}
            <div className="rounded-lg border border-border p-3 flex items-center justify-between">
              <div>
                <p className="text-sm font-medium">Closures</p>
                <p className="text-xs text-muted-foreground mt-0.5">Manage this outlet's closures from the Closures page.</p>
              </div>
              <Button variant="outline" size="sm" onClick={() => { closeDetail(); navigate("/admin/closures"); }}>
                Go to Closures →
              </Button>
            </div>

            <hr className="border-border" />

            {/* Deactivate / Reactivate */}
            {detailOutlet.is_active ? (
              <Button
                variant="destructive"
                className="w-full"
                onClick={() => toggleActive(detailOutlet)}
              >
                Deactivate Outlet
              </Button>
            ) : (
              <Button
                variant="outline"
                className="w-full"
                onClick={() => toggleActive(detailOutlet)}
              >
                Reactivate Outlet
              </Button>
            )}
          </div>
        </Sheet>
      )}
    </div>
  );
}
