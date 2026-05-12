import { toast } from "sonner";
import { useState, useEffect, useMemo, type FormEvent } from "react";
import Fuse from "fuse.js";
import { Users } from "lucide-react";
import api from "../../../api/axios-instance";
import { Button, Input, Badge, Dialog, Skeleton, Table, TableHeader, TableBody, TableRow, TableHead, TableCell, AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from "../../../components/ui";
import { FUSE_THRESHOLD } from "../../../lib/constants";

interface Employee {
  id: string;
  name: string;
  email: string;
  phone: string | null;
  is_active: boolean;
  linked: boolean;
  service_ids: string[];
  outlet_ids: string[];
}

interface Service {
  id: string;
  name: string;
}

interface Outlet {
  id: string;
  name: string;
}

interface EmployeeLeave {
  id: string;
  employee_id: string;
  from_date: string;
  to_date: string;
  leave_type: string;
  notes: string | null;
}

const LEAVE_TYPE_OPTIONS = [
  { value: "annual_leave", label: "Annual Leave" },
  { value: "sick_leave", label: "Sick Leave" },
  { value: "maternity_leave", label: "Maternity Leave" },
  { value: "paternity_leave", label: "Paternity Leave" },
  { value: "emergency_leave", label: "Emergency Leave" },
  { value: "other", label: "Other" },
];

function leaveTypeLabel(type: string): string {
  return LEAVE_TYPE_OPTIONS.find((o) => o.value === type)?.label ?? type;
}

export default function EmployeesPage({
  outletId,
  hideOutletColumn = false,
  hideOutletAssignment = false,
}: {
  outletId?: string;
  hideOutletColumn?: boolean;
  hideOutletAssignment?: boolean;
} = {}) {
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [allServices, setAllServices] = useState<Service[]>([]);
  const [allOutlets, setAllOutlets] = useState<Outlet[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [sheetOpen, setSheetOpen] = useState(false);
  const [editEmployee, setEditEmployee] = useState<Employee | null>(null);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [assignedServiceIds, setAssignedServiceIds] = useState<Set<string>>(new Set());
  const [assignedOutletIds, setAssignedOutletIds] = useState<Set<string>>(new Set());
  const [savingServices, setSavingServices] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");

  // Leave state
  const [leaves, setLeaves] = useState<EmployeeLeave[]>([]);
  const [leavesLoading, setLeavesLoading] = useState(false);
  const [confirmState, setConfirmState] = useState<{ open: boolean; message: string; onConfirm: () => void }>({ open: false, message: "", onConfirm: () => {} });
  const [leaveFromDate, setLeaveFromDate] = useState("");
  const [leaveToDate, setLeaveToDate] = useState("");
  const [leaveType, setLeaveType] = useState("annual_leave");
  const [leaveNotes, setLeaveNotes] = useState("");

  const fuse = useMemo(
    () => new Fuse(employees, { keys: ["name", "email", "phone"], threshold: FUSE_THRESHOLD }),
    [employees],
  );
  const displayedEmployees = searchQuery ? fuse.search(searchQuery).map((r) => r.item) : employees;

  async function fetchEmployees() {
    setIsLoading(true);
    try {
      const params: Record<string, string> = { include_inactive: "true" };
      if (outletId) params.outlet_id = outletId;
      const res = await api.get("/employees", { params });
      setEmployees(res.data);
    } catch {
      toast.error("Failed to load employees");
    } finally {
      setIsLoading(false);
    }
  }

  async function fetchServices() {
    const url = outletId ? `/outlets/${outletId}/services` : "/services";
    const res = await api.get(url);
    setAllServices(res.data);
  }

  async function fetchOutlets() {
    const res = await api.get("/outlets", { params: { include_inactive: "false" } });
    setAllOutlets(res.data);
  }

  useEffect(() => {
    fetchEmployees();
    fetchServices();
    fetchOutlets();
  }, [outletId]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    let empId = editEmployee?.id;
    if (editEmployee) {
      await api.patch(`/employees/${editEmployee.id}`, { name, email, phone: phone || null });
    } else {
      const res = await api.post("/employees", { name, email, phone: phone || null });
      empId = res.data.id;
    }

    // Sync assigned services
    if (empId) {
      setSavingServices(true);
      try {
        const existingSvc = new Set(editEmployee?.service_ids ?? []);
        const desiredSvc = assignedServiceIds;
        const svcToAdd = [...desiredSvc].filter((id) => !existingSvc.has(id));
        const svcToRemove = [...existingSvc].filter((id) => !desiredSvc.has(id));

        const existingOut = new Set(editEmployee?.outlet_ids ?? []);
        const desiredOut = assignedOutletIds;
        const outToAdd = [...desiredOut].filter((id) => !existingOut.has(id));
        const outToRemove = [...existingOut].filter((id) => !desiredOut.has(id));

        await Promise.all([
          ...svcToAdd.map((sid) => api.post(`/employees/${empId}/services/${sid}`)),
          ...svcToRemove.map((sid) => api.delete(`/employees/${empId}/services/${sid}`)),
          ...outToAdd.map((oid) => api.post(`/employees/${empId}/outlets/${oid}`)),
          ...outToRemove.map((oid) => api.delete(`/employees/${empId}/outlets/${oid}`)),
        ]);
      } finally {
        setSavingServices(false);
      }
    }

    setSheetOpen(false);
    setEditEmployee(null);
    setName(""); setEmail(""); setPhone("");
    setAssignedServiceIds(new Set());
    setAssignedOutletIds(new Set());
    await fetchEmployees();
  }

  function openEdit(emp: Employee) {
    setEditEmployee(emp);
    setName(emp.name); setEmail(emp.email); setPhone(emp.phone || "");
    setAssignedServiceIds(new Set(emp.service_ids));
    setAssignedOutletIds(new Set(emp.outlet_ids));
    setLeaveFromDate(""); setLeaveToDate(""); setLeaveType("annual_leave"); setLeaveNotes("");
    fetchLeaves(emp.id);
    setSheetOpen(true);
  }

  async function fetchLeaves(empId: string) {
    setLeavesLoading(true);
    try {
      const res = await api.get<EmployeeLeave[]>(`/employees/${empId}/leave`);
      setLeaves(res.data ?? []);
    } catch {
      setLeaves([]);
    } finally {
      setLeavesLoading(false);
    }
  }

  async function addLeave() {
    if (!editEmployee || !leaveFromDate || !leaveToDate) return;
    await api.post(`/employees/${editEmployee.id}/leave`, {
      from_date: leaveFromDate,
      to_date: leaveToDate,
      leave_type: leaveType,
      notes: leaveNotes || null,
    });
    setLeaveFromDate(""); setLeaveToDate(""); setLeaveType("annual_leave"); setLeaveNotes("");
    await fetchLeaves(editEmployee.id);
  }

  async function deleteLeave(leaveId: string) {
    if (!editEmployee) return;
    setConfirmState({
      open: true,
      message: "This will permanently remove the leave record.",
      onConfirm: async () => {
        await api.delete(`/employees/${editEmployee.id}/leave/${leaveId}`);
        await fetchLeaves(editEmployee.id);
      },
    });
  }

  function openCreate() {
    setEditEmployee(null);
    setName(""); setEmail(""); setPhone("");
    setAssignedServiceIds(new Set());
    setAssignedOutletIds(new Set());
    setSheetOpen(true);
  }

  function toggleService(id: string) {
    setAssignedServiceIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id); else next.add(id);
      return next;
    });
  }

  async function toggleActive(emp: Employee) {
    if (emp.is_active) {
      await api.delete(`/employees/${emp.id}`);
    } else {
      await api.post(`/employees/${emp.id}/reactivate`);
    }
    await fetchEmployees();
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Employees</h1>
        <Button size="lg" onClick={openCreate}>Add Employee</Button>
      </div>
      <div className="mb-4">
        <Input
          placeholder="Search by name, email, or phone..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
        />
      </div>
      {displayedEmployees.length === 0 && !isLoading ? (
        <p className="text-sm text-gray-500">No employees found.</p>
      ) : (
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Name</TableHead>
            <TableHead>Email</TableHead>
            <TableHead>Phone</TableHead>
            <TableHead>Status</TableHead>
            <TableHead>Linked</TableHead>
            <TableHead>Services</TableHead>
            {!hideOutletColumn && <TableHead>Outlets</TableHead>}
            <TableHead></TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {isLoading ? (
            Array.from({ length: 5 }).map((_, i) => (
              <TableRow key={i}>
                <TableCell colSpan={hideOutletColumn ? 7 : 8}>
                  <Skeleton className="h-10 w-full" />
                </TableCell>
              </TableRow>
            ))
          ) : displayedEmployees.length === 0 ? (
            <TableRow>
              <TableCell colSpan={hideOutletColumn ? 7 : 8} className="py-12 text-center">
                <div className="flex flex-col items-center gap-3 text-muted-foreground">
                  <Users className="size-10 opacity-40" />
                  <div>
                    <p className="font-medium">No employees found</p>
                    <p className="text-sm">Try adjusting your search or add a new employee</p>
                  </div>
                </div>
              </TableCell>
            </TableRow>
          ) : (
          displayedEmployees.map((emp) => (
            <TableRow key={emp.id} className={`cursor-pointer hover:bg-muted/50${!emp.is_active ? " opacity-50" : ""}`} onClick={() => openEdit(emp)}>
              <TableCell className="font-medium">{emp.name}</TableCell>
              <TableCell>{emp.email}</TableCell>
              <TableCell>{emp.phone || "-"}</TableCell>
              <TableCell>
                <Badge variant={emp.is_active ? "status-active" : "status-cancelled"}>
                  {emp.is_active ? "Active" : "Inactive"}
                </Badge>
              </TableCell>
              <TableCell>
                {emp.linked ? (
                  <Badge variant="linked">Linked</Badge>
                ) : (
                  <span className="text-muted-foreground">-</span>
                )}
              </TableCell>
              <TableCell>{emp.service_ids.length} assigned</TableCell>
              {!hideOutletColumn && (
                <TableCell>
                  {emp.outlet_ids.length === 0 ? (
                    <span className="text-muted-foreground">-</span>
                  ) : emp.outlet_ids.length === 1 ? (
                    <Badge variant="outline">
                      {allOutlets.find((o) => o.id === emp.outlet_ids[0])?.name ?? emp.outlet_ids[0]}
                    </Badge>
                  ) : (
                    <div className="group relative inline-block">
                      <Badge variant="outline" className="cursor-default">
                        {emp.outlet_ids.length} outlets
                      </Badge>
                      <div className="pointer-events-none absolute left-0 top-full z-50 mt-1 hidden w-max max-w-xs rounded-md border border-border bg-card px-3 py-2 shadow-lg group-hover:block">
                        <ul className="space-y-1 text-xs text-foreground">
                          {emp.outlet_ids.map((oid) => (
                            <li key={oid}>
                              {allOutlets.find((o) => o.id === oid)?.name ?? oid}
                            </li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  )}
                </TableCell>
              )}
              <TableCell onClick={(e) => e.stopPropagation()}>
                {!emp.is_active && (
                  <Button variant="ghost" size="sm" onClick={() => toggleActive(emp)}>Reactivate</Button>
                )}
              </TableCell>
            </TableRow>
          ))
          )}
        </TableBody>
      </Table>
      )}

      <Dialog open={sheetOpen} onClose={() => setSheetOpen(false)} className="!w-[90vw] !max-w-[90vw] max-h-[90vh] overflow-y-auto !pt-8">
        <form onSubmit={handleSubmit} className="space-y-5">
          {/* Row 1: Name / Email / Phone */}
          <div className="grid grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">Name</label>
              <Input value={name} onChange={(e) => setName(e.target.value)} required />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Email</label>
              <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Phone</label>
              <Input value={phone} onChange={(e) => setPhone(e.target.value)} />
            </div>
          </div>

          {/* Row 2: Services + Outlets side by side */}
          <div className={`grid gap-4 ${hideOutletAssignment ? "grid-cols-1" : "grid-cols-2"}`}>
            <div>
              <label className="block text-sm font-medium mb-2">Assigned Services</label>
              <div className="space-y-2 max-h-48 overflow-y-auto rounded-md border border-gray-200 p-2">
                {allServices.length === 0 && (
                  <p className="text-sm text-gray-400 px-1">No services available</p>
                )}
                {allServices.map((svc) => (
                  <label key={svc.id} className="flex items-center gap-2 cursor-pointer hover:bg-gray-50 rounded px-1 py-0.5">
                    <input
                      type="checkbox"
                      checked={assignedServiceIds.has(svc.id)}
                      onChange={() => toggleService(svc.id)}
                      className="h-4 w-4 rounded border-gray-300 text-gray-900"
                    />
                    <span className="text-sm">{svc.name}</span>
                  </label>
                ))}
              </div>
            </div>

            {!hideOutletAssignment && (
              <div>
                <label className="block text-sm font-medium mb-2">Outlet Assignments</label>
                <div className="space-y-2 max-h-48 overflow-y-auto rounded-md border border-gray-200 p-2">
                  {allOutlets.length === 0 && (
                    <p className="text-sm text-gray-400 px-1">No outlets available</p>
                  )}
                  {allOutlets.map((outlet) => (
                    <label key={outlet.id} className="flex items-center gap-2 cursor-pointer hover:bg-gray-50 rounded px-1 py-0.5">
                      <input
                        type="checkbox"
                        checked={assignedOutletIds.has(outlet.id)}
                        onChange={() => {
                          setAssignedOutletIds((prev) => {
                            const next = new Set(prev);
                            if (next.has(outlet.id)) next.delete(outlet.id);
                            else next.add(outlet.id);
                            return next;
                          });
                        }}
                        className="h-4 w-4 rounded border-gray-300 text-gray-900"
                      />
                      <span className="text-sm">{outlet.name}</span>
                    </label>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Leave Management (only when editing) */}
          {editEmployee && (
            <div className="border-t pt-4">
              <h3 className="text-sm font-semibold text-gray-500 mb-3">Leave Records</h3>
              <div className="grid grid-cols-2 gap-4">
                {/* Add Leave Form */}
                <div className="space-y-2 p-3 border rounded-md border-gray-200">
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="block text-xs text-gray-500 mb-0.5">From</label>
                      <input
                        type="date"
                        className="h-10 rounded-md border border-gray-300 px-3 text-sm w-full focus:outline-none focus:ring-2 focus:ring-gray-500"
                        value={leaveFromDate}
                        onChange={(e) => setLeaveFromDate(e.target.value)}
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-gray-500 mb-0.5">To</label>
                      <input
                        type="date"
                        className="h-10 rounded-md border border-gray-300 px-3 text-sm w-full focus:outline-none focus:ring-2 focus:ring-gray-500"
                        value={leaveToDate}
                        onChange={(e) => setLeaveToDate(e.target.value)}
                      />
                    </div>
                  </div>
                  <div>
                    <label className="block text-xs text-gray-500 mb-0.5">Type</label>
                    <select
                      className="h-10 rounded-md border border-gray-300 px-3 text-sm w-full focus:outline-none focus:ring-2 focus:ring-gray-500"
                      value={leaveType}
                      onChange={(e) => setLeaveType(e.target.value)}
                    >
                      {LEAVE_TYPE_OPTIONS.map((o) => (
                        <option key={o.value} value={o.value}>{o.label}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs text-gray-500 mb-0.5">Notes (optional)</label>
                    <Input
                      value={leaveNotes}
                      onChange={(e) => setLeaveNotes(e.target.value)}
                      placeholder="Optional notes"
                    />
                  </div>
                  <Button type="button" variant="outline" className="w-full text-sm" onClick={addLeave}>
                    Add Leave
                  </Button>
                </div>

                {/* Leave List */}
                <div>
                  {leavesLoading ? (
                    <div className="space-y-2">
                      <Skeleton className="h-8 w-full" />
                      <Skeleton className="h-8 w-full" />
                      <Skeleton className="h-8 w-3/4" />
                    </div>
                  ) : leaves.length === 0 ? (
                    <p className="text-sm text-gray-400">No leave records</p>
                  ) : (
                    <ul className="space-y-1">
                      {leaves.map((lv) => (
                        <li key={lv.id} className="flex items-center justify-between text-sm">
                          <span>
                            {lv.from_date} → {lv.to_date}{" "}
                            <Badge variant="warning">{leaveTypeLabel(lv.leave_type)}</Badge>
                          </span>
                          <Button variant="ghost" size="sm" onClick={() => deleteLeave(lv.id)}>
                            ✕
                          </Button>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            </div>
          )}

          {/* Actions */}
          <div className="flex gap-3 pt-2">
            <Button type="submit" className="flex-1" disabled={savingServices}>
              {editEmployee ? "Update" : "Create"}
            </Button>
            {editEmployee?.is_active && (
              <Button
                type="button"
                variant="destructive"
                onClick={async () => {
                  await toggleActive(editEmployee);
                  setSheetOpen(false);
                }}
              >
                Deactivate
              </Button>
            )}
          </div>
        </form>
      </Dialog>

      <AlertDialog open={confirmState.open} onOpenChange={(v) => !v && setConfirmState((s) => ({ ...s, open: false }))}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Leave Record</AlertDialogTitle>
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
