import { toast } from "sonner";
import { useState, useEffect, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { Briefcase } from "lucide-react";
import api from "../../../api/axios-instance";
import { Button, Input, Badge, Dialog, DialogContent, DialogHeader, DialogTitle, Skeleton, Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "../../../components/ui";

interface Service {
  id: string;
  name: string;
  description: string | null;
  duration_minutes: number;
  is_active: boolean;
}

interface ImpactEmployee {
  id: string;
  name: string;
}

interface ImpactAppointment {
  id: string;
  title: string;
  start_time: string;
  status: string;
}

interface ServiceImpact {
  employees: ImpactEmployee[];
  appointments: ImpactAppointment[];
}

export default function ServicesPage({ outletId: _outletId }: { outletId?: string } = {}) {
  const [services, setServices] = useState<Service[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showInactive, setShowInactive] = useState(false);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editService, setEditService] = useState<Service | null>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [duration, setDuration] = useState(60);

  // Delete impact dialog
  const [deleteTarget, setDeleteTarget] = useState<Service | null>(null);
  const [impact, setImpact] = useState<ServiceImpact | null>(null);
  const [impactLoading, setImpactLoading] = useState(false);

  async function fetchServices() {
    setIsLoading(true);
    try {
      const res = await api.get("/services", { params: { include_inactive: true } });
      setServices(res.data);
    } catch {
      toast.error("Failed to load services");
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => { fetchServices(); }, []);

  const visibleServices = showInactive ? services : services.filter((s) => s.is_active);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (editService) {
      await api.patch(`/services/${editService.id}`, { name, description: description || null, duration_minutes: duration });
    } else {
      await api.post("/services", { name, description: description || null, duration_minutes: duration });
    }
    setDialogOpen(false);
    setEditService(null);
    fetchServices();
  }

  function openEdit(svc: Service) {
    setEditService(svc);
    setName(svc.name); setDescription(svc.description || ""); setDuration(svc.duration_minutes);
    setDialogOpen(true);
  }

  async function openDeleteDialog(svc: Service) {
    setDeleteTarget(svc);
    setImpact(null);
    setImpactLoading(true);
    try {
      const res = await api.get(`/services/${svc.id}/impact`);
      setImpact(res.data);
    } finally {
      setImpactLoading(false);
    }
  }

  function closeDeleteDialog() {
    setDeleteTarget(null);
    setImpact(null);
  }

  async function confirmDeactivate() {
    if (!deleteTarget) return;
    await api.delete(`/services/${deleteTarget.id}`);
    closeDeleteDialog();
    fetchServices();
  }

  async function handleReactivate(svc: Service) {
    await api.post(`/services/${svc.id}/reactivate`);
    fetchServices();
  }

  const hasAppointments = (impact?.appointments.length ?? 0) > 0;
  const hasEmployees = (impact?.employees.length ?? 0) > 0;

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Services</h1>
        <div className="flex gap-2">
          <button
            className={`h-9 rounded-md border px-3 py-1 text-sm font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-gray-500 ${showInactive ? "bg-gray-900 text-white border-gray-900" : "bg-white text-gray-700 border-gray-300 hover:bg-gray-50"}`}
            onClick={() => setShowInactive((v) => !v)}
          >
            {showInactive ? "Hide inactive" : "Show inactive"}
          </button>
          <Button onClick={() => { setEditService(null); setName(""); setDescription(""); setDuration(60); setDialogOpen(true); }}>Add Service</Button>
        </div>
      </div>
      <Table>
        <TableHeader>
          <TableRow><TableHead>Name</TableHead><TableHead>Description</TableHead><TableHead>Duration</TableHead><TableHead>Status</TableHead><TableHead>Actions</TableHead></TableRow>
        </TableHeader>
        <TableBody>
          {isLoading ? (
            Array.from({ length: 5 }).map((_, i) => (
              <TableRow key={i}>
                <TableCell colSpan={5}>
                  <Skeleton className="h-10 w-full" />
                </TableCell>
              </TableRow>
            ))
          ) : visibleServices.length === 0 ? (
            <TableRow>
              <TableCell colSpan={5} className="py-12 text-center">
                <div className="flex flex-col items-center gap-3 text-muted-foreground">
                  <Briefcase className="size-10 opacity-40" />
                  <div>
                    <p className="font-medium">No services found</p>
                    <p className="text-sm">Add a service to get started</p>
                  </div>
                </div>
              </TableCell>
            </TableRow>
          ) : (
          visibleServices.map((svc) => (
            <TableRow key={svc.id} className={!svc.is_active ? "opacity-50" : ""}>
              <TableCell className="font-medium">{svc.name}</TableCell>
              <TableCell>{svc.description || "-"}</TableCell>
              <TableCell>{svc.duration_minutes} min</TableCell>
              <TableCell>
                <Badge variant={svc.is_active ? "success" : "destructive"}>
                  {svc.is_active ? "Active" : "Inactive"}
                </Badge>
              </TableCell>
              <TableCell>
                <div className="flex gap-2">
                  {svc.is_active && <Button variant="ghost" onClick={() => openEdit(svc)}>Edit</Button>}
                  {!svc.is_active && <Button variant="outline" onClick={() => handleReactivate(svc)}>Reactivate</Button>}
                </div>
              </TableCell>
            </TableRow>
          ))
          )}
        </TableBody>
      </Table>

      {/* Create / Edit dialog */}
      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{editService ? "Edit Service" : "Add Service"}</DialogTitle>
          </DialogHeader>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div><label className="block text-sm font-medium mb-1">Name</label><Input value={name} onChange={(e) => setName(e.target.value)} required /></div>
            <div><label className="block text-sm font-medium mb-1">Description</label><Input value={description} onChange={(e) => setDescription(e.target.value)} /></div>
            <div><label className="block text-sm font-medium mb-1">Duration (min)</label><Input type="number" value={duration} onChange={(e) => setDuration(Number(e.target.value))} required min={1} /></div>
            <Button type="submit" className="w-full">{editService ? "Update" : "Create"}</Button>
            {editService && (
              <Button
                type="button"
                variant="destructive"
                className="w-full"
                onClick={() => { setDialogOpen(false); openDeleteDialog(editService); }}
              >
                Deactivate
              </Button>
            )}
          </form>
        </DialogContent>
      </Dialog>

      {/* Deactivate confirmation dialog */}
      <Dialog open={!!deleteTarget} onOpenChange={(open) => { if (!open) closeDeleteDialog(); }}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Deactivate Service</DialogTitle>
          </DialogHeader>
          {impactLoading ? (
            <p className="text-sm text-gray-500">Checking impact...</p>
          ) : impact && (
            <div className="space-y-4">
              <p className="text-sm text-gray-700">
                You are about to deactivate <span className="font-semibold">{deleteTarget?.name}</span>.
                It will no longer be bookable and can be reactivated later.
              </p>

              {hasAppointments && (
                <div className="rounded-md border border-red-200 bg-red-50 p-3 space-y-2">
                  <p className="text-sm font-semibold text-red-700">Cannot deactivate — active appointments exist</p>
                  <p className="text-sm text-red-600">
                    Please cancel the following appointments first:
                  </p>
                  <ul className="text-sm text-red-700 space-y-1">
                    {impact.appointments.map((a) => (
                      <li key={a.id} className="flex items-center gap-1">
                        <span className="list-disc list-inside">•</span>
                        <Link
                          to={`/admin/appointments?select=${a.id}`}
                          className="underline hover:text-red-900"
                        >
                          {a.title} — {new Date(a.start_time).toLocaleString()}
                        </Link>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {!hasAppointments && hasEmployees && (
                <div className="rounded-md border border-yellow-200 bg-yellow-50 p-3 space-y-2">
                  <p className="text-sm font-semibold text-yellow-800">Affected employees</p>
                  <p className="text-sm text-yellow-700">
                    This service will be unassigned from:
                  </p>
                  <ul className="text-sm text-yellow-800 space-y-1 list-disc list-inside">
                    {impact.employees.map((e) => (
                      <li key={e.id}>{e.name}</li>
                    ))}
                  </ul>
                </div>
              )}

              {!hasAppointments && !hasEmployees && (
                <p className="text-sm text-gray-500">No employees or appointments are affected.</p>
              )}

              <div className="flex justify-end gap-2 pt-2">
                <Button variant="outline" onClick={closeDeleteDialog}>Cancel</Button>
                <Button variant="destructive" onClick={confirmDeactivate} disabled={hasAppointments}>
                  Deactivate
                </Button>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
