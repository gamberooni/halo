import { toast } from "sonner";
import { useState, useEffect, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { Briefcase } from "lucide-react";
import api from "../../../api/axios-instance";
import { Button, Input, Textarea, Badge, Dialog, DialogContent, DialogHeader, DialogTitle, Skeleton, Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "../../../components/ui";
import { DEFAULT_SERVICE_DURATION_MINUTES } from "../../../lib/constants";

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

export default function ServicesPage(_props: { outletId?: string } = {}) {
  const [services, setServices] = useState<Service[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showInactive, setShowInactive] = useState(false);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editService, setEditService] = useState<Service | null>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [duration, setDuration] = useState(DEFAULT_SERVICE_DURATION_MINUTES);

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
    await fetchServices();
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
    await fetchServices();
  }

  async function handleReactivate(svc: Service) {
    await api.post(`/services/${svc.id}/reactivate`);
    await fetchServices();
  }

  const hasAppointments = (impact?.appointments.length ?? 0) > 0;
  const hasEmployees = (impact?.employees.length ?? 0) > 0;

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Services</h1>
        <div className="flex gap-2">
          <Button
            size="lg"
            variant={showInactive ? "default" : "outline"}
            onClick={() => setShowInactive((v) => !v)}
          >
            {showInactive ? "Hide inactive" : "Show inactive"}
          </Button>
          <Button size="lg" onClick={() => { setEditService(null); setName(""); setDescription(""); setDuration(60); setDialogOpen(true); }}>Add Service</Button>
        </div>
      </div>
      <Table>
        <TableHeader>
          <TableRow><TableHead>Name</TableHead><TableHead>Description</TableHead><TableHead>Duration</TableHead><TableHead>Status</TableHead><TableHead></TableHead></TableRow>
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
                  {svc.is_active && <Button variant="ghost" size="sm" onClick={() => openEdit(svc)}>Edit</Button>}
                  {!svc.is_active && <Button variant="outline" size="sm" onClick={() => handleReactivate(svc)}>Reactivate</Button>}
                </div>
              </TableCell>
            </TableRow>
          ))
          )}
        </TableBody>
      </Table>

      {/* Create / Edit dialog */}
      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>{editService ? "Edit Service" : "Add Service"}</DialogTitle>
          </DialogHeader>
          <form onSubmit={handleSubmit} className="flex flex-col gap-5 pt-1">
            <div className="flex flex-col gap-1.5">
              <label className="text-sm font-medium">Name</label>
              <Input value={name} onChange={(e) => setName(e.target.value)} required placeholder="e.g. Deep Tissue Massage" />
            </div>
            <div className="flex flex-col gap-1.5">
              <label className="text-sm font-medium">Description</label>
              <Textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Describe the service, what it includes, and any notes for staff…"
                className="min-h-32 resize-y"
              />
            </div>
            <div className="flex flex-col gap-1.5">
              <label className="text-sm font-medium">Duration (minutes)</label>
              <Input type="number" value={duration} onChange={(e) => setDuration(Number(e.target.value))} required min={1} className="max-w-40" />
            </div>
            <div className="flex flex-col gap-2 pt-1">
              <Button type="submit" className="w-full">{editService ? "Update Service" : "Create Service"}</Button>
              {editService?.is_active && (
                <Button
                  type="button"
                  variant="destructive"
                  className="w-full"
                  onClick={() => { setDialogOpen(false); openDeleteDialog(editService); }}
                >
                  Deactivate Service
                </Button>
              )}
              {editService && !editService.is_active && (
                <Button
                  type="button"
                  variant="outline"
                  className="w-full"
                  onClick={async () => { setDialogOpen(false); await handleReactivate(editService); }}
                >
                  Reactivate Service
                </Button>
              )}
            </div>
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
