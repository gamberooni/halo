import { useState, useEffect, type FormEvent } from "react";
import api from "../../../api/axios-instance";
import { RequireRole } from "../../../lib/auth";
import {
  Button,
  Input,
  Badge,
  Sheet,
  Table,
  TableHeader,
  TableBody,
  TableRow,
  TableHead,
  TableCell,
} from "../../../components/ui";

interface User {
  id: string;
  email: string;
  role: string;
  employee_id: string | null;
  employee_name: string | null;
  is_active: boolean;
  must_change_password: boolean;
}

interface Employee {
  id: string;
  name: string;
  is_active: boolean;
  linked: boolean;
}

export default function UsersPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);

  // Create sheet
  const [sheetOpen, setSheetOpen] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("staff");
  const [employeeId, setEmployeeId] = useState("");

  // Edit sheet
  const [editSheetOpen, setEditSheetOpen] = useState(false);
  const [selectedUser, setSelectedUser] = useState<User | null>(null);
  const [editRole, setEditRole] = useState("staff");
  const [editEmployeeId, setEditEmployeeId] = useState("");
  const [editError, setEditError] = useState("");

  // Reset password sheet
  const [resetSheetOpen, setResetSheetOpen] = useState(false);
  const [resetUser, setResetUser] = useState<User | null>(null);
  const [newPassword, setNewPassword] = useState("");

  async function fetchUsers() {
    const res = await api.get("/admin/users");
    setUsers(res.data);
  }

  async function fetchEmployees() {
    const res = await api.get("/employees", { params: { include_inactive: false } });
    setEmployees(res.data);
  }

  useEffect(() => {
    fetchUsers();
    fetchEmployees();
  }, []);

  // Employees available for linking: active and either not yet linked,
  // or already linked to the user being edited
  function availableEmployeesFor(currentEmpId: string | null): Employee[] {
    return employees.filter(
      (e) => e.is_active && (!e.linked || e.id === currentEmpId)
    );
  }

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    await api.post("/admin/users", {
      email,
      password,
      role,
      employee_id: employeeId || null,
    });
    setSheetOpen(false);
    setEmail("");
    setPassword("");
    setRole("staff");
    setEmployeeId("");
    fetchUsers();
    fetchEmployees();
  }

  function openEdit(user: User) {
    setSelectedUser(user);
    setEditRole(user.role);
    setEditEmployeeId(user.employee_id ?? "");
    setEditError("");
    setEditSheetOpen(true);
  }

  async function handleEdit(e: FormEvent) {
    e.preventDefault();
    if (!selectedUser) return;
    setEditError("");
    try {
      const payload: Record<string, unknown> = {};
      if (editRole !== selectedUser.role) payload.role = editRole;
      // Send employee_id update: empty string means unlink (send null)
      const newEmpId = editEmployeeId || null;
      if (newEmpId !== selectedUser.employee_id) payload.employee_id = newEmpId;
      if (Object.keys(payload).length === 0) {
        setEditError("No changes to save.");
        return;
      }
      await api.patch(`/admin/users/${selectedUser.id}`, payload);
      setEditSheetOpen(false);
      setSelectedUser(null);
      fetchUsers();
      fetchEmployees();
    } catch (err: any) {
      const detail = err.response?.data?.detail;
      setEditError(typeof detail === "string" ? detail : "Update failed");
    }
  }

  async function handleDeactivate(userId: string) {
    await api.delete(`/admin/users/${userId}`);
    fetchUsers();
    fetchEmployees();
  }

  async function handleResetPassword(e: FormEvent) {
    e.preventDefault();
    if (!resetUser) return;
    await api.post(`/admin/users/${resetUser.id}/reset-password`, {
      new_password: newPassword,
    });
    setResetSheetOpen(false);
    setNewPassword("");
    setResetUser(null);
    fetchUsers();
  }

  return (
    <RequireRole role="admin">
      <div>
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-2xl font-bold">User Management</h1>
          <Button
            onClick={() => {
              setEmail("");
              setPassword("");
              setRole("staff");
              setEmployeeId("");
              setSheetOpen(true);
            }}
          >
            Add User
          </Button>
        </div>

        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Email</TableHead>
              <TableHead>Role</TableHead>
              <TableHead>Linked Employee</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Password</TableHead>
              <TableHead>Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {users.map((u) => (
              <TableRow key={u.id} className={!u.is_active ? "opacity-50" : ""}>
                <TableCell className="font-medium">{u.email}</TableCell>
                <TableCell>
                  <Badge variant={u.role === "admin" ? "default" : "secondary"}>
                    {u.role}
                  </Badge>
                </TableCell>
                <TableCell>
                  {u.employee_name ? (
                    <Badge variant="success">{u.employee_name}</Badge>
                  ) : (
                    <span className="text-gray-400">-</span>
                  )}
                </TableCell>
                <TableCell>
                  <Badge variant={u.is_active ? "success" : "destructive"}>
                    {u.is_active ? "Active" : "Inactive"}
                  </Badge>
                </TableCell>
                <TableCell>
                  {u.must_change_password && (
                    <Badge variant="destructive">Must Change</Badge>
                  )}
                </TableCell>
                <TableCell>
                  <div className="flex gap-2">
                    <Button variant="ghost" onClick={() => openEdit(u)}>
                      Edit
                    </Button>
                    <Button
                      variant="ghost"
                      onClick={() => {
                        setResetUser(u);
                        setNewPassword("");
                        setResetSheetOpen(true);
                      }}
                    >
                      Reset Password
                    </Button>
                    {u.is_active && (
                      <Button
                        variant="ghost"
                        onClick={() => handleDeactivate(u.id)}
                      >
                        Deactivate
                      </Button>
                    )}
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>

        {/* Create user sheet */}
        <Sheet
          open={sheetOpen}
          onClose={() => setSheetOpen(false)}
          title="Add User"
        >
          <form onSubmit={handleCreate} className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-1">Email</label>
              <Input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Password</label>
              <Input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Role</label>
              <select
                value={role}
                onChange={(e) => setRole(e.target.value)}
                className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm"
              >
                <option value="staff">Staff</option>
                <option value="admin">Admin</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">
                Linked Employee <span className="text-gray-400 font-normal">(optional)</span>
              </label>
              <select
                value={employeeId}
                onChange={(e) => setEmployeeId(e.target.value)}
                className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm"
              >
                <option value="">None</option>
                {availableEmployeesFor(null).map((emp) => (
                  <option key={emp.id} value={emp.id}>
                    {emp.name}
                  </option>
                ))}
              </select>
              <p className="text-xs text-gray-500 mt-1">
                Linking a staff account to an employee restricts their appointment view to their own schedule.
              </p>
            </div>
            <Button type="submit" className="w-full">
              Create
            </Button>
          </form>
        </Sheet>

        {/* Edit user sheet */}
        <Sheet
          open={editSheetOpen}
          onClose={() => setEditSheetOpen(false)}
          title={`Edit User: ${selectedUser?.email ?? ""}`}
        >
          <form onSubmit={handleEdit} className="space-y-4">
            {editError && (
              <p className="text-sm text-red-600 bg-red-50 p-2 rounded">{editError}</p>
            )}
            <div>
              <label className="block text-sm font-medium mb-1">Role</label>
              <select
                value={editRole}
                onChange={(e) => setEditRole(e.target.value)}
                className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm"
              >
                <option value="staff">Staff</option>
                <option value="admin">Admin</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Linked Employee</label>
              <select
                value={editEmployeeId}
                onChange={(e) => setEditEmployeeId(e.target.value)}
                className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm"
              >
                <option value="">None (unlinked)</option>
                {availableEmployeesFor(selectedUser?.employee_id ?? null).map((emp) => (
                  <option key={emp.id} value={emp.id}>
                    {emp.name}
                  </option>
                ))}
              </select>
              <p className="text-xs text-gray-500 mt-1">
                Only active, unlinked employees are shown. Select "None" to unlink.
              </p>
            </div>
            <Button type="submit" className="w-full">
              Save Changes
            </Button>
          </form>
        </Sheet>

        {/* Reset password sheet */}
        <Sheet
          open={resetSheetOpen}
          onClose={() => setResetSheetOpen(false)}
          title={`Reset Password: ${resetUser?.email ?? ""}`}
        >
          <form onSubmit={handleResetPassword} className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-1">
                New Password
              </label>
              <Input
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                required
              />
            </div>
            <Button type="submit" className="w-full">
              Reset Password
            </Button>
          </form>
        </Sheet>
      </div>
    </RequireRole>
  );
}
