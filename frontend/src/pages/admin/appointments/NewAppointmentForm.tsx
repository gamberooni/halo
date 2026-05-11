import { useState, useEffect, type FormEvent } from "react";
import api from "../../../api/axios-instance";
import { Button, Input } from "../../../components/ui";
import { extractApiError } from "../../../lib/utils";
import { DEFAULT_SERVICE_DURATION_MINUTES, MS_PER_MINUTE } from "../../../lib/constants";
import {
  CustomerSearchInput,
  type CustomerOption,
} from "../../../components/ui/CustomerSearchInput";

interface Employee { id: string; name: string; service_ids: string[]; is_active?: boolean; }
interface Service { id: string; name: string; duration_minutes: number; }

type CustomerMode = "search" | "new";

export default function NewAppointmentForm({
  onDone,
  outletId,
  customers = [],
}: {
  onDone: () => void;
  outletId?: string;
  customers?: CustomerOption[];
}) {
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [services, setServices] = useState<Service[]>([]);

  // Customer state
  const [customerMode, setCustomerMode] = useState<CustomerMode>("search");
  const [selectedCustomer, setSelectedCustomer] = useState<CustomerOption | null>(null);
  const [customerName, setCustomerName] = useState("");
  const [customerEmail, setCustomerEmail] = useState("");
  const [customerPhone, setCustomerPhone] = useState("");
  const [dupWarning, setDupWarning] = useState<CustomerOption | null>(null);
  const [checkingEmail, setCheckingEmail] = useState(false);

  // Appointment state
  const [serviceId, setServiceId] = useState("");
  const [employeeId, setEmployeeId] = useState("");
  const [date, setDate] = useState("");
  const [time, setTime] = useState("");
  const [title, setTitle] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    const empParams: Record<string, string> = {};
    if (outletId) empParams.outlet_id = outletId;
    api
      .get("/employees", { params: empParams })
      .then((r) => setEmployees(r.data.filter((e: Employee) => e.is_active !== false)));
    const svcUrl = outletId ? `/outlets/${outletId}/services` : "/services";
    api.get(svcUrl).then((r) => setServices(r.data));
  }, [outletId]);

  const filteredEmployees = serviceId
    ? employees.filter((e) => e.service_ids.includes(serviceId))
    : employees;

  // Check for duplicate email when blurring the email field in new-customer mode
  async function handleEmailBlur() {
    if (!customerEmail.trim()) return;
    setCheckingEmail(true);
    setDupWarning(null);
    try {
      const res = await api.get("/customers", { params: { email: customerEmail.trim() } });
      if (res.data.length > 0) {
        const match = res.data[0];
        setDupWarning({
          id: match.id,
          name: match.name,
          email: match.email,
          phone: match.phone,
        });
      }
    } catch (err) {
      console.warn("Duplicate email check failed", err);
    } finally {
      setCheckingEmail(false);
    }
  }

  function handleUseDuplicate() {
    if (!dupWarning) return;
    setSelectedCustomer(dupWarning);
    setCustomerMode("search");
    setCustomerName("");
    setCustomerEmail("");
    setCustomerPhone("");
    setDupWarning(null);
  }

  function switchToNew() {
    setCustomerMode("new");
    setSelectedCustomer(null);
    setDupWarning(null);
  }

  function switchToSearch() {
    setCustomerMode("search");
    setCustomerName("");
    setCustomerEmail("");
    setCustomerPhone("");
    setDupWarning(null);
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");

    // Validate customer
    if (customerMode === "search" && !selectedCustomer) {
      setError("Please select a customer or add a new one.");
      return;
    }
    if (customerMode === "new") {
      if (!customerName.trim() || !customerEmail.trim()) {
        setError("Customer name and email are required.");
        return;
      }
    }

    try {
      const startDate = new Date(`${date}T${time}`);
      if (isNaN(startDate.getTime())) {
        setError("Invalid date or time");
        return;
      }
      const start_time = startDate.toISOString();
      const selectedService = services.find((s) => s.id === serviceId);
      const duration = selectedService?.duration_minutes || DEFAULT_SERVICE_DURATION_MINUTES;
      const end_time = new Date(startDate.getTime() + duration * MS_PER_MINUTE).toISOString();

      const payload: Record<string, unknown> = {
        title: title || selectedService?.name || "Appointment",
        start_time,
        end_time,
        employee_id: employeeId || null,
        service_id: serviceId || null,
        outlet_id: outletId || null,
      };

      if (customerMode === "search" && selectedCustomer) {
        payload.customer_id = selectedCustomer.id;
      } else {
        payload.customer_name = customerName || null;
        payload.customer_email = customerEmail || null;
        payload.customer_phone = customerPhone || null;
      }

      await api.post("/appointments", payload);
      onDone();
    } catch (err: unknown) {
      setError(extractApiError(err, "Booking failed"));
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {error && <p className="text-sm text-red-600 bg-red-50 p-2 rounded">{error}</p>}

      {/* ── Customer ── */}
      <div>
        <label className="block text-sm font-medium mb-1">Customer</label>

        {customerMode === "search" ? (
          <>
            <CustomerSearchInput
              customers={customers}
              value={selectedCustomer}
              onChange={setSelectedCustomer}
              onAddNew={switchToNew}
            />
            {customers.length === 0 && !selectedCustomer && (
              <p className="text-xs text-gray-400 mt-1">
                No existing customers found.{" "}
                <button
                  type="button"
                  onClick={switchToNew}
                  className="text-blue-600 underline"
                >
                  Add a new customer
                </button>
              </p>
            )}
          </>
        ) : (
          <>
            <button
              type="button"
              onClick={switchToSearch}
              className="text-xs text-blue-600 hover:underline mb-2 flex items-center gap-1"
            >
              ← Search existing customers
            </button>
            <div className="space-y-2 p-3 rounded-md border border-gray-200 bg-gray-50">
              <div>
                <label className="block text-xs text-gray-500 mb-0.5">
                  Name <span className="text-red-500">*</span>
                </label>
                <Input
                  value={customerName}
                  onChange={(e) => setCustomerName(e.target.value)}
                  placeholder="Full name"
                  required
                />
              </div>
              <div>
                <label className="block text-xs text-gray-500 mb-0.5">
                  Email <span className="text-red-500">*</span>
                </label>
                <Input
                  type="email"
                  value={customerEmail}
                  onChange={(e) => {
                    setCustomerEmail(e.target.value);
                    setDupWarning(null);
                  }}
                  onBlur={handleEmailBlur}
                  placeholder="email@example.com"
                  required
                />
                {checkingEmail && (
                  <p className="text-xs text-gray-400 mt-1">Checking…</p>
                )}
              </div>
              <div>
                <label className="block text-xs text-gray-500 mb-0.5">Phone</label>
                <Input
                  type="tel"
                  value={customerPhone}
                  onChange={(e) => setCustomerPhone(e.target.value)}
                  placeholder="Optional"
                />
              </div>
            </div>

            {/* Duplicate email warning */}
            {dupWarning && (
              <div className="mt-2 rounded-md border border-amber-300 bg-amber-50 p-3 text-sm">
                <p className="font-medium text-amber-800 mb-1">
                  A customer with this email already exists:
                </p>
                <p className="text-amber-700">
                  {dupWarning.name}
                  {dupWarning.phone && <span> · {dupWarning.phone}</span>}
                </p>
                <div className="flex gap-2 mt-2">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={handleUseDuplicate}
                    className="text-xs h-7 px-2"
                  >
                    Use existing customer
                  </Button>
                  <button
                    type="button"
                    onClick={() => setDupWarning(null)}
                    className="text-xs text-gray-500 hover:text-gray-700"
                  >
                    Ignore and continue
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </div>

      {/* ── Service ── */}
      <div>
        <label className="block text-sm font-medium mb-1">Service</label>
        <select
          className="w-full h-10 rounded-md border border-gray-300 px-3 text-sm"
          value={serviceId}
          onChange={(e) => setServiceId(e.target.value)}
        >
          <option value="">Select service…</option>
          {services.map((s) => (
            <option key={s.id} value={s.id}>
              {s.name} ({s.duration_minutes} min)
            </option>
          ))}
        </select>
      </div>

      {/* ── Employee ── */}
      <div>
        <label className="block text-sm font-medium mb-1">Employee</label>
        <select
          className="w-full h-10 rounded-md border border-gray-300 px-3 text-sm"
          value={employeeId}
          onChange={(e) => setEmployeeId(e.target.value)}
        >
          <option value="">Any available</option>
          {filteredEmployees.map((e) => (
            <option key={e.id} value={e.id}>
              {e.name}
            </option>
          ))}
        </select>
      </div>

      {/* ── Date & Time ── */}
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="block text-sm font-medium mb-1">Date</label>
          <Input
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            required
          />
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">Time</label>
          <Input
            type="time"
            value={time}
            onChange={(e) => setTime(e.target.value)}
            required
          />
        </div>
      </div>

      {/* ── Title (optional) ── */}
      <div>
        <label className="block text-sm font-medium mb-1">Title (optional)</label>
        <Input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Overrides service name"
        />
      </div>

      <Button type="submit" className="w-full">
        Book Appointment
      </Button>
    </form>
  );
}
