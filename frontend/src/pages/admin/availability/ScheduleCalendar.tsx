import { useState, useCallback, useEffect, useRef, useMemo } from "react";
import FullCalendar from "@fullcalendar/react";
import timeGridPlugin from "@fullcalendar/timegrid";
import dayGridPlugin from "@fullcalendar/daygrid";
import interactionPlugin from "@fullcalendar/interaction";
import type { EventClickArg, DatesSetArg } from "@fullcalendar/core";
import api from "../../../api/axios-instance";
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from "../../../components/ui";
import { CALENDAR_SLOT_MIN_TIME, CALENDAR_SLOT_MAX_TIME } from "../../../lib/constants";
import { cssVar } from "../../../lib/utils";

interface Employee {
  id: string;
  name: string;
}

interface CalendarBlock {
  employee_id: string;
  employee_name: string | null;
  date: string;
  start_time: string;
  end_time: string;
  type: "schedule" | "rule" | "override" | "leave" | "closure";
  is_day_off: boolean;
  notes: string | null;
  schedule_id: string | null;
  override_id: string | null;
  leave_id: string | null;
  closure_id: string | null;
}

interface Outlet {
  id: string;
  name: string;
}

const LEAVE_TYPE_LABELS: Record<string, string> = {
  annual_leave: "Annual Leave",
  sick_leave: "Sick Leave",
  maternity_leave: "Maternity Leave",
  paternity_leave: "Paternity Leave",
  emergency_leave: "Emergency Leave",
  other: "Other Leave",
};

const EMPLOYEE_COLORS = [
  "--color-cal-emp-1",
  "--color-cal-emp-2",
  "--color-cal-emp-3",
  "--color-cal-emp-4",
  "--color-cal-emp-5",
  "--color-cal-emp-6",
  "--color-cal-emp-7",
  "--color-cal-emp-8",
];

function getEmployeeColor(index: number): string {
  return cssVar(EMPLOYEE_COLORS[index % EMPLOYEE_COLORS.length]);
}

interface MergedBlock {
  employee_id: string;
  type: CalendarBlock["type"];
  start_date: string;
  end_date: string;
  notes: string | null;
  leave_id: string | null;
  closure_id: string | null;
  override_id: string | null;
  schedule_id: string | null;
  is_day_off: boolean;
}

/**
 * Partition calendar blocks into working slots and merged day-off ranges.
 *
 * Day-off blocks with the same `leave_id` and consecutive dates are merged
 * into a single multi-day block to reduce visual clutter in FullCalendar.
 * Working (non-day-off) blocks are returned as-is.
 *
 * @param blocks  Raw calendar blocks from the availability API.
 * @returns       `{ workingBlocks, mergedDayOffs }` ready for FullCalendar events.
 */
export function mergeCalendarBlocks(blocks: CalendarBlock[]): {
  workingBlocks: CalendarBlock[];
  mergedDayOffs: MergedBlock[];
} {
  const workingBlocks: CalendarBlock[] = [];
  const dayOffBlocks: CalendarBlock[] = [];

  for (const b of blocks) {
    if ((b.type === "schedule" || b.type === "rule") && !b.is_day_off) {
      workingBlocks.push(b);
    } else {
      dayOffBlocks.push(b);
    }
  }

  function groupKey(b: CalendarBlock): string {
    const entityId = b.leave_id ?? b.closure_id ?? b.notes ?? "";
    return `${b.employee_id}::${b.type}::${entityId}`;
  }

  dayOffBlocks.sort((a, b) => {
    const ka = groupKey(a);
    const kb = groupKey(b);
    if (ka !== kb) return ka < kb ? -1 : 1;
    return a.date < b.date ? -1 : 1;
  });

  const merged: MergedBlock[] = [];
  let i = 0;
  while (i < dayOffBlocks.length) {
    const current = dayOffBlocks[i];
    const key = groupKey(current);
    let runEnd = current.date;
    let j = i + 1;
    while (j < dayOffBlocks.length && groupKey(dayOffBlocks[j]) === key) {
      const nextDate = new Date(runEnd);
      nextDate.setDate(nextDate.getDate() + 1);
      const nextDateStr = nextDate.toISOString().slice(0, 10);
      if (dayOffBlocks[j].date === nextDateStr) {
        runEnd = dayOffBlocks[j].date;
        j++;
      } else {
        break;
      }
    }
    const endDate = new Date(runEnd);
    endDate.setDate(endDate.getDate() + 1);
    merged.push({
      employee_id: current.employee_id,
      type: current.type,
      start_date: current.date,
      end_date: endDate.toISOString().slice(0, 10),
      notes: current.notes,
      leave_id: current.leave_id,
      closure_id: current.closure_id,
      override_id: current.override_id,
      schedule_id: current.schedule_id,
      is_day_off: current.is_day_off,
    });
    i = j;
  }

  return { workingBlocks, mergedDayOffs: merged };
}

