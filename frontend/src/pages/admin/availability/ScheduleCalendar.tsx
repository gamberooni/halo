import { useState, useCallback, useEffect, useRef } from "react";
import FullCalendar from "@fullcalendar/react";
import timeGridPlugin from "@fullcalendar/timegrid";
import dayGridPlugin from "@fullcalendar/daygrid";
import interactionPlugin from "@fullcalendar/interaction";
import type { EventClickArg, DatesSetArg } from "@fullcalendar/core";
import api from "../../../api/axios-instance";

interface Employee {
  id: string;
  name: string;
}

interface CalendarBlock {
  employee_id: string;
  date: string;
  start_time: string;
  end_time: string;
  type: "schedule" | "rule" | "override";
  is_day_off: boolean;
  notes: string | null;
  schedule_id: string | null;
  override_id: string | null;
}

const EMPLOYEE_COLORS = [
  "#4f46e5", "#0891b2", "#059669", "#d97706",
  "#dc2626", "#7c3aed", "#db2777", "#2563eb",
];

function getEmployeeColor(index: number): string {
  return EMPLOYEE_COLORS[index % EMPLOYEE_COLORS.length];
}

export default function ScheduleCalendar() {
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [selectedEmployeeId, setSelectedEmployeeId] = useState<string>("");
  const [blocks, setBlocks] = useState<CalendarBlock[]>([]);
  const calendarRef = useRef<FullCalendar>(null);

  useEffect(() => {
    api.get("/employees", { params: { include_inactive: false } }).then((r) => {
      setEmployees(r.data ?? []);
    });
  }, []);

  function buildEmployeeMap() {
    return Object.fromEntries(employees.map((e) => [e.id, e]));
  }

  function getEmployeeTitle(empId: string) {
    const map = buildEmployeeMap();
    return map[empId]?.name ?? empId;
  }

  const fetchCalendar = useCallback(
    async (from: string, to: string, empId: string | null) => {
      const params: Record<string, string> = { from, to };
      if (empId) params.employee_id = empId;
      try {
        const res = await api.get("/availability/calendar", { params });
        setBlocks(res.data ?? []);
      } catch {
        setBlocks([]);
      }
    },
    [],
  );

  function handleDatesSet(info: DatesSetArg) {
    const from = info.start.toISOString().slice(0, 10);
    const to = info.end.toISOString().slice(0, 10);
    fetchCalendar(from, to, selectedEmployeeId || null);
  }

  useEffect(() => {
    const calApi = calendarRef.current?.getApi();
    if (calApi) {
      const from = calApi.view.activeStart.toISOString().slice(0, 10);
      const to = calApi.view.activeEnd.toISOString().slice(0, 10);
      fetchCalendar(from, to, selectedEmployeeId || null);
    }
  }, [selectedEmployeeId]);

  const employeeColorMap = useCallback(() => {
    const map: Record<string, string> = {};
    employees.forEach((e, i) => {
      map[e.id] = getEmployeeColor(i);
    });
    return map;
  }, [employees]);

  const events = blocks
    .filter((b) => !b.is_day_off)
    .map((b) => {
      const date = b.date;
      const title = `${getEmployeeTitle(b.employee_id)} — ${b.start_time}-${b.end_time}`;
      const colors = employeeColorMap();
      const color = colors[b.employee_id] ?? "#6b7280";

      if (b.type === "override") {
        return {
          id: b.override_id ?? `ov-${b.employee_id}-${b.date}-${b.start_time}`,
          title,
          start: `${date}T${b.start_time}`,
          end: `${date}T${b.end_time}`,
          backgroundColor: "#f59e0b",
          borderColor: "#d97706",
          textColor: "#1f2937",
          extendedProps: {
            block: b,
            employeeName: getEmployeeTitle(b.employee_id),
          },
        };
      }

      return {
        id: b.schedule_id ?? `blk-${b.employee_id}-${b.date}-${b.start_time}`,
        title: "",
        start: `${date}T${b.start_time}`,
        end: `${date}T${b.end_time}`,
        display: "background",
        backgroundColor: color,
        extendedProps: {
          block: b,
          employeeName: getEmployeeTitle(b.employee_id),
        },
      };
    });

  const dayOffEvents = blocks
    .filter((b) => b.is_day_off)
    .map((b) => ({
      id: b.override_id ?? `do-${b.employee_id}-${b.date}`,
      title: `⚠ OFF: ${getEmployeeTitle(b.employee_id)}`,
      start: b.date,
      allDay: true,
      backgroundColor: "#fecaca",
      borderColor: "#f87171",
      textColor: "#991b1b",
      extendedProps: {
        block: b,
        employeeName: getEmployeeTitle(b.employee_id),
      },
    }));

  const allEvents = [...events, ...dayOffEvents];

  async function handleDeleteSchedule(block: CalendarBlock) {
    if (!block.schedule_id) return;
    if (!confirm(`Delete schedule for ${getEmployeeTitle(block.employee_id)} on ${block.date}?`)) return;
    await api.delete(`/availability/schedules/${block.schedule_id}`);
    const calApi = calendarRef.current?.getApi();
    if (calApi) {
      const from = calApi.view.activeStart.toISOString().slice(0, 10);
      const to = calApi.view.activeEnd.toISOString().slice(0, 10);
      fetchCalendar(from, to, selectedEmployeeId || null);
    }
  }

  async function handleDeleteOverride(block: CalendarBlock) {
    if (!block.override_id) return;
    if (!confirm(`Delete override for ${getEmployeeTitle(block.employee_id)} on ${block.date}?`)) return;
    await api.delete(`/availability/overrides/${block.override_id}`);
    const calApi = calendarRef.current?.getApi();
    if (calApi) {
      const from = calApi.view.activeStart.toISOString().slice(0, 10);
      const to = calApi.view.activeEnd.toISOString().slice(0, 10);
      fetchCalendar(from, to, selectedEmployeeId || null);
    }
  }

  function handleEventClick(info: EventClickArg) {
    const block = info.event.extendedProps.block as CalendarBlock;

    if (block.is_day_off) {
      alert(
        `Employee: ${getEmployeeTitle(block.employee_id)}\nDate: ${block.date}\nStatus: Day Off\nNotes: ${block.notes ?? "—"}`,
      );
      return;
    }

    const typeLabel =
      block.type === "override" ? "Override" : block.type === "schedule" ? "Schedule" : "Rule";

    if (block.type === "override") {
      if (confirm(
        `Employee: ${getEmployeeTitle(block.employee_id)}\nDate: ${block.date}\nTime: ${block.start_time}-${block.end_time}\nType: ${typeLabel}\nNotes: ${block.notes ?? "—"}\n\nDelete this override?`,
      )) {
        handleDeleteOverride(block);
      }
    } else if (block.type === "schedule") {
      if (confirm(
        `Employee: ${getEmployeeTitle(block.employee_id)}\nDate: ${block.date}\nTime: ${block.start_time}-${block.end_time}\nType: ${typeLabel}\nNotes: ${block.notes ?? "—"}\n\nDelete this schedule?`,
      )) {
        handleDeleteSchedule(block);
      }
    } else {
      alert(
        `Employee: ${getEmployeeTitle(block.employee_id)}\nDate: ${block.date}\nTime: ${block.start_time}-${block.end_time}\nType: ${typeLabel}\nNotes: ${block.notes ?? "—"}`,
      );
    }
  }

  const selectClass =
    "h-10 rounded-md border border-gray-300 px-3 text-sm focus:outline-none focus:ring-2 focus:ring-gray-500";

  return (
    <div>
      <div className="flex items-center gap-4 mb-4">
        <div>
          <label className="block text-sm font-medium mb-1">Employee</label>
          <select
            className={selectClass}
            value={selectedEmployeeId}
            onChange={(e) => setSelectedEmployeeId(e.target.value)}
          >
            <option value="">All employees</option>
            {employees.map((e) => (
              <option key={e.id} value={e.id}>
                {e.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      <FullCalendar
        ref={calendarRef}
        plugins={[timeGridPlugin, dayGridPlugin, interactionPlugin]}
        initialView="timeGridWeek"
        headerToolbar={{
          left: "prev,next today",
          center: "title",
          right: "dayGridMonth,timeGridWeek,timeGridDay",
        }}
        height="auto"
        allDaySlot={true}
        slotMinTime="06:00:00"
        slotMaxTime="22:00:00"
        events={allEvents}
        datesSet={handleDatesSet}
        eventClick={handleEventClick}
        eventDisplay="block"
      />
    </div>
  );
}
