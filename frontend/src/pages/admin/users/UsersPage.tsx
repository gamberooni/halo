import { toast } from "sonner";
import { useState, useEffect, useCallback, type FormEvent } from "react";
import { Shield, MoreHorizontal } from "lucide-react";
import api from "../../../api/axios-instance";
import { RequireRole } from "../../../lib/auth";
import { COPY_FEEDBACK_DURATION_MS } from "../../../lib/constants";
import {
  Button,
  Input,
  Badge,
  Sheet,
  Dialog,
  Skeleton,
  Table,
  TableHeader,
  TableBody,
  TableRow,
  TableHead,
  TableCell,
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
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

const ROLE_OPTIONS = [
  { value: "staff",        label: "Staff" },
  { value: "outlet_admin", label: "Outlet Admin" },
  { value: "admin",        label: "Admin" },
];

const ROLE_VARIANTS: Record<string, "role-admin" | "role-outlet" | "role-staff"> = {
  admin:        "role-admin",
  outlet_admin: "role-outlet",
  staff:        "role-staff",
};

function generatePassword(): string {
  const chars = "ABCDEFGHJKMNPQRSTUVWXYZabcdefghjkmnpqrstuvwxyz23456789!@#$%";
  const array = new Uint32Array(14);
  crypto.getRandomValues(array);
  return Array.from(array, (v) => chars[v % chars.length]).join("");
}

async function copyToClipboard(text: string) {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const el = document.createElement("textarea");
    el.value = text;
    el.style.position = "fixed";
    el.style.left = "-9999px";
    document.body.appendChild(el);
    el.select();
    document.body.removeChild(el);
    await navigator.clipboard.writeText(text).catch(() => {});
  }
}

function PasswordField({
  value,
  onChange,
  placeholder = "Password",
}: {
  value: string;
  onChange: (v: string) => void;
  placeholder?: string;
}) {
  const [copied, setCopied] = useState(false);
  const [show, setShow] = useState(false);

  function handleGenerate() {
    onChange(generatePassword());
    setShow(true);
  }

  async function handleCopy() {
    if (!value) return;
    await copyToClipboard(value);
    setCopied(true);
    setTimeout(() => setCopied(false), COPY_FEEDBACK_DURATION_MS);
  }

  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex gap-2">
        <div className="relative flex-1">
          <Input
            type={show ? "text" : "password"}
            value={value}
            onChange={(e) => onChange(e.target.value)}
            placeholder={placeholder}
            required
          />
        </div>
        <button
          type="button"
          onClick={() => setShow((v) => !v)}
          className="h-9 px-3 rounded-lg border border-input text-xs text-muted-foreground hover:bg-muted"
          title={show ? "Hide password" : "Show password"}
        >
          {show ? "Hide" : "Show"}
        </button>
      </div>
      <div className="flex gap-2">
        <button
          type="button"
          onClick={handleGenerate}
          className="h-8 px-3 rounded-lg border border-input text-xs font-medium text-foreground hover:bg-muted"
        >
          Generate password
        </button>
        {value && (
          <button
            type="button"
            onClick={handleCopy}
            className="h-8 px-3 rounded-lg border border-input text-xs font-medium text-foreground hover:bg-muted"
          >
            {copied ? "Copied!" : "Copy"}
          </button>
        )}
      </div>
    </div>
  );
}

