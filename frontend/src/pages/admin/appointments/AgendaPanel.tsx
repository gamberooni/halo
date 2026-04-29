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

  return (
    <Card>
      <CardHeader>
        <CardTitle>Agenda</CardTitle>
      </CardHeader>
      <CardContent className="space-y-2 max-h-[calc(100vh-280px)] overflow-y-auto">
        {sorted.length === 0 && (
          <p className="text-sm text-gray-400 py-4 text-center">No appointments</p>
        )}
        {sorted.map((a) => (
          <button
            key={a.id}
            className="w-full text-left p-3 rounded-md border border-gray-100 hover:border-gray-300 hover:bg-gray-50 transition-colors"
            onClick={() => onSelect(a)}
          >
            <div className="flex items-center justify-between mb-1">
              <span className="text-sm font-medium truncate pr-2">
                {a.customer_name || "(no customer)"}
              </span>
              <Badge variant={a.status === "cancelled" ? "destructive" : "success"}>
                {a.status === "cancelled" ? "CXL" : "OK"}
              </Badge>
            </div>
            <p className="text-xs text-gray-500">
              {new Date(a.start_time).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
              {" – "}
              {new Date(a.end_time).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
            </p>
            <div className="flex gap-2 mt-1">
              {a.service_name && (
                <span className="text-xs text-gray-400 truncate">{a.service_name}</span>
              )}
              {a.employee_name && (
                <span className="text-xs text-gray-400 truncate">with {a.employee_name}</span>
              )}
            </div>
          </button>
        ))}
      </CardContent>
    </Card>
  );
}
