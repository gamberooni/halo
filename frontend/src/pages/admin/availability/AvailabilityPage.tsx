import { useState, useEffect, lazy, Suspense, type FormEvent } from "react";
import api from "../../../api/axios-instance";
import { Button, Input, Badge, Sheet, Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "../../../components/ui";
import { extractApiError } from "../../../lib/utils";
import { GLOBAL_RULE_KEY } from "../../../lib/constants";

const ScheduleCalendar = lazy(() => import("./ScheduleCalendar"));
import type { ServiceRef } from "../../../types/models";

interface Rule {
  id: string;
  day_of_week: number;
  start_time: string;
  end_time: string;
  employee_id: string | null;
  service_ids: string[];
}

interface Employee {
  id: string;
  name: string;
  is_active: boolean;
  service_ids: string[];
}

const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const TABS = ["Rules", "Calendar"] as const;

export default function AvailabilityPage({ outletId }: { outletId?: string } = {}) {
  const [activeTab, setActiveTab] = useState<string>("Rules");
  const [rules, setRules] = useState<Rule[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [employeesLoaded, setEmployeesLoaded] = useState(false);
  const [allServices, setAllServices] = useState<ServiceRef[]>([]);

  // Add-rule form state
  const [selectedEmployeeId, setSelectedEmployeeId] = useState<string>("");
  const [day, setDay] = useState(0);
  const [start, setStart] = useState("09:00");
  const [end, setEnd] = useState("18:00");
  const [assignedServiceIds, setAssignedServiceIds] = useState<Set<string>>(new Set());
  const [addError, setAddError] = useState<string | null>(null);

  // Edit sheet state
  const [editRule, setEditRule] = useState<Rule | null>(null);
  const [editDay, setEditDay] = useState(0);
  const [editStart, setEditStart] = useState("09:00");
  const [editEnd, setEditEnd] = useState("18:00");
  const [editServiceIds, setEditServiceIds] = useState<Set<string>>(new Set());
  const [editError, setEditError] = useState<string | null>(null);

  async function fetchRules() {
    const res = await api.get("/availability/rules");
    let allRules: Rule[] = Array.isArray(res.data) ? res.data : [];

    // In outlet view: show only global rules + rules for this outlet's employees
    if (outletId && employees.length > 0) {
      const outletEmployeeIds = new Set(employees.map((e) => e.id));
      allRules = allRules.filter(
        (r) => r.employee_id === null || outletEmployeeIds.has(r.employee_id)
      );
    }

    setRules(allRules);
  }

  useEffect(() => {
    setEmployeesLoaded(false);
    const empParams: Record<string, string | boolean> = { include_inactive: false };
    if (outletId) empParams.outlet_id = outletId;
    api.get("/employees", { params: empParams }).then((r) => {
      setEmployees(r.data);
      setEmployeesLoaded(true);
    });
    api.get("/services").then((r) => setAllServices(r.data));
  }, [outletId]);

  // Fetch rules after employees are loaded so outlet filtering can use their IDs
  useEffect(() => {
    if (outletId && !employeesLoaded) return;
    fetchRules();
  }, [outletId, employeesLoaded]);

  // ── Add form helpers ──────────────────────────────────────────────────────

  const selectedEmployee = employees.find((e) => e.id === selectedEmployeeId) ?? null;
  const employeeServices = selectedEmployee
    ? allServices.filter((s) => selectedEmployee.service_ids.includes(s.id))
    : [];

  const allChecked = employeeServices.length > 0 && employeeServices.every((s) => assignedServiceIds.has(s.id));
  const someChecked = employeeServices.some((s) => assignedServiceIds.has(s.id));

  function onEmployeeChange(id: string) {
    setSelectedEmployeeId(id);
    setAssignedServiceIds(new Set());
  }

  function toggleService(id: string) {
    setAssignedServiceIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id); else next.add(id);
      return next;
    });
  }

  function toggleAll() {
    if (allChecked) {
      setAssignedServiceIds(new Set());
    } else {
      setAssignedServiceIds(new Set(employeeServices.map((s) => s.id)));
    }
  }

  async function handleAdd(e: FormEvent) {
    e.preventDefault();
    setAddError(null);
    try {
      await api.post("/availability/rules", {
        day_of_week: day,
        start_time: start,
        end_time: end,
        employee_id: selectedEmployeeId || null,
        service_ids: selectedEmployeeId ? Array.from(assignedServiceIds) : [],
      });
      setAssignedServiceIds(new Set());
      await fetchRules();
    } catch (err: unknown) {
      const msg = extractApiError(err, "Failed to add rule. Please try again.");
      setAddError(msg);
    }
  }

  // ── Edit sheet helpers ────────────────────────────────────────────────────

  const editEmployee = editRule ? employees.find((e) => e.id === editRule.employee_id) ?? null : null;
  const editEmployeeServices = editEmployee
    ? allServices.filter((s) => editEmployee.service_ids.includes(s.id))
    : [];

  const editAllChecked = editEmployeeServices.length > 0 && editEmployeeServices.every((s) => editServiceIds.has(s.id));
  const editSomeChecked = editEmployeeServices.some((s) => editServiceIds.has(s.id));

  function openEdit(r: Rule) {
    setEditRule(r);
    setEditDay(r.day_of_week);
    setEditStart(r.start_time);
    setEditEnd(r.end_time);
    setEditServiceIds(new Set(r.service_ids));
    setEditError(null);
  }

  function closeEdit() {
    setEditRule(null);
    setEditError(null);
  }

  function toggleEditService(id: string) {
    setEditServiceIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id); else next.add(id);
      return next;
    });
  }

  function toggleEditAll() {
    if (editAllChecked) {
      setEditServiceIds(new Set());
    } else {
      setEditServiceIds(new Set(editEmployeeServices.map((s) => s.id)));
    }
  }

  async function handleDelete() {
    if (!editRule) return;
    await api.delete(`/availability/rules/${editRule.id}`);
    closeEdit();
    await fetchRules();
  }

  // ── Derived display data ──────────────────────────────────────────────────

  const employeeMap = Object.fromEntries(employees.map((e) => [e.id, e.name]));
  const serviceMap = Object.fromEntries(allServices.map((s) => [s.id, s.name]));

  const grouped = rules.reduce((acc, r) => {
    const key = r.employee_id ?? GLOBAL_RULE_KEY;
    if (!acc[key]) acc[key] = [];
    acc[key].push(r);
    return acc;
  }, {} as Record<string, Rule[]>);

  const sortedKeys = Object.keys(grouped).sort((a, b) => {
    if (a === GLOBAL_RULE_KEY) return 1;
    if (b === GLOBAL_RULE_KEY) return -1;
    return (employeeMap[a] ?? a).localeCompare(employeeMap[b] ?? b);
  });

  const [expandedGroups, setExpandedGroups] = useState<Set<string>>(new Set());

  function toggleGroup(key: string) {
    setExpandedGroups((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key); else next.add(key);
      return next;
    });
  }

  const selectClass = "h-9 rounded-md border border-input bg-background px-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring";

  return (
    <div>
      <div className="flex items-center gap-4 mb-6">
        <h1 className="text-2xl font-bold">Availability</h1>
        <div className="flex gap-1 bg-muted rounded-lg p-1">
          {TABS.map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`px-4 py-1.5 text-sm font-medium rounded-md transition-colors ${
                activeTab === tab
                  ? "bg-background text-foreground shadow-sm"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              {tab}
            </button>
          ))}
        </div>
      </div>

      {activeTab === "Calendar" && (
        <Suspense fallback={<div className="text-sm text-gray-500 py-8 text-center">Loading calendar…</div>}>
          <ScheduleCalendar outletId={outletId} />
        </Suspense>
      )}

      {activeTab === "Rules" && (
        <>
          <h1 className="text-2xl font-bold mb-6">Availability Rules</h1>

      {/* Add rule form */}
      <div className="bg-card rounded-lg border border-border p-4 mb-6">
        <h2 className="text-sm font-semibold text-foreground mb-3">Add Rule</h2>
        <form onSubmit={handleAdd} className="space-y-3">
          <div className="flex flex-wrap gap-3 items-end">
            <div>
              <label className="block text-sm font-medium mb-1">Employee</label>
              <select
                className={selectClass}
                value={selectedEmployeeId}
                onChange={(e) => onEmployeeChange(e.target.value)}
              >
                <option value="">Global (all employees)</option>
                {employees.map((e) => (
                  <option key={e.id} value={e.id}>{e.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Day</label>
              <select className={selectClass} value={day} onChange={(e) => setDay(Number(e.target.value))}>
                {DAYS.map((d, i) => <option key={i} value={i}>{d}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Start</label>
              <Input type="time" value={start} onChange={(e) => setStart(e.target.value)} />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">End</label>
              <Input type="time" value={end} onChange={(e) => setEnd(e.target.value)} />
            </div>
          </div>

          {selectedEmployeeId && (
            <div>
              <label className="block text-sm font-medium mb-2">Services offered during this window</label>
              {employeeServices.length === 0 ? (
                <p className="text-sm text-muted-foreground">No services assigned to this employee.</p>
              ) : (
                <div className="rounded-md border border-border p-2 max-h-44 overflow-y-auto space-y-1">
                  <label className="flex items-center gap-2 cursor-pointer hover:bg-muted rounded px-1 py-0.5 border-b border-border pb-2 mb-1">
                    <input
                      type="checkbox"
                      checked={allChecked}
                      ref={(el) => { if (el) el.indeterminate = someChecked && !allChecked; }}
                      onChange={toggleAll}
                      className="h-4 w-4 rounded border-input"
                    />
                    <span className="text-sm font-medium">{allChecked ? "Deselect all" : "Select all"}</span>
                  </label>
                  {employeeServices.map((svc) => (
                    <label key={svc.id} className="flex items-center gap-2 cursor-pointer hover:bg-muted rounded px-1 py-0.5">
                      <input
                        type="checkbox"
                        checked={assignedServiceIds.has(svc.id)}
                        onChange={() => toggleService(svc.id)}
                        className="h-4 w-4 rounded border-input"
                      />
                      <span className="text-sm">{svc.name}</span>
                    </label>
                  ))}
                </div>
              )}
            </div>
          )}

          <Button type="submit">Add Rule</Button>
          {addError && <p className="text-sm text-red-600">{addError}</p>}
        </form>
      </div>

      {/* Rules table grouped by employee */}
      {sortedKeys.length === 0 && (
        <p className="text-sm text-muted-foreground">No availability rules yet.</p>
      )}
      {sortedKeys.map((key) => {
        const isExpanded = expandedGroups.has(key);
        const ruleCount = grouped[key].length;
        return (
          <div key={key} className="mb-4">
            <button
              onClick={() => toggleGroup(key)}
              className="w-full flex items-center justify-between bg-card rounded-lg border border-border px-4 py-3 hover:bg-muted transition-colors"
            >
              <div className="flex items-center gap-2">
                <span className="text-base font-semibold">
                  {key === GLOBAL_RULE_KEY ? "Global Rules" : employeeMap[key] ?? key}
                </span>
                <Badge variant="secondary">{ruleCount} {ruleCount === 1 ? "rule" : "rules"}</Badge>
              </div>
              <span className="text-muted-foreground text-sm">{isExpanded ? "▲" : "▼"}</span>
            </button>
            {isExpanded && (
              <div className="mt-2">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Day</TableHead>
                      <TableHead>Start</TableHead>
                      <TableHead>End</TableHead>
                      <TableHead>Services</TableHead>
                      <TableHead></TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {grouped[key].map((r) => (
                      <TableRow key={r.id}>
                        <TableCell>{DAYS[r.day_of_week]}</TableCell>
                        <TableCell>{r.start_time}</TableCell>
                        <TableCell>{r.end_time}</TableCell>
                        <TableCell>
                          {r.service_ids.length === 0
                            ? <span className="text-muted-foreground text-sm">All services</span>
                            : r.service_ids.map((sid) => (
                                <Badge key={sid} variant="secondary" className="mr-1">
                                  {serviceMap[sid] ?? sid}
                                </Badge>
                              ))
                          }
                        </TableCell>
                        <TableCell>
                          <Button variant="ghost" size="sm" onClick={() => openEdit(r)}>Edit</Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            )}
          </div>
        );
      })}

      {/* Edit sheet */}
      <Sheet
        open={!!editRule}
        onClose={closeEdit}
        title={editRule
          ? `Edit Rule — ${editRule.employee_id ? (employeeMap[editRule.employee_id] ?? "Employee") : "Global"}, ${DAYS[editRule.day_of_week]}`
          : "Edit Rule"
        }
      >
        {editRule && (
          <div className="space-y-4">
            <div className="flex gap-3">
              <div className="flex-1">
                <label className="block text-sm font-medium mb-1">Start</label>
                <Input type="time" value={editStart} onChange={(e) => setEditStart(e.target.value)} />
              </div>
              <div className="flex-1">
                <label className="block text-sm font-medium mb-1">End</label>
                <Input type="time" value={editEnd} onChange={(e) => setEditEnd(e.target.value)} />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium mb-1">Day</label>
              <select
                className={selectClass + " w-full"}
                value={editDay}
                onChange={(e) => setEditDay(Number(e.target.value))}
              >
                {DAYS.map((d, i) => <option key={i} value={i}>{d}</option>)}
              </select>
            </div>

            {editRule.employee_id && (
              <div>
                <label className="block text-sm font-medium mb-2">Services offered during this window</label>
                {editEmployeeServices.length === 0 ? (
                  <p className="text-sm text-muted-foreground">No services assigned to this employee.</p>
                ) : (
                  <div className="rounded-md border border-border p-2 max-h-48 overflow-y-auto space-y-1">
                    <label className="flex items-center gap-2 cursor-pointer hover:bg-muted rounded px-1 py-0.5 border-b border-border pb-2 mb-1">
                      <input
                        type="checkbox"
                        checked={editAllChecked}
                        ref={(el) => { if (el) el.indeterminate = editSomeChecked && !editAllChecked; }}
                        onChange={toggleEditAll}
                        className="h-4 w-4 rounded border-input"
                      />
                      <span className="text-sm font-medium">{editAllChecked ? "Deselect all" : "Select all"}</span>
                    </label>
                    {editEmployeeServices.map((svc) => (
                      <label key={svc.id} className="flex items-center gap-2 cursor-pointer hover:bg-muted rounded px-1 py-0.5">
                        <input
                          type="checkbox"
                          checked={editServiceIds.has(svc.id)}
                          onChange={() => toggleEditService(svc.id)}
                          className="h-4 w-4 rounded border-input"
                        />
                        <span className="text-sm">{svc.name}</span>
                      </label>
                    ))}
                  </div>
                )}
              </div>
            )}

            <div className="pt-2 border-t border-border flex flex-col gap-2">
              <Button
                className="w-full"
                onClick={async () => {
                  setEditError(null);
                  try {
                    await api.delete(`/availability/rules/${editRule.id}`);
                    await api.post("/availability/rules", {
                      day_of_week: editDay,
                      start_time: editStart,
                      end_time: editEnd,
                      employee_id: editRule.employee_id,
                      service_ids: editRule.employee_id ? Array.from(editServiceIds) : [],
                    });
                    closeEdit();
                    await fetchRules();
                  } catch (err: unknown) {
                    // Restore the deleted rule on conflict so we don't lose it
                    await api.post("/availability/rules", {
                      day_of_week: editRule.day_of_week,
                      start_time: editRule.start_time,
                      end_time: editRule.end_time,
                      employee_id: editRule.employee_id,
                      service_ids: editRule.service_ids,
                    }).catch(() => {});
                    await fetchRules();
                    const msg = extractApiError(err, "Failed to save. Please try again.");
                    setEditError(msg ?? "Failed to save. Please try again.");
                  }
                }}
              >
                Save
              </Button>
              {editError && <p className="text-sm text-red-600">{editError}</p>}
              <Button variant="destructive" className="w-full" onClick={handleDelete}>
                Delete Rule
              </Button>
            </div>
          </div>
        )}
      </Sheet>
        </>
      )}
    </div>
  );
}