export default function UsersPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [confirmState, setConfirmState] = useState<{ open: boolean; message: string; onConfirm: () => void }>({ open: false, message: "", onConfirm: () => {} });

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

  // Reset password flow — 3 stages: "confirm" → "result" → closed
  type ResetStage = "confirm" | "result";
  const [resetUser, setResetUser] = useState<User | null>(null);
  const [resetStage, setResetStage] = useState<ResetStage>("confirm");
  const [resetPassword, setResetPassword] = useState("");
  const [resetCopied, setResetCopied] = useState(false);

  const fetchUsers = useCallback(async () => {
    setIsLoading(true);
    try {
      const res = await api.get("/admin/users");
      setUsers(res.data);
    } catch {
      toast.error("Failed to load users");
    } finally {
      setIsLoading(false);
    }
  }, []);

  const fetchEmployees = useCallback(async () => {
    const res = await api.get("/employees", { params: { include_inactive: false } });
    setEmployees(res.data);
  }, []);

  useEffect(() => {
    fetchUsers();
    fetchEmployees();
  }, []);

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
    setEmail(""); setPassword(""); setRole("staff"); setEmployeeId("");
    await fetchUsers();
    await fetchEmployees();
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
      const newEmpId = editEmployeeId || null;
      if (newEmpId !== selectedUser.employee_id) payload.employee_id = newEmpId;
      if (Object.keys(payload).length === 0) {
        setEditError("No changes to save.");
        return;
      }
      await api.patch(`/admin/users/${selectedUser.id}`, payload);
      setEditSheetOpen(false);
      setSelectedUser(null);
      await fetchUsers();
      await fetchEmployees();
    } catch (err: unknown) {
      const axiosErr = err as { response?: { data?: { detail?: string } } };
      const detail = axiosErr.response?.data?.detail;
      setEditError(typeof detail === "string" ? detail : "Update failed");
    }
  }

  async function handleDeactivate(userId: string) {
    setConfirmState({
      open: true,
      message: "Deactivate this user? They will no longer be able to log in.",
      onConfirm: async () => {
        await api.delete(`/admin/users/${userId}`);
        setEditSheetOpen(false);
        setSelectedUser(null);
        await fetchUsers();
        await fetchEmployees();
      },
    });
  }

  async function handleReactivate(userId: string) {
    await api.post(`/admin/users/${userId}/reactivate`);
    setEditSheetOpen(false);
    setSelectedUser(null);
    await fetchUsers();
    await fetchEmployees();
  }

  function openResetConfirm(user: User) {
    setResetUser(user);
    setResetStage("confirm");
    setResetPassword("");
    setResetCopied(false);
  }

  async function handleConfirmReset() {
    if (!resetUser) return;
    const pwd = generatePassword();
    await api.post(`/admin/users/${resetUser.id}/reset-password`, {
      new_password: pwd,
    });
    setResetPassword(pwd);
    setResetStage("result");
    await fetchUsers();
  }

  async function handleCopyResetPassword() {
    await copyToClipboard(resetPassword);
    setResetCopied(true);
    setTimeout(() => setResetCopied(false), COPY_FEEDBACK_DURATION_MS);
  }

  return (
    <RequireRole role="admin">
      <div>
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-2xl font-bold">User Management</h1>
          <Button
            size="lg"
            onClick={() => {
              setEmail(""); setPassword(""); setRole("staff"); setEmployeeId("");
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
            ) : users.length === 0 ? (
              <TableRow>
                <TableCell colSpan={6} className="py-12 text-center">
                  <div className="flex flex-col items-center gap-3 text-muted-foreground">
                    <Shield className="size-10 opacity-40" />
                    <div>
                      <p className="font-medium">No users found</p>
                      <p className="text-sm">Create a user to grant admin access</p>
                    </div>
                  </div>
                </TableCell>
              </TableRow>
            ) : (
            users.map((u) => (
              <TableRow key={u.id} className={!u.is_active ? "opacity-50" : ""}>
                <TableCell className="font-medium">{u.email}</TableCell>
                <TableCell>
                  <Badge variant={ROLE_VARIANTS[u.role] ?? "secondary"}>
                    {ROLE_OPTIONS.find((r) => r.value === u.role)?.label ?? u.role}
                  </Badge>
                </TableCell>
                <TableCell>
                  {u.employee_name ? (
                    <Badge variant="linked">{u.employee_name}</Badge>
                  ) : (
                    <span className="text-muted-foreground">—</span>
                  )}
                </TableCell>
                <TableCell>
                  <Badge variant={u.is_active ? "status-active" : "status-cancelled"}>
                    {u.is_active ? "Active" : "Inactive"}
                  </Badge>
                </TableCell>
                <TableCell>
                  {u.must_change_password ? (
                    <Badge variant="warning">Must Change</Badge>
                  ) : (
                    <span className="text-muted-foreground">—</span>
                  )}
                </TableCell>
                 <TableCell>
                   <Button variant="ghost" size="icon" className="size-8" onClick={() => openEdit(u)}>
                      <MoreHorizontal className="size-4" />
                    </Button>
                 </TableCell>
              </TableRow>
            ))
            )}
          </TableBody>
        </Table>

        {/* Create user sheet */}
        <Sheet open={sheetOpen} onClose={() => setSheetOpen(false)} title="Add User">
          <form onSubmit={handleCreate} className="flex flex-col gap-4">
            <div>
              <label className="block text-sm font-medium mb-1.5">Email</label>
              <Input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1.5">Password</label>
              <PasswordField value={password} onChange={setPassword} />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1.5">Role</label>
              <select
                value={role}
                onChange={(e) => setRole(e.target.value)}
                className="h-9 w-full rounded-lg border border-input bg-background px-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
              >
                {ROLE_OPTIONS.map((r) => (
                  <option key={r.value} value={r.value}>{r.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1.5">
                Linked Employee{" "}
                {role === "outlet_admin" && (
                  <span className="text-destructive">*</span>
                )}
                {role !== "outlet_admin" && (
                  <span className="text-muted-foreground font-normal">(optional)</span>
                )}
              </label>
              <select
                value={employeeId}
                onChange={(e) => setEmployeeId(e.target.value)}
                required={role === "outlet_admin"}
                className="h-9 w-full rounded-lg border border-input bg-background px-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
              >
                <option value="">None</option>
                {availableEmployeesFor(null).map((emp) => (
                  <option key={emp.id} value={emp.id}>{emp.name}</option>
                ))}
              </select>
              {role === "outlet_admin" && !employeeId && (
                <p className="text-xs text-amber-600 mt-1">
                  Outlet Admin must be linked to an employee — outlet access is derived from their employee record.
                </p>
              )}
              {role === "staff" && (
                <p className="text-xs text-muted-foreground mt-1">
                  Linking a staff account restricts their appointment view to their own schedule.
                </p>
              )}
            </div>
            <Button
              type="submit"
              className="w-full"
              disabled={role === "outlet_admin" && !employeeId}
            >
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
          <form onSubmit={handleEdit} className="flex flex-col gap-4">
            {editError && (
              <p className="text-sm text-destructive bg-destructive/10 p-2 rounded-lg">{editError}</p>
            )}
            <div>
              <label className="block text-sm font-medium mb-1.5">Role</label>
              <select
                value={editRole}
                onChange={(e) => setEditRole(e.target.value)}
                className="h-9 w-full rounded-lg border border-input bg-background px-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
              >
                {ROLE_OPTIONS.map((r) => (
                  <option key={r.value} value={r.value}>{r.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1.5">
                Linked Employee{" "}
                {editRole === "outlet_admin" ? (
                  <span className="text-destructive">*</span>
                ) : (
                  <span className="text-muted-foreground font-normal">(optional)</span>
                )}
              </label>
              <select
                value={editEmployeeId}
                onChange={(e) => setEditEmployeeId(e.target.value)}
                required={editRole === "outlet_admin"}
                className="h-9 w-full rounded-lg border border-input bg-background px-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
              >
                <option value="">None (unlinked)</option>
                {availableEmployeesFor(selectedUser?.employee_id ?? null).map((emp) => (
                  <option key={emp.id} value={emp.id}>{emp.name}</option>
                ))}
              </select>
              {editRole === "outlet_admin" && !editEmployeeId && (
                <p className="text-xs text-amber-600 mt-1">
                  Outlet Admin must be linked to an employee.
                </p>
              )}
            </div>
            <Button
              type="submit"
              className="w-full"
              disabled={editRole === "outlet_admin" && !editEmployeeId}
            >
              Save Changes
            </Button>
          </form>

          {/* Reset Password */}
          {selectedUser && (
            <>
              <hr className="border-border my-2" />
              <div className="flex flex-col gap-2">
                <p className="text-sm font-medium">Reset Password</p>
                <p className="text-xs text-muted-foreground">Generates a new password. The user must change it on next login.</p>
                <Button
                  variant="outline"
                  className="w-full"
                  onClick={() => openResetConfirm(selectedUser)}
                >
                  Reset Password
                </Button>
              </div>
            </>
          )}

          {/* Deactivate / Reactivate */}
          {selectedUser && (
            <>
              <hr className="border-border my-2" />
              {selectedUser.is_active ? (
                <Button
                  variant="destructive"
                  className="w-full"
                  onClick={() => handleDeactivate(selectedUser.id)}
                >
                  Deactivate User
                </Button>
              ) : (
                <Button
                  variant="outline"
                  className="w-full"
                  onClick={() => handleReactivate(selectedUser.id)}
                >
                  Reactivate User
                </Button>
              )}
            </>
          )}
        </Sheet>

        {/* Reset password — confirmation dialog */}
        {resetUser && resetStage === "confirm" && (
          <Dialog
            open={true}
            onClose={() => setResetUser(null)}
            title="Reset Password"
          >
            <div className="flex flex-col gap-4">
              <p className="text-sm text-foreground">
                Reset the password for{" "}
                <span className="font-semibold">{resetUser.email}</span>?
              </p>
              <p className="text-sm text-muted-foreground">
                A new password will be generated automatically. The user will be required to change it on next login.
              </p>
              <div className="flex gap-2 justify-end">
                <Button variant="outline" onClick={() => setResetUser(null)}>
                  Cancel
                </Button>
                <Button variant="destructive" onClick={handleConfirmReset}>
                  Reset Password
                </Button>
              </div>
            </div>
          </Dialog>
        )}

        {/* Reset password — result dialog */}
        {resetUser && resetStage === "result" && (
          <Dialog
            open={true}
            onClose={() => { setResetUser(null); setResetPassword(""); }}
            title="Password Reset"
          >
            <div className="flex flex-col gap-4">
              <p className="text-sm text-foreground">
                Password for <span className="font-semibold">{resetUser.email}</span> has been reset.
              </p>
              <div className="rounded-lg bg-amber-50 border border-amber-200 p-3">
                <p className="text-xs text-amber-700 font-medium mb-2">
                  This password will not be shown again. Copy it now.
                </p>
                <div className="flex items-center gap-2">
                  <code className="flex-1 text-sm font-mono bg-background border border-amber-200 rounded-lg px-3 py-2 select-all break-all">
                    {resetPassword}
                  </code>
                  <button
                    type="button"
                    onClick={handleCopyResetPassword}
                    className="shrink-0 h-9 px-3 rounded-lg border border-amber-300 bg-amber-100 text-xs font-medium text-amber-800 hover:bg-amber-200"
                  >
                    {resetCopied ? "Copied!" : "Copy"}
                  </button>
                </div>
              </div>
              <div className="flex justify-end">
                <Button
                  onClick={() => { setResetUser(null); setResetPassword(""); }}
                >
                  Done
                </Button>
              </div>
            </div>
          </Dialog>
        )}

        <AlertDialog open={confirmState.open} onOpenChange={(v) => !v && setConfirmState((s) => ({ ...s, open: false }))}>
          <AlertDialogContent>
            <AlertDialogHeader>
              <AlertDialogTitle>Deactivate User</AlertDialogTitle>
              <AlertDialogDescription>{confirmState.message}</AlertDialogDescription>
            </AlertDialogHeader>
            <AlertDialogFooter>
              <AlertDialogCancel>Cancel</AlertDialogCancel>
              <AlertDialogAction onClick={() => { confirmState.onConfirm(); setConfirmState((s) => ({ ...s, open: false })); }}>
                Deactivate
              </AlertDialogAction>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>
      </div>
    </RequireRole>
  );
}