export default function ScheduleCalendar({ outletId: outletIdProp }: { outletId?: string } = {}) {
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [outlets, setOutlets] = useState<Outlet[]>([]);
  const [selectedEmployeeId, setSelectedEmployeeId] = useState<string>("");
  // When an outletId is passed from the parent, lock the outlet filter to it
  const [selectedOutletId, setSelectedOutletId] = useState<string>(outletIdProp ?? "");
  const [blocks, setBlocks] = useState<CalendarBlock[]>([]);
  const calendarRef = useRef<FullCalendar>(null);
  const [confirmState, setConfirmState] = useState<{ open: boolean; message: string; onConfirm: () => void }>({ open: false, message: "", onConfirm: () => {} });

  useEffect(() => {
    const empParams: Record<string, string | boolean> = { include_inactive: false };
    if (outletIdProp) empParams.outlet_id = outletIdProp;
    api.get("/employees", { params: empParams }).then((r) => {
      setEmployees(r.data ?? []);
    });
    api.get("/outlets", { params: { include_inactive: false } }).then((r) => {
      setOutlets(r.data ?? []);
    });
    if (outletIdProp) setSelectedOutletId(outletIdProp);
  }, [outletIdProp]);

  const employeeNameCache = useMemo(() => {
    const cache: Record<string, string> = {};
    for (const b of blocks) {
      if (b.employee_name && !cache[b.employee_id]) {
        cache[b.employee_id] = b.employee_name;
      }
    }
    for (const e of employees) {
      if (!cache[e.id]) cache[e.id] = e.name;
    }
    return cache;
  }, [blocks, employees]);

  function getEmployeeTitle(empId: string) {
    return employeeNameCache[empId] ?? empId;
  }

  const fetchCalendar = useCallback(
    async (from: string, to: string, empId: string | null, outletId: string | null) => {
      const params: Record<string, string> = { from, to };
      if (empId) params.employee_id = empId;
      if (outletId) params.outlet_id = outletId;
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
    fetchCalendar(from, to, selectedEmployeeId || null, selectedOutletId || null);
  }

  useEffect(() => {
    const calApi = calendarRef.current?.getApi();
    if (calApi) {
      const from = calApi.view.activeStart.toISOString().slice(0, 10);
      const to = calApi.view.activeEnd.toISOString().slice(0, 10);
      fetchCalendar(from, to, selectedEmployeeId || null, selectedOutletId || null);
    }
  }, [selectedEmployeeId, selectedOutletId]);

  const employeeColorMap = useCallback(() => {
    const map: Record<string, string> = {};
    employees.forEach((e, i) => {
      map[e.id] = getEmployeeColor(i);
    });
    return map;
  }, [employees]);

  const { workingBlocks, mergedDayOffs } = mergeCalendarBlocks(blocks);

  const events = workingBlocks
    .map((b) => {
      const date = b.date;
      const title = `${getEmployeeTitle(b.employee_id)} — ${b.start_time}-${b.end_time}`;
      const colors = employeeColorMap();
      const color = colors[b.employee_id] ?? cssVar("--color-cal-emp-unknown");

      if (b.type === "override") {
        return {
          id: b.override_id ?? `ov-${b.employee_id}-${b.date}-${b.start_time}`,
          title,
          start: `${date}T${b.start_time}`,
          end: `${date}T${b.end_time}`,
          backgroundColor: cssVar("--color-cal-override-bg"),
          borderColor: cssVar("--color-cal-override-border"),
          textColor: cssVar("--color-cal-override-text"),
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

  const dayOffEvents = mergedDayOffs.map((b) => {
      if (b.type === "closure") {
        const closureName = b.notes || "Outlet Closed";
        return {
          id: b.closure_id ?? `cl-${b.employee_id}-${b.start_date}`,
          title: `Closed: ${closureName}`,
          start: b.start_date,
          end: b.end_date !== b.start_date ? b.end_date : undefined,
          allDay: true,
          backgroundColor: cssVar("--color-cal-closure-bg"),
          borderColor: cssVar("--color-cal-closure-border"),
          textColor: cssVar("--color-cal-closure-text"),
          classNames: ["cursor-default"],
          extendedProps: {
            block: b,
            employeeName: getEmployeeTitle(b.employee_id),
          },
        };
      }

      if (b.type === "leave") {
        const leaveType = LEAVE_TYPE_LABELS[b.notes ?? ""] ?? "Leave";
        return {
          id: b.leave_id ?? `lv-${b.employee_id}-${b.start_date}`,
          title: `${getEmployeeTitle(b.employee_id)} — ${leaveType}`,
          start: b.start_date,
          end: b.end_date !== b.start_date ? b.end_date : undefined,
          allDay: true,
          backgroundColor: cssVar("--color-cal-leave-bg"),
          borderColor: cssVar("--color-cal-leave-border"),
          textColor: cssVar("--color-cal-leave-text"),
          extendedProps: {
            block: b,
            employeeName: getEmployeeTitle(b.employee_id),
          },
        };
      }

      return {
        id: b.override_id ?? `do-${b.employee_id}-${b.start_date}`,
        title: `\u26A0 OFF: ${getEmployeeTitle(b.employee_id)}`,
        start: b.start_date,
        end: b.end_date !== b.start_date ? b.end_date : undefined,
        allDay: true,
        backgroundColor: cssVar("--color-cal-dayoff-bg"),
        borderColor: cssVar("--color-cal-dayoff-border"),
        textColor: cssVar("--color-cal-dayoff-text"),
        extendedProps: {
          block: b,
          employeeName: getEmployeeTitle(b.employee_id),
        },
      };
    });

  const allEvents = [...events, ...dayOffEvents];

  async function handleDeleteSchedule(block: CalendarBlock) {
    if (!block.schedule_id) return;
    setConfirmState({
      open: true,
      message: `Delete schedule for ${getEmployeeTitle(block.employee_id)} on ${block.date}?`,
      onConfirm: async () => {
        await api.delete(`/availability/schedules/${block.schedule_id}`);
        const calApi = calendarRef.current?.getApi();
        if (calApi) {
          const from = calApi.view.activeStart.toISOString().slice(0, 10);
          const to = calApi.view.activeEnd.toISOString().slice(0, 10);
          await fetchCalendar(from, to, selectedEmployeeId || null, selectedOutletId || null);
        }
      },
    });
  }

  async function handleDeleteOverride(block: CalendarBlock) {
    if (!block.override_id) return;
    setConfirmState({
      open: true,
      message: `Delete override for ${getEmployeeTitle(block.employee_id)} on ${block.date}?`,
      onConfirm: async () => {
        await api.delete(`/availability/overrides/${block.override_id}`);
        const calApi = calendarRef.current?.getApi();
        if (calApi) {
          const from = calApi.view.activeStart.toISOString().slice(0, 10);
          const to = calApi.view.activeEnd.toISOString().slice(0, 10);
          await fetchCalendar(from, to, selectedEmployeeId || null, selectedOutletId || null);
        }
      },
    });
  }

  async function handleDeleteLeave(block: CalendarBlock) {
    if (!block.leave_id) return;
    await api.delete(`/employees/${block.employee_id}/leave/${block.leave_id}`);
    const calApi = calendarRef.current?.getApi();
    if (calApi) {
      const from = calApi.view.activeStart.toISOString().slice(0, 10);
      const to = calApi.view.activeEnd.toISOString().slice(0, 10);
      await fetchCalendar(from, to, selectedEmployeeId || null, selectedOutletId || null);
    }
  }

  function handleEventClick(info: EventClickArg) {
    const block = info.event.extendedProps.block as MergedBlock | CalendarBlock;

    if (block.type === "closure") {
      alert(
        `Closure: ${block.notes || "Outlet Closed"}\nDate: ${"start_date" in block ? block.start_date + " to " + block.end_date : (block as CalendarBlock).date}\n\nClosures are managed from the Closures page.`,
      );
      return;
    }

    if (block.type === "leave") {
      const leaveType = LEAVE_TYPE_LABELS[block.notes ?? ""] ?? "Leave";
      setConfirmState({
        open: true,
        message:
          `Employee: ${getEmployeeTitle(block.employee_id)}\n` +
          `Date: ${"start_date" in block ? block.start_date + " to " + block.end_date : (block as CalendarBlock).date}\n` +
          `Status: ${leaveType}\n\nDelete this leave record?`,
        onConfirm: () => { handleDeleteLeave(block as CalendarBlock); },
      });
      return;
    }

    if (block.is_day_off) {
      alert(
        `Employee: ${getEmployeeTitle(block.employee_id)}\n` +
        `Date: ${"start_date" in block ? block.start_date + " to " + block.end_date : (block as CalendarBlock).date}\n` +
        `Status: Day Off\nNotes: ${block.notes ?? "\u2014"}`,
      );
      return;
    }

    const b = block as CalendarBlock;
    const typeLabel =
      b.type === "override" ? "Override" : b.type === "schedule" ? "Schedule" : "Rule";

    if (b.type === "override") {
      setConfirmState({
        open: true,
        message: `Employee: ${getEmployeeTitle(b.employee_id)}\nDate: ${b.date}\nTime: ${b.start_time}-${b.end_time}\nType: ${typeLabel}\nNotes: ${b.notes ?? "—"}\n\nDelete this override?`,
        onConfirm: () => { handleDeleteOverride(b); },
      });
    } else if (b.type === "schedule") {
      setConfirmState({
        open: true,
        message: `Employee: ${getEmployeeTitle(b.employee_id)}\nDate: ${b.date}\nTime: ${b.start_time}-${b.end_time}\nType: ${typeLabel}\nNotes: ${b.notes ?? "—"}\n\nDelete this schedule?`,
        onConfirm: () => { handleDeleteSchedule(b); },
      });
    } else {
      alert(
        `Employee: ${getEmployeeTitle(b.employee_id)}\nDate: ${b.date}\nTime: ${b.start_time}-${b.end_time}\nType: ${typeLabel}\nNotes: ${b.notes ?? "—"}`,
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
        <div>
          <label className="block text-sm font-medium mb-1">Outlet</label>
          <select
            className={selectClass}
            value={selectedOutletId}
            onChange={(e) => setSelectedOutletId(e.target.value)}
          >
            <option value="">All outlets</option>
            {outlets.map((o) => (
              <option key={o.id} value={o.id}>
                {o.name}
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
        slotMinTime={CALENDAR_SLOT_MIN_TIME}
        slotMaxTime={CALENDAR_SLOT_MAX_TIME}
        events={allEvents}
        datesSet={handleDatesSet}
        eventClick={handleEventClick}
        eventDisplay="block"
      />

      <AlertDialog open={confirmState.open} onOpenChange={(v) => !v && setConfirmState((s) => ({ ...s, open: false }))}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Confirm Action</AlertDialogTitle>
            <AlertDialogDescription>{confirmState.message}</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={() => { confirmState.onConfirm(); setConfirmState((s) => ({ ...s, open: false })); }}>
              Confirm
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
