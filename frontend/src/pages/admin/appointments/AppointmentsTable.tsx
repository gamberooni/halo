import { useState } from "react";
import api from "../../../api/axios-instance";
import {
  Table,
  TableHeader,
  TableBody,
  TableRow,
  TableHead,
  TableCell,
  Badge,
  Button,
} from "../../../components/ui";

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

type SortField = "start_time" | "customer_name" | "employee_name" | "service_name" | "status";
type SortDir = "asc" | "desc";

export default function AppointmentsTable({
  appointments,
  showCancelled,
  onSelect,
  onRefresh,
}: {
  appointments: Appointment[];
  showCancelled: boolean;
  onSelect: (a: Appointment) => void;
  onRefresh: () => void;
}) {
  const [sortField, setSortField] = useState<SortField>("start_time");
  const [sortDir, setSortDir] = useState<SortDir>("asc");

  const filtered = showCancelled
    ? appointments
    : appointments.filter((a) => a.status !== "cancelled");

  const sorted = [...filtered].sort((a, b) => {
    const aVal = a[sortField] || "";
    const bVal = b[sortField] || "";
    const cmp = aVal < bVal ? -1 : aVal > bVal ? 1 : 0;
    return sortDir === "asc" ? cmp : -cmp;
  });

  function handleSort(field: SortField) {
    if (sortField === field) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortField(field);
      setSortDir("asc");
    }
  }

  const sortArrow = (field: SortField) => {
    if (sortField !== field) return "";
    return sortDir === "asc" ? " ↑" : " ↓";
  };

  async function handleCancel(appt: Appointment) {
    if (confirm("Cancel this appointment?")) {
      await api.delete(`/appointments/${appt.id}`);
      onRefresh();
    }
  }

  return (
    <div className="bg-white rounded-lg border border-gray-200">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead onClick={() => handleSort("start_time")}>
              Date / Time{sortArrow("start_time")}
            </TableHead>
            <TableHead onClick={() => handleSort("customer_name")}>
              Customer{sortArrow("customer_name")}
            </TableHead>
            <TableHead>Contact</TableHead>
            <TableHead onClick={() => handleSort("service_name")}>
              Service{sortArrow("service_name")}
            </TableHead>
            <TableHead onClick={() => handleSort("employee_name")}>
              Employee{sortArrow("employee_name")}
            </TableHead>
            <TableHead onClick={() => handleSort("status")}>
              Status{sortArrow("status")}
            </TableHead>
            <TableHead>Actions</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {sorted.map((a) => (
            <TableRow
              key={a.id}
              onClick={() => onSelect(a)}
              className={a.status === "cancelled" ? "opacity-50" : ""}
            >
              <TableCell>
                <div className="text-sm font-medium">
                  {new Date(a.start_time).toLocaleDateString()}
                </div>
                <div className="text-xs text-gray-500">
                  {new Date(a.start_time).toLocaleTimeString([], {
                    hour: "2-digit",
                    minute: "2-digit",
                  })}
                  {" – "}
                  {new Date(a.end_time).toLocaleTimeString([], {
                    hour: "2-digit",
                    minute: "2-digit",
                  })}
                </div>
              </TableCell>
              <TableCell>
                <span className="text-sm font-medium">
                  {a.customer_name || "(no customer)"}
                </span>
              </TableCell>
              <TableCell>
                <div className="text-xs text-gray-500">
                  {a.customer_email && <div>{a.customer_email}</div>}
                  {a.customer_phone && <div>{a.customer_phone}</div>}
                  {!a.customer_email && !a.customer_phone && "—"}
                </div>
              </TableCell>
              <TableCell>
                <span className="text-sm">{a.service_name || a.title || "—"}</span>
              </TableCell>
              <TableCell>
                <span className="text-sm">{a.employee_name || "(unassigned)"}</span>
              </TableCell>
              <TableCell>
                <Badge
                  variant={a.status === "cancelled" ? "destructive" : "success"}
                >
                  {a.status}
                </Badge>
              </TableCell>
              <TableCell>
                {a.status !== "cancelled" && (
                  <Button
                    variant="ghost"
                    className="text-xs h-7 px-2 text-red-600 hover:text-red-700"
                    onClick={(ev) => {
                      ev.stopPropagation();
                      handleCancel(a);
                    }}
                  >
                    Cancel
                  </Button>
                )}
              </TableCell>
            </TableRow>
          ))}
          {sorted.length === 0 && (
            <TableRow>
              <TableCell className="text-center text-gray-400 py-8" colSpan={7}>
                No appointments found
              </TableCell>
            </TableRow>
          )}
        </TableBody>
      </Table>
    </div>
  );
}
