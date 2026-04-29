import { useState, useEffect, type FormEvent } from "react";
import api from "../../../api/axios-instance";
import { Button, Input } from "../../../components/ui";

interface Employee { id: string; name: string; service_ids: string[]; is_active?: boolean; }
interface Service { id: string; name: string; duration_minutes: number; }

export default function NewAppointmentForm({ onDone }: { onDone: () => void }) {
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [services, setServices] = useState<Service[]>([]);
  const [customerName, setCustomerName] = useState("");
  const [customerEmail, setCustomerEmail] = useState("");
  const [customerPhone, setCustomerPhone] = useState("");
  const [serviceId, setServiceId] = useState("");
  const [employeeId, setEmployeeId] = useState("");
  const [date, setDate] = useState("");
  const [time, setTime] = useState("");
  const [title, setTitle] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/employees").then((r) => setEmployees(r.data.filter((e: Employee) => e.is_active !== false)));
    api.get("/services").then((r) => setServices(r.data));
  }, []);

  const filteredEmployees = serviceId
    ? employees.filter((e) => e.service_ids.includes(serviceId))
    : employees;

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    try {
      const start_time = new Date(`${date}T${time}`).toISOString();
      const selectedService = services.find((s) => s.id === serviceId);
      const duration = selectedService?.duration_minutes || 60;
      const end_time = new Date(new Date(start_time).getTime() + duration * 60000).toISOString();
      await api.post("/appointments", {
        title: title || selectedService?.name || "Appointment",
        start_time,
        end_time,
        employee_id: employeeId || null,
        service_id: serviceId || null,
        customer_name: customerName || null,
        customer_email: customerEmail || null,
        customer_phone: customerPhone || null,
      });
      onDone();
    } catch (err: any) {
      setError(err.response?.data?.detail?.message || "Booking failed");
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {error && <p className="text-sm text-red-600 bg-red-50 p-2 rounded">{error}</p>}
      <div>
        <label className="block text-sm font-medium mb-1">Customer Name</label>
        <Input value={customerName} onChange={(e) => setCustomerName(e.target.value)} required />
      </div>
      <div>
        <label className="block text-sm font-medium mb-1">Customer Email</label>
        <Input type="email" value={customerEmail} onChange={(e) => setCustomerEmail(e.target.value)} required />
      </div>
      <div>
        <label className="block text-sm font-medium mb-1">Customer Phone</label>
        <Input type="tel" value={customerPhone} onChange={(e) => setCustomerPhone(e.target.value)} placeholder="Optional" />
      </div>
      <div>
        <label className="block text-sm font-medium mb-1">Service</label>
        <select className="w-full h-10 rounded-md border border-gray-300 px-3 text-sm" value={serviceId} onChange={(e) => setServiceId(e.target.value)}>
          <option value="">Select service...</option>
          {services.map((s) => <option key={s.id} value={s.id}>{s.name} ({s.duration_minutes} min)</option>)}
        </select>
      </div>
      <div>
        <label className="block text-sm font-medium mb-1">Employee</label>
        <select className="w-full h-10 rounded-md border border-gray-300 px-3 text-sm" value={employeeId} onChange={(e) => setEmployeeId(e.target.value)}>
          <option value="">Any available</option>
          {filteredEmployees.map((e) => <option key={e.id} value={e.id}>{e.name}</option>)}
        </select>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <div><label className="block text-sm font-medium mb-1">Date</label><Input type="date" value={date} onChange={(e) => setDate(e.target.value)} required /></div>
        <div><label className="block text-sm font-medium mb-1">Time</label><Input type="time" value={time} onChange={(e) => setTime(e.target.value)} required /></div>
      </div>
      <div><label className="block text-sm font-medium mb-1">Title (optional)</label><Input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Overrides service name" /></div>
      <Button type="submit" className="w-full">Book Appointment</Button>
    </form>
  );
}
