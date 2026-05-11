import { useState, useEffect, useCallback } from "react";
import { useSearchParams } from "react-router-dom";
import FullCalendar from "@fullcalendar/react";
import dayGridPlugin from "@fullcalendar/daygrid";
import timeGridPlugin from "@fullcalendar/timegrid";
import interactionPlugin from "@fullcalendar/interaction";
import api from "../../../api/axios-instance";
import { Sheet, Button, Badge, MultiSelectFilter, Input, AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from "../../../components/ui";
import NewAppointmentForm from "./NewAppointmentForm";
import AgendaPanel from "./AgendaPanel";
import AppointmentsTable from "./AppointmentsTable";
import { useAuth } from "../../../lib/auth";

interface Appointment {
  id: string;
  title: string;
  start_time: string;
  end_time: string;
  status: string;
  employee_id: string | null;
  customer_id: string | null;
  service_id: string | null;
  customer_name: string | null;
  customer_email: string | null;
  customer_phone: string | null;
  employee_name: string | null;
  service_name: string | null;
}

interface Employee { id: string; name: string; service_ids?: string[]; is_active?: boolean; }
interface Customer { id: string; name: string; email: string; phone: string | null; }
interface Service { id: string; name: string; duration_minutes: number; }
interface AvailableEmployee { employee: Employee; slots: { start: string; end: string }[]; }

type ViewMode = "calendar" | "table";

// -- Edit form state --
interface EditForm {
  serviceId: string;
  employeeId: string; // "" = any available
  date: string;
  time: string;
  title: string;
}

function toLocalDateString(iso: string): string {
  const d = new Date(iso);
  const yyyy = d.getFullYear();
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  const dd = String(d.getDate()).padStart(2, "0");
  return `${yyyy}-${mm}-${dd}`;
}

function toLocalTimeString(iso: string): string {
  const d = new Date(iso);
  const hh = String(d.getHours()).padStart(2, "0");
  const min = String(d.getMinutes()).padStart(2, "0");
  return `${hh}:${min}`;
}

export default function AppointmentsPage({
  employeeId,
  outletId,
  hideEmployeeFilter = false,
}: {
  employeeId?: string;
  outletId?: string;
  hideEmployeeFilter?: boolean;
} = {}) {
  const { user } = useAuth();
  const isStaff = user?.role === "staff";
  const canManage = user?.role === "admin" || user?.role === "outlet_admin";

  const [allAppts, setAllAppts] = useState<Appointment[]>([]);
  const [selectedAppt, setSelectedAppt] = useState<Appointment | null>(null);
  const [showBooking, setShowBooking] = useState(false);
  const [viewMode, setViewMode] = useState<ViewMode>("calendar");
  const [showAgenda, setShowAgenda] = useState(true);
  const [confirmState, setConfirmState] = useState<{ open: boolean; message: string; onConfirm: () => void }>({ open: false, message: "", onConfirm: () => {} });

  // Filter state
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [services, setServices] = useState<Service[]>([]);
  const [filterEmployees, setFilterEmployees] = useState<Set<string>>(new Set());
  const [filterCustomers, setFilterCustomers] = useState<Set<string>>(new Set());
  const [filterServices, setFilterServices] = useState<Set<string>>(new Set());
  const [showCancelled, setShowCancelled] = useState(false);
  const [searchParams, setSearchParams] = useSearchParams();

  // Edit mode state
  const [isEditing, setIsEditing] = useState(false);
  const [editForm, setEditForm] = useState<EditForm>({
    serviceId: "",
    employeeId: "",
    date: "",
    time: "",
    title: "",
  });
  const [availableEmployees, setAvailableEmployees] = useState<AvailableEmployee[]>([]);
  const [editError, setEditError] = useState("");
  const [editLoading, setEditLoading] = useState(false);

  // Fetch employees/customers/services scoped to the outlet if provided
  useEffect(() => {
    const empParams: Record<string, string> = {};
    if (outletId) empParams.outlet_id = outletId;
    if (employeeId) empParams.employee_id = employeeId;
    api.get("/employees", { params: empParams }).then((r) => setEmployees(r.data));
    const custUrl = outletId ? `/outlets/${outletId}/customers` : "/customers";
    api.get(custUrl).then((r) => setCustomers(r.data));
    const svcUrl = outletId ? `/outlets/${outletId}/services` : "/services";
    api.get(svcUrl).then((r) => setServices(r.data));
  }, [outletId, employeeId]);

  const fetchAppointments = useCallback(async () => {
    const now = new Date();
    const start = new Date(now.getFullYear(), now.getMonth(), 1).toISOString();
    const end = new Date(now.getFullYear(), now.getMonth() + 2, 0).toISOString();
    const params: Record<string, string> = { start_date: start, end_date: end };
    if (employeeId) params.employee_id = employeeId;
    const url = outletId ? `/outlets/${outletId}/appointments` : "/appointments";
    const res = await api.get(url, { params });
    const appts: Appointment[] = res.data.appointments || res.data;
    setAllAppts(Array.isArray(appts) ? appts : []);
  }, [outletId, employeeId]);

  useEffect(() => { fetchAppointments(); }, [outletId, employeeId]);

  useEffect(() => {
    const selectId = searchParams.get("select");
    if (!selectId || allAppts.length === 0) return;
    const match = allAppts.find((a) => a.id === selectId);
    if (match) {
      setSelectedAppt(match);
      setSearchParams({}, { replace: true });
    }
  }, [allAppts, searchParams]);

  const filteredAppts = allAppts.filter((a) => {
    if (filterEmployees.size > 0 && !filterEmployees.has(a.employee_id ?? "")) return false;
    if (filterCustomers.size > 0 && !filterCustomers.has(a.customer_id ?? "")) return false;
    if (filterServices.size > 0 && !filterServices.has(a.service_id ?? "")) return false;
    return true;
  });

  const events = filteredAppts.map((a) => ({
    id: a.id,
    title: a.customer_name || a.title,
    start: a.start_time,
    end: a.end_time,
    status: a.status,
    backgroundColor:
      a.status === "cancelled" ? "#ef4444"
      : a.status === "pending_confirmation" ? "#f59e0b"
      : "#3b82f6",
    extendedProps: {
      title: a.title,
      customer_name: a.customer_name,
      customer_email: a.customer_email,
      customer_phone: a.customer_phone,
      employee_name: a.employee_name,
      service_name: a.service_name,
      status: a.status,
    },
  }));

  const visibleEvents = showCancelled ? events : events.filter((e) => e.status !== "cancelled");

  const pendingAppts = allAppts.filter((a) => {
    if (a.status !== "pending_confirmation") return false;
    // Staff only see their own pending appointments
    if (isStaff) return a.employee_id === user?.employee_id;
    return true;
  });

  async function handleConfirm() {
    if (!selectedAppt) return;
    await api.post(`/appointments/${selectedAppt.id}/confirm`);
    setSelectedAppt(null);
    fetchAppointments();
  }

  async function handleCancel() {
    if (!selectedAppt) return;
    setConfirmState({
      open: true,
      message: "Cancel this appointment?",
      onConfirm: async () => {
        await api.delete(`/appointments/${selectedAppt.id}`);
        setSelectedAppt(null);
        fetchAppointments();
      },
    });
  }

  function handleStartEdit() {
    if (!selectedAppt) return;
    setEditForm({
      serviceId: selectedAppt.service_id ?? "",
      employeeId: selectedAppt.employee_id ?? "",
      date: toLocalDateString(selectedAppt.start_time),
      time: toLocalTimeString(selectedAppt.start_time),
      title: selectedAppt.title,
    });
    setAvailableEmployees([]);
    setEditError("");
    setIsEditing(true);
  }

  function handleCancelEdit() {
    setIsEditing(false);
    setEditError("");
    setAvailableEmployees([]);
  }

  // When service or date changes, fetch available employees
  async function fetchAvailableEmployees(serviceId: string, date: string, time: string) {
    if (!serviceId || !date || !time) {
      setAvailableEmployees([]);
      return;
    }
    try {
      const dateTime = new Date(`${date}T${time}`).toISOString();
      const res = await api.get("/bookings/available", {
        params: { service_id: serviceId, date: dateTime },
      });
      setAvailableEmployees(res.data);
    } catch {
      setAvailableEmployees([]);
    }
  }

  async function handleEditServiceChange(serviceId: string) {
    setEditForm((f) => ({ ...f, serviceId, employeeId: "" }));
    await fetchAvailableEmployees(serviceId, editForm.date, editForm.time);
  }

  async function handleEditDateChange(date: string) {
    setEditForm((f) => ({ ...f, date }));
    await fetchAvailableEmployees(editForm.serviceId, date, editForm.time);
  }

  async function handleEditTimeChange(time: string) {
    setEditForm((f) => ({ ...f, time }));
    await fetchAvailableEmployees(editForm.serviceId, editForm.date, time);
  }

  async function handleSave() {
    if (!selectedAppt) return;
    setEditError("");
    setEditLoading(true);

    try {
      const payload: Record<string, unknown> = {};

      if (editForm.title !== selectedAppt.title) {
        payload.title = editForm.title;
      }

      const newStartIso = editForm.date && editForm.time
        ? new Date(`${editForm.date}T${editForm.time}`).toISOString()
        : null;
      const oldStartIso = new Date(selectedAppt.start_time).toISOString();
      if (newStartIso && newStartIso !== oldStartIso) {
        payload.start_time = newStartIso;
      }

      const serviceChanged = editForm.serviceId !== (selectedAppt.service_id ?? "");
      if (serviceChanged) {
        payload.service_id = editForm.serviceId || null;
      }

      const employeeChanged = editForm.employeeId !== (selectedAppt.employee_id ?? "");
      if (employeeChanged) {
        if (editForm.employeeId === "") {
          payload.clear_employee = true;
        } else {
          payload.employee_id = editForm.employeeId;
        }
      }

      // Need at least one field
      if (Object.keys(payload).length === 0) {
        setEditError("No changes to save.");
        setEditLoading(false);
        return;
      }

      const res = await api.patch(`/appointments/${selectedAppt.id}`, payload);
      const updated: Appointment = res.data;

      setSelectedAppt(updated);
      setIsEditing(false);
      setEditError("");
      fetchAppointments();
    } catch (err: unknown) {
      const axiosErr = err as { response?: { data?: { detail?: Record<string, unknown> | string } } };
      const detail = axiosErr.response?.data?.detail;
      setEditError(
        typeof detail === "object" && detail !== null ? String(detail.message ?? "") : (detail as string) || "Save failed"
      );
    } finally {
      setEditLoading(false);
    }
  }

  const hasFilters = filterEmployees.size > 0 || filterCustomers.size > 0 || filterServices.size > 0;

  // Employees to show in the edit employee dropdown:
  // if we have availability results, filter to those; otherwise show all
  const editEmployeeOptions: Employee[] =
    availableEmployees.length > 0
      ? availableEmployees.map((ae) => ae.employee)
      : employees.filter((e) =>
          !editForm.serviceId || (e.service_ids ?? []).includes(editForm.serviceId)
        );

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-bold">Appointments</h1>
          <div className="flex rounded-md border border-border overflow-hidden">
            <button
              className={`h-9 px-4 text-sm font-medium transition-colors ${viewMode === "calendar" ? "bg-primary text-primary-foreground" : "bg-background text-foreground hover:bg-muted"}`}
              onClick={() => setViewMode("calendar")}
            >
              Calendar
            </button>
            <button
              className={`h-9 px-4 text-sm font-medium transition-colors ${viewMode === "table" ? "bg-primary text-primary-foreground" : "bg-background text-foreground hover:bg-muted"}`}
              onClick={() => setViewMode("table")}
            >
              Table
            </button>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {viewMode === "calendar" && (
            <Button
              size="lg"
              variant={showAgenda ? "default" : "outline"}
              onClick={() => setShowAgenda((v) => !v)}
            >
              {showAgenda ? "Hide Agenda" : "Agenda"}
            </Button>
          )}
          {!isStaff && (
            <Button size="lg" onClick={() => setShowBooking(true)}>New Appointment</Button>
          )}
        </div>
      </div>

      {/* Pending confirmations banner */}
      {pendingAppts.length > 0 && (
        <div className="mb-4 rounded-lg border border-amber-300 bg-amber-50 p-3">
          <p className="text-sm font-semibold text-amber-800 mb-2">
            {pendingAppts.length} appointment{pendingAppts.length > 1 ? "s" : ""} pending confirmation
            {isStaff && <span className="ml-1 font-normal">(awaiting manager approval)</span>}
          </p>
          <div className="space-y-2">
            {pendingAppts.map((a) => (
              <div key={a.id} className="flex items-center justify-between bg-white rounded border border-amber-200 px-3 py-2">
                <div className="text-sm">
                  <span className="font-medium">{a.customer_name || a.title}</span>
                  {a.employee_name && <span className="text-muted-foreground"> · {a.employee_name}</span>}
                  <span className="text-muted-foreground"> · {new Date(a.start_time).toLocaleString()}</span>
                </div>
                <div className="flex gap-2 shrink-0">
                  <Button
                    variant="outline"
                    onClick={() => { setSelectedAppt(a); setIsEditing(false); }}
                  >
                    View
                  </Button>
                  {canManage && (
                    <>
                      <Button
                        onClick={async () => {
                          await api.post(`/appointments/${a.id}/confirm`);
                          fetchAppointments();
                        }}
                      >
                        Confirm
                      </Button>
                      <Button
                        variant="destructive"
                        onClick={() => {
                          setConfirmState({
                            open: true,
                            message: "Decline this appointment?",
                            onConfirm: async () => {
                              await api.delete(`/appointments/${a.id}`);
                              fetchAppointments();
                            },
                          });
                        }}
                      >
                        Decline
                      </Button>
                    </>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-3 mb-4">
        {!hideEmployeeFilter && (
          <MultiSelectFilter
            label="Employees"
            items={employees}
            selected={filterEmployees}
            onChange={setFilterEmployees}
          />
        )}
        <MultiSelectFilter
          label="Customers"
          items={customers}
          selected={filterCustomers}
          onChange={setFilterCustomers}
        />
        <MultiSelectFilter
          label="Services"
          items={services}
          selected={filterServices}
          onChange={setFilterServices}
        />
        {hasFilters && (
          <button
            className="text-sm text-muted-foreground hover:text-foreground underline"
            onClick={() => { setFilterEmployees(new Set()); setFilterCustomers(new Set()); setFilterServices(new Set()); }}
          >
            Clear filters
          </button>
        )}
        <button
          className={`h-9 rounded-md border px-3 py-1 text-sm font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-gray-500 ${showCancelled ? "bg-primary text-primary-foreground border-primary" : "bg-background text-foreground border-border hover:bg-muted"}`}
          onClick={() => setShowCancelled((v) => !v)}
        >
          {showCancelled ? "Hide cancelled" : "Show cancelled"}
        </button>
      </div>

      {viewMode === "calendar" ? (
        <div className="flex gap-4">
          <div className={`bg-white rounded-lg border border-gray-200 p-4 ${showAgenda ? "flex-1" : "w-full"}`}>
            <FullCalendar
              plugins={[dayGridPlugin, timeGridPlugin, interactionPlugin]}
              initialView="timeGridWeek"
              headerToolbar={{ left: "prev,next today", center: "title", right: "dayGridMonth,timeGridWeek,timeGridDay" }}
              events={visibleEvents}
              eventClick={(info: { event: { id: string; extendedProps: any } }) => {
                const ev = filteredAppts.find((a) => a.id === info.event.id);
                if (ev) { setSelectedAppt(ev); setIsEditing(false); }
              }}
              eventDidMount={(info: { event: { extendedProps: any }; el: HTMLElement }) => {
                const props = info.event.extendedProps;
                if (props) {
                  const tooltip = [
                    `Name: ${props.customer_name || "—"}`,
                    `Email: ${props.customer_email || "—"}`,
                    `Phone: ${props.customer_phone || "—"}`,
                    `Employee: ${props.employee_name || "—"}`,
                    `Service: ${props.service_name || "—"}`,
                  ].join(" • ");
                  info.el.title = props.title ? `${props.title} | ${tooltip}` : tooltip;
                }
              }}
              height="auto"
              displayEventTime={false}
              slotMinTime="06:00:00"
              slotMaxTime="22:00:00"
            />
          </div>
          {showAgenda && (
            <div className="w-80 shrink-0">
              <AgendaPanel
                appointments={filteredAppts.filter((a) => showCancelled || a.status !== "cancelled")}
                onSelect={(a) => { setSelectedAppt(a); setIsEditing(false); }}
              />
            </div>
          )}
        </div>
      ) : (
        <AppointmentsTable
          appointments={filteredAppts}
          showCancelled={showCancelled}
          onSelect={(a) => { setSelectedAppt(a); setIsEditing(false); }}
        />
      )}

      {/* Appointment detail / edit sheet */}
      <Sheet
        open={!!selectedAppt}
        onClose={() => { setSelectedAppt(null); setIsEditing(false); }}
        title={isEditing ? "Edit Appointment" : "Appointment Details"}
      >
        {selectedAppt && !isEditing && (
          <div className="space-y-4">
            <div>
              <p className="text-sm text-muted-foreground mb-1">Customer</p>
              <p className="font-medium">{selectedAppt.customer_name || "(no customer)"}</p>
              {selectedAppt.customer_email && (
                <p className="text-sm text-muted-foreground mt-0.5">{selectedAppt.customer_email}</p>
              )}
              {selectedAppt.customer_phone && (
                <p className="text-sm text-muted-foreground mt-0.5">{selectedAppt.customer_phone}</p>
              )}
              {!selectedAppt.customer_email && !selectedAppt.customer_phone && (
                <p className="text-sm text-muted-foreground mt-0.5">No contact details</p>
              )}
            </div>
            <div>
              <p className="text-sm text-muted-foreground mb-1">Service</p>
              <p className="font-medium">{selectedAppt.service_name || selectedAppt.title || "(no service)"}</p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground mb-1">Employee</p>
              <p className="font-medium">{selectedAppt.employee_name || "(unassigned)"}</p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground mb-1">Time</p>
              <p>{new Date(selectedAppt.start_time).toLocaleString()}</p>
              <p>to {new Date(selectedAppt.end_time).toLocaleString()}</p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground mb-1">Status</p>
              <Badge variant={
                selectedAppt.status === "cancelled" ? "destructive"
                : selectedAppt.status === "pending_confirmation" ? "warning"
                : "success"
              }>
                {selectedAppt.status === "pending_confirmation" ? "Pending Confirmation"
                : selectedAppt.status}
              </Badge>
            </div>
            {selectedAppt.status === "confirmed" && (
              <div className="flex gap-2 pt-2">
                <Button variant="outline" onClick={handleStartEdit}>Edit</Button>
                <Button variant="destructive" onClick={handleCancel}>Cancel Appointment</Button>
              </div>
            )}
            {selectedAppt.status === "pending_confirmation" && (
              <div className="flex gap-2 pt-2">
                <Button onClick={handleConfirm}>Confirm</Button>
                <Button variant="outline" onClick={handleStartEdit}>Edit</Button>
                <Button variant="destructive" onClick={handleCancel}>Decline</Button>
              </div>
            )}
          </div>
        )}

        {selectedAppt && isEditing && (
          <div className="space-y-4">
            {editError && (
              <p className="text-sm text-destructive bg-destructive/10 p-2 rounded-lg">{editError}</p>
            )}

            <div>
              <label className="block text-sm font-medium mb-1">Title</label>
              <Input
                value={editForm.title}
                onChange={(e) => setEditForm((f) => ({ ...f, title: e.target.value }))}
              />
            </div>

            <div>
              <label className="block text-sm font-medium mb-1">Service</label>
              <select
                className="w-full h-10 rounded-md border border-gray-300 px-3 text-sm"
                value={editForm.serviceId}
                onChange={(e) => handleEditServiceChange(e.target.value)}
              >
                <option value="">No service</option>
                {services.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name} ({s.duration_minutes} min)
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium mb-1">Employee</label>
              <select
                className="w-full h-10 rounded-md border border-gray-300 px-3 text-sm"
                value={editForm.employeeId}
                onChange={(e) => setEditForm((f) => ({ ...f, employeeId: e.target.value }))}
              >
                <option value="">Any available</option>
                {editEmployeeOptions.map((e) => (
                  <option key={e.id} value={e.id}>{e.name}</option>
                ))}
              </select>
              {availableEmployees.length > 0 && (
                <p className="text-xs text-muted-foreground mt-1">
                  Showing employees available for the selected service and time.
                </p>
              )}
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-sm font-medium mb-1">Date</label>
                <Input
                  type="date"
                  value={editForm.date}
                  onChange={(e) => handleEditDateChange(e.target.value)}
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Time</label>
                <Input
                  type="time"
                  value={editForm.time}
                  onChange={(e) => handleEditTimeChange(e.target.value)}
                />
              </div>
            </div>

            <div className="flex gap-2 pt-2">
              <Button onClick={handleSave} disabled={editLoading}>
                {editLoading ? "Saving…" : "Save"}
              </Button>
              <Button variant="outline" onClick={handleCancelEdit} disabled={editLoading}>
                Cancel
              </Button>
            </div>
          </div>
        )}
      </Sheet>

      <Sheet open={showBooking} onClose={() => setShowBooking(false)} title="New Appointment">
        <NewAppointmentForm
          onDone={() => { setShowBooking(false); fetchAppointments(); }}
          outletId={outletId}
          customers={customers}
        />
      </Sheet>

      <AlertDialog open={confirmState.open} onOpenChange={(v) => !v && setConfirmState((s) => ({ ...s, open: false }))}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Confirm Action</AlertDialogTitle>
            <AlertDialogDescription>{confirmState.message}</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={() => { confirmState.onConfirm(); setConfirmState((s) => ({ ...s, open: false })); }}>
              Confirm
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
