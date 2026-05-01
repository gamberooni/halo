import { useAuth } from "../../lib/auth";
import { useOutlet } from "../../lib/outletContext";
import AppointmentsPage from "../admin/appointments/AppointmentsPage";

export function StaffAppointmentsPage() {
  const { user } = useAuth();
  const { selectedOutletId } = useOutlet();

  if (!user?.employee_id) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center text-gray-500">
          <p className="text-lg font-medium mb-2">No Employee Linked</p>
          <p className="text-sm">
            Your account is not linked to an employee record. Please contact your administrator.
          </p>
        </div>
      </div>
    );
  }

  return (
    <AppointmentsPage
      employeeId={user.employee_id}
      outletId={selectedOutletId ?? undefined}
      hideEmployeeFilter
    />
  );
}
