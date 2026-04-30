import { useState, useEffect, useMemo, type FormEvent } from "react";
import Fuse from "fuse.js";
import api from "../../../api/axios-instance";
import { Button, Input, Badge, Sheet, Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "../../../components/ui";

interface Employee {
  id: string;
  name: string;
  email: string;
  phone: string | null;
  is_active: boolean;
  linked: boolean;
  service_ids: string[];
}

interface Service {
  id: string;
  name: string;
}

export default function EmployeesPage() {
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [allServices, setAllServices] = useState<Service[]>([]);
  const [sheetOpen, setSheetOpen] = useState(false);
  const [editEmployee, setEditEmployee] = useState<Employee | null>(null);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [assignedServiceIds, setAssignedServiceIds] = useState<Set<string>>(new Set());
  const [savingServices, setSavingServices] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");

  const fuse = useMemo(
    () => new Fuse(employees, { keys: ["name", "email", "phone"], threshold: 0.3 }),
    [employees],
  );
  const displayedEmployees = searchQuery ? fuse.search(searchQuery).map((r) => r.item) : employees;

  async function fetchEmployees() {
    const res = await api.get("/employees", { params: { include_inactive: true } });
    setEmployees(res.data);
  }

  async function fetchServices() {
    const res = await api.get("/services");
    setAllServices(res.data);
  }

  useEffect(() => {
    fetchEmployees();
    fetchServices();
  }, []);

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
        const existing = new Set(editEmployee?.service_ids ?? []);
        const desired = assignedServiceIds;
        const toAdd = [...desired].filter((id) => !existing.has(id));
        const toRemove = [...existing].filter((id) => !desired.has(id));
        await Promise.all([
          ...toAdd.map((sid) => api.post(`/employees/${empId}/services/${sid}`)),
          ...toRemove.map((sid) => api.delete(`/employees/${empId}/services/${sid}`)),
        ]);
      } finally {
        setSavingServices(false);
      }
    }

    setSheetOpen(false);
    setEditEmployee(null);
    setName(""); setEmail(""); setPhone("");
    setAssignedServiceIds(new Set());
    fetchEmployees();
  }

  function openEdit(emp: Employee) {
    setEditEmployee(emp);
    setName(emp.name); setEmail(emp.email); setPhone(emp.phone || "");
    setAssignedServiceIds(new Set(emp.service_ids));
    setSheetOpen(true);
  }

  function openCreate() {
    setEditEmployee(null);
    setName(""); setEmail(""); setPhone("");
    setAssignedServiceIds(new Set());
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
    fetchEmployees();
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Employees</h1>
        <Button onClick={openCreate}>Add Employee</Button>
      </div>
      <div className="mb-4">
        <Input
          placeholder="Search by name, email, or phone..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
        />
      </div>
      {displayedEmployees.length === 0 ? (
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
            <TableHead>Actions</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {displayedEmployees.map((emp) => (
            <TableRow key={emp.id} className={!emp.is_active ? "opacity-50" : ""}>
              <TableCell className="font-medium">{emp.name}</TableCell>
              <TableCell>{emp.email}</TableCell>
              <TableCell>{emp.phone || "-"}</TableCell>
              <TableCell>
                <Badge variant={emp.is_active ? "success" : "destructive"}>
                  {emp.is_active ? "Active" : "Inactive"}
                </Badge>
              </TableCell>
              <TableCell>
                {emp.linked ? (
                  <Badge variant="default">Linked</Badge>
                ) : (
                  <span className="text-gray-400">-</span>
                )}
              </TableCell>
              <TableCell>{emp.service_ids.length} assigned</TableCell>
              <TableCell>
                <div className="flex gap-2">
                  <Button variant="ghost" onClick={() => openEdit(emp)}>Edit</Button>
                  {!emp.is_active && (
                    <Button variant="ghost" onClick={() => toggleActive(emp)}>Reactivate</Button>
                  )}
                </div>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
      )}

      <Sheet open={sheetOpen} onClose={() => setSheetOpen(false)} title={editEmployee ? "Edit Employee" : "Add Employee"}>
        <form onSubmit={handleSubmit} className="space-y-4">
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

          <Button type="submit" className="w-full" disabled={savingServices}>
            {editEmployee ? "Update" : "Create"}
          </Button>
          {editEmployee?.is_active && (
            <Button
              type="button"
              variant="destructive"
              className="w-full"
              onClick={async () => {
                await toggleActive(editEmployee);
                setSheetOpen(false);
              }}
            >
              Deactivate
            </Button>
          )}
        </form>
      </Sheet>
    </div>
  );
}
