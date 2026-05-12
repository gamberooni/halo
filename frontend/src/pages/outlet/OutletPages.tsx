import { useOutlet } from "../../lib/outletContext";
import AppointmentsPage from "../admin/appointments/AppointmentsPage";
import EmployeesPage from "../admin/employees/EmployeesPage";
import OutletServicesPage from "./services/OutletServicesPage";
import CustomersPage from "../admin/customers/CustomersPage";
import AvailabilityPage from "../admin/availability/AvailabilityPage";
import LiveQueuePage from "../admin/live-queue/LiveQueuePage";
import ClosuresPage from "../admin/closures/ClosuresPage";

export function OutletAppointmentsPage() {
  const { selectedOutletId } = useOutlet();
  return <AppointmentsPage outletId={selectedOutletId ?? undefined} />;
}

export function OutletEmployeesPage() {
  const { selectedOutletId } = useOutlet();
  return <EmployeesPage outletId={selectedOutletId ?? undefined} hideOutletColumn hideOutletAssignment />;
}

export function OutletServicesPageWrapper() {
  const { selectedOutletId } = useOutlet();
  return <OutletServicesPage outletId={selectedOutletId ?? undefined} />;
}

export function OutletCustomersPage() {
  const { selectedOutletId } = useOutlet();
  return <CustomersPage outletId={selectedOutletId ?? undefined} />;
}

export function OutletAvailabilityPage() {
  const { selectedOutletId } = useOutlet();
  return <AvailabilityPage outletId={selectedOutletId ?? undefined} />;
}

export function OutletLiveQueuePage() {
  const { selectedOutletId } = useOutlet();
  return <LiveQueuePage outletId={selectedOutletId ?? undefined} />;
}

export function OutletClosuresPage() {
  const { selectedOutletId } = useOutlet();
  return <ClosuresPage outletId={selectedOutletId ?? undefined} />;
}
