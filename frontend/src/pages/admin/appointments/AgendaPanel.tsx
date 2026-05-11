import { Card, CardHeader, CardTitle, CardContent, Badge } from "../../../components/ui";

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

function formatDayHeader(dateStr: string): string {
  return new Date(dateStr).toLocaleDateString(undefined, {
    weekday: "short",
    day: "numeric",
    month: "short",
  });
}

function formatTime(iso: string): string {
  return new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

/** Returns a local YYYY-MM-DD key for grouping. */
function localDateKey(iso: string): string {
  const d = new Date(iso);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

export default function AgendaPanel({
  appointments,
  onSelect,
}: {
  appointments: Appointment[];
  onSelect: (a: Appointment) => void;
}) {
  const sorted = [...appointments].sort(
    (a, b) => new Date(a.start_time).getTime() - new Date(b.start_time).getTime()
  );

  // Group by local date
  const groups: { dateKey: string; items: Appointment[] }[] = [];
  for (const appt of sorted) {
    const key = localDateKey(appt.start_time);
    const last = groups[groups.length - 1];
    if (last && last.dateKey === key) {
      last.items.push(appt);
    } else {
      groups.push({ dateKey: key, items: [appt] });
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Agenda</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4 max-h-[calc(100vh-280px)] overflow-y-auto pr-1">
        {groups.length === 0 && (
          <p className="text-sm text-gray-400 py-4 text-center">No appointments</p>
        )}
        {groups.map(({ dateKey, items }) => (
          <div key={dateKey}>
            {/* Day header */}
            <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wide mb-1 px-1">
              {formatDayHeader(items[0].start_time)}
            </p>
            <div className="space-y-1">
              {items.map((a) => (
                <button
                  key={a.id}
                  className="w-full text-left p-3 rounded-md border border-gray-100 hover:border-gray-300 hover:bg-gray-50 transition-colors"
                  onClick={() => onSelect(a)}
                >
                  {/* Row 1: customer + status badge */}
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-sm font-medium truncate pr-2">
                      {a.customer_name || "(no customer)"}
                    </span>
                    <Badge
                      variant={
                        a.status === "cancelled"
                          ? "destructive"
                          : a.status === "pending_confirmation"
                          ? "warning"
                          : "success"
                      }
                    >
                      {a.status === "cancelled"
                        ? "CXL"
                        : a.status === "pending_confirmation"
                        ? "Pending"
                        : "OK"}
                    </Badge>
                  </div>

                  {/* Row 2: service name */}
                  {a.service_name && (
                    <p className="text-xs font-medium text-foreground truncate mb-0.5">
                      {a.service_name}
                    </p>
                  )}

                  {/* Row 3: time + employee */}
                  <div className="flex items-center gap-2 text-xs text-gray-500">
                    <span>
                      {formatTime(a.start_time)}
                      {" – "}
                      {formatTime(a.end_time)}
                    </span>
                    {a.employee_name && (
                      <>
                        <span className="text-gray-300">·</span>
                        <span className="truncate">with {a.employee_name}</span>
                      </>
                    )}
                  </div>
                </button>
              ))}
            </div>
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
