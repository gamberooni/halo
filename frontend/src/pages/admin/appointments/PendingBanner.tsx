import { toast } from "sonner";
import api from "../../../api/axios-instance";
import { Button } from "../../../components/ui";
import type { Appointment } from "./types";

interface PendingBannerProps {
  pendingAppts: Appointment[];
  canManage: boolean;
  isStaff: boolean;
  onSelect: (a: Appointment) => void;
  onConfirm: (confirmCallback: () => Promise<void>) => void;
  onRefresh: () => Promise<void>;
}

export function PendingBanner({
  pendingAppts,
  canManage,
  isStaff,
  onSelect,
  onConfirm,
  onRefresh,
}: PendingBannerProps) {
  return (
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
                onClick={() => onSelect(a)}
              >
                View
              </Button>
              {canManage && (
                <>
                  <Button
                    onClick={async () => {
                        try {
                          await api.post(`/appointments/${a.id}/confirm`);
                          await onRefresh();
                        } catch (e) {
                          console.error("Failed to confirm appointment", e);
                          toast.error("Failed to confirm appointment");
                      }
                    }}
                  >
                    Confirm
                  </Button>
                  <Button
                    variant="destructive"
                    onClick={() => {
                      onConfirm(async () => {
                          try {
                            await api.delete(`/appointments/${a.id}`);
                            await onRefresh();
                          } catch (e) {
                            console.error("Failed to decline appointment", e);
                            toast.error("Failed to decline appointment");
                        }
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
  );
}
