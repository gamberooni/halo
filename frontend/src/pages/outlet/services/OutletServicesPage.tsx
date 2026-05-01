import { useState, useEffect } from "react";
import api from "../../../api/axios-instance";
import { Badge, Table, TableHeader, TableBody, TableRow, TableHead, TableCell, Toast } from "../../../components/ui";

interface OutletService {
  id: string;
  name: string;
  description: string | null;
  duration_minutes: number;
  outlet_is_active: boolean;
}

export default function OutletServicesPage({ outletId }: { outletId?: string }) {
  const [services, setServices] = useState<OutletService[]>([]);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState<string | null>(null);

  async function fetchServices() {
    if (!outletId) return;
    try {
      setLoading(true);
      const res = await api.get(`/outlets/${outletId}/services`);
      setServices(res.data ?? []);
    } catch {
      setServices([]);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchServices();
  }, [outletId]);

  async function toggleService(svc: OutletService) {
    const next = !svc.outlet_is_active;
    // Optimistic update
    setServices((prev) =>
      prev.map((s) => s.id === svc.id ? { ...s, outlet_is_active: next } : s)
    );
    try {
      await api.patch(`/outlets/${outletId}/services/${svc.id}`, { is_active: next });
    } catch {
      // Revert on failure
      setServices((prev) =>
        prev.map((s) => s.id === svc.id ? { ...s, outlet_is_active: svc.outlet_is_active } : s)
      );
      setToast("Failed to update service. Please try again.");
    }
  }

  if (!outletId) {
    return <p className="text-sm text-gray-500">No outlet selected.</p>;
  }

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-2xl font-bold">Services</h1>
        <p className="text-sm text-gray-500 mt-1">
          Toggle which global services are offered at this outlet.
        </p>
      </div>

      {loading ? (
        <p className="text-sm text-gray-500">Loading…</p>
      ) : services.length === 0 ? (
        <p className="text-sm text-gray-500">No services found.</p>
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Service</TableHead>
              <TableHead>Description</TableHead>
              <TableHead>Duration</TableHead>
              <TableHead>Active at this outlet</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {services.map((svc) => (
              <TableRow key={svc.id} className={!svc.outlet_is_active ? "opacity-50" : ""}>
                <TableCell className="font-medium">{svc.name}</TableCell>
                <TableCell className="text-gray-500">{svc.description ?? "—"}</TableCell>
                <TableCell>{svc.duration_minutes} min</TableCell>
                <TableCell>
                  <button
                    onClick={() => toggleService(svc)}
                    className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors focus:outline-none ${
                      svc.outlet_is_active ? "bg-gray-900" : "bg-gray-300"
                    }`}
                    role="switch"
                    aria-checked={svc.outlet_is_active}
                  >
                    <span
                      className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                        svc.outlet_is_active ? "translate-x-6" : "translate-x-1"
                      }`}
                    />
                  </button>
                  <span className="ml-2 text-sm text-gray-600">
                    {svc.outlet_is_active ? "Active" : "Inactive"}
                  </span>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}

      {toast && <Toast message={toast} onDismiss={() => setToast(null)} />}
    </div>
  );
}
