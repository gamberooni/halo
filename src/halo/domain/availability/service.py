from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, UTC
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.appointments.dao import AppointmentDAO
from halo.domain.appointments.models import Appointment
from halo.domain.availability.dao import (
    AvailabilityRuleDAO,
    EmployeeScheduleDAO,
    AvailabilityOverrideDAO,
)
from halo.domain.availability.models import (
    AvailabilityRule,
    EmployeeSchedule,
    AvailabilityOverride,
    CalendarBlock,
    TimeSlot,
)
from halo.domain.closures.dao import BusinessClosureDAO
from halo.domain.closures.models import BusinessClosure
from halo.domain.leaves.dao import EmployeeLeaveDAO
from halo.domain.leaves.models import EmployeeLeave
from halo.exceptions import BadRequestError

_MAX_CALENDAR_RANGE_DAYS = 42

_WindowResult = tuple[str, str] | None


@dataclass
class AvailabilityService:
    """Central availability engine: free-slot queries, calendar blocks, and schedule management."""

    session: AsyncSession
    _appt_dao: AppointmentDAO = field(init=False)
    _rule_dao: AvailabilityRuleDAO = field(init=False)
    _schedule_dao: EmployeeScheduleDAO = field(init=False)
    _override_dao: AvailabilityOverrideDAO = field(init=False)
    _closure_dao: BusinessClosureDAO = field(init=False)
    _leave_dao: EmployeeLeaveDAO = field(init=False)

    def __post_init__(self) -> None:
        self._appt_dao = AppointmentDAO(self.session)
        self._rule_dao = AvailabilityRuleDAO(self.session)
        self._schedule_dao = EmployeeScheduleDAO(self.session)
        self._override_dao = AvailabilityOverrideDAO(self.session)
        self._closure_dao = BusinessClosureDAO(self.session)
        self._leave_dao = EmployeeLeaveDAO(self.session)

    async def _resolve_window_for_date(
        self,
        date: datetime,
        employee_id: str,
    ) -> _WindowResult:
        """Resolve the working window for an employee on a date via override → schedule → rules.

        Returns (start_time_str, end_time_str) from an override, the sentinel
        (_USE_SCHEDULES, _USE_SCHEDULES) when schedule rows exist, the sentinel
        (_USE_RULES, _USE_RULES) when only rules apply, or None when the day
        is a leave/day-off with no availability.
        """
        on_leave = await self._leave_dao.is_on_leave(employee_id, date.date())
        if on_leave:
            return None

        override = await self._override_dao.get_for_date(employee_id, date.date())
        if override is not None:
            if override.is_day_off:
                return None
            return (override.start_time, override.end_time)

        schedules = await self._schedule_dao.list_by_range(
            date.date(), date.date(), employee_id=employee_id
        )
        if schedules:
            return (_USE_SCHEDULES, _USE_SCHEDULES)

        rules = await self._rule_dao.get_employee_rules(employee_id, date.weekday())
        if not rules:
            return None
        return (_USE_RULES, _USE_RULES)

    async def check_slots(
        self,
        date: datetime,
        employee_id: str | None = None,
        exclude_id: str | None = None,
        outlet_id: str | None = None,
    ) -> list[TimeSlot]:
        """Return free TimeSlots for the given date, employee, and outlet."""
        closure_windows: list[tuple[datetime, datetime]] = []
        if outlet_id is not None:
            day_start = date.replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=UTC)
            day_end = day_start + timedelta(days=1)
            closures = await self._closure_dao.get_for_datetime_range(outlet_id, day_start, day_end)
            for c in closures:
                closure_windows.append((c.from_datetime, c.to_datetime))
            for cstart, cend in closure_windows:
                if cstart <= day_start and cend >= day_start + timedelta(hours=23):
                    return []

        if employee_id is not None:
            window = await self._resolve_window_for_date(date, employee_id)
            if window is None:
                return []

            start_time, end_time = window
            if start_time == _USE_SCHEDULES:
                return await self._slots_from_schedules(
                    date, employee_id, exclude_id, closure_windows
                )
            if start_time == _USE_RULES:
                rules = await self._rule_dao.get_employee_rules(employee_id, date.weekday())
                return await self._slots_from_rules(
                    date, employee_id, exclude_id, closure_windows, rules
                )

            raw = _free_slots_for_window(date, start_time, end_time)
            return _clip_slots_for_closures(raw, closure_windows)

        rules = await self._rule_dao.get_global_rules(date.weekday())
        if not rules:
            return []
        return await self._slots_from_rules(date, None, exclude_id, closure_windows, rules)

    async def _slots_from_schedules(
        self,
        date: datetime,
        employee_id: str,
        exclude_id: str | None,
        closure_windows: list[tuple[datetime, datetime]],
    ) -> list[TimeSlot]:
        """Compute free slots from employee schedule entries for a single day."""
        schedules = await self._schedule_dao.list_by_range(
            date.date(), date.date(), employee_id=employee_id
        )
        day_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        confirmed = await self._appt_dao.list_confirmed_in_range(
            day_start, day_end, employee_id=employee_id, exclude_id=exclude_id
        )
        slots: list[TimeSlot] = []
        for s in schedules:
            win_start = _apply_time_to_date(day_start, s.start_time)
            win_end = _apply_time_to_date(day_start, s.end_time)
            if win_start >= win_end:
                continue
            booked_in_window = [
                a for a in confirmed if a.end_time > win_start and a.start_time < win_end
            ]
            booked_in_window.sort(key=lambda a: a.start_time)
            slots.extend(_compute_free_slots(win_start, win_end, booked_in_window))
        return _clip_slots_for_closures(slots, closure_windows)

    async def _slots_from_rules(
        self,
        date: datetime,
        employee_id: str | None,
        exclude_id: str | None,
        closure_windows: list[tuple[datetime, datetime]],
        rules: list[AvailabilityRule],
    ) -> list[TimeSlot]:
        """Compute free slots from availability rules for a single day."""
        day_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        confirmed = await self._appt_dao.list_confirmed_in_range(
            day_start, day_end, employee_id=employee_id, exclude_id=exclude_id
        )
        slots: list[TimeSlot] = []
        for rule in rules:
            rule_start = _apply_time_to_date(day_start, rule.start_time)
            rule_end = _apply_time_to_date(day_start, rule.end_time)
            if rule_start >= rule_end:
                continue
            booked_in_window = [
                a for a in confirmed if a.end_time > rule_start and a.start_time < rule_end
            ]
            booked_in_window.sort(key=lambda a: a.start_time)
            slots.extend(_compute_free_slots(rule_start, rule_end, booked_in_window))
        return _clip_slots_for_closures(slots, closure_windows)

    async def list_rules(self) -> list[AvailabilityRule]:
        return await self._rule_dao.list_all()

    async def add_rule(
        self,
        day_of_week: int,
        start_time: str,
        end_time: str,
        employee_id: str | None = None,
        service_ids: list[str] | None = None,
    ) -> AvailabilityRule:
        rule = AvailabilityRule.new(
            day_of_week,
            start_time,
            end_time,
            employee_id=employee_id,
            service_ids=service_ids or [],
        )
        return await self._rule_dao.create(rule)

    async def delete_rule(self, rule_id: str) -> bool:
        return await self._rule_dao.delete(rule_id)

    async def add_schedule(
        self,
        employee_id: str,
        date: date,
        start_time: str,
        end_time: str,
        service_ids: list[str] | None = None,
        notes: str | None = None,
    ) -> EmployeeSchedule:
        schedule = EmployeeSchedule.new(
            employee_id=employee_id,
            date=date,
            start_time=start_time,
            end_time=end_time,
            service_ids=service_ids or [],
            notes=notes,
        )
        return await self._schedule_dao.create(schedule)

    async def list_schedules(
        self,
        from_date: date,
        to_date: date,
        employee_id: str | None = None,
    ) -> list[EmployeeSchedule]:
        return await self._schedule_dao.list_by_range(from_date, to_date, employee_id=employee_id)

    async def delete_schedule(self, schedule_id: str) -> bool:
        return await self._schedule_dao.delete(schedule_id)

    async def add_override(
        self,
        employee_id: str,
        date: date,
        is_day_off: bool = False,
        start_time: str | None = None,
        end_time: str | None = None,
        notes: str | None = None,
    ) -> AvailabilityOverride:
        override = AvailabilityOverride.new(
            employee_id=employee_id,
            date=date,
            is_day_off=is_day_off,
            start_time=start_time,
            end_time=end_time,
            notes=notes,
        )
        return await self._override_dao.create(override)

    async def list_overrides(
        self,
        from_date: date,
        to_date: date,
        employee_id: str | None = None,
    ) -> list[AvailabilityOverride]:
        return await self._override_dao.list_by_range(from_date, to_date, employee_id=employee_id)

    async def delete_override(self, override_id: str) -> bool:
        return await self._override_dao.delete(override_id)

    async def list_calendar_blocks(
        self,
        from_date: date,
        to_date: date,
        employee_id: str | None = None,
        outlet_id: str | None = None,
    ) -> list[CalendarBlock]:
        delta = (to_date - from_date).days
        if delta < 0 or delta > _MAX_CALENDAR_RANGE_DAYS:
            raise BadRequestError(
                f"Calendar range must be between 0 and {_MAX_CALENDAR_RANGE_DAYS} days"
            )

        outlet_employee_ids: set[str] | None = None
        if outlet_id is not None:
            from sqlalchemy import select as sa_select
            from halo.infrastructure.orm import EmployeeOutlet as EmployeeOutletORM

            result = await self.session.execute(
                sa_select(EmployeeOutletORM.employee_id).where(
                    EmployeeOutletORM.outlet_id == outlet_id
                )
            )
            outlet_employee_ids = set(result.scalars().all())

        overrides = await self._override_dao.list_by_range(
            from_date, to_date, employee_id=employee_id
        )
        if outlet_employee_ids is not None:
            overrides = [o for o in overrides if o.employee_id in outlet_employee_ids]
        override_map: dict[tuple[str, date], AvailabilityOverride] = {}
        for o in overrides:
            override_map[(o.employee_id, o.date)] = o

        schedules = await self._schedule_dao.list_by_range(
            from_date, to_date, employee_id=employee_id
        )
        if outlet_employee_ids is not None:
            schedules = [s for s in schedules if s.employee_id in outlet_employee_ids]
        schedule_by_emp_date: dict[tuple[str, date], list[EmployeeSchedule]] = {}
        for s in schedules:
            schedule_by_emp_date.setdefault((s.employee_id, s.date), []).append(s)

        closure_map: dict[date, list[BusinessClosure]] = {}
        if outlet_id is not None:
            closures = await self._closure_dao.list_by_range(outlet_id, from_date, to_date)
            for c in closures:
                current_date = max(c.from_datetime.date(), from_date)
                end_date = min(c.to_datetime.date(), to_date)
                while current_date <= end_date:
                    closure_map.setdefault(current_date, []).append(c)
                    current_date += timedelta(days=1)

        leave_by_emp_date: dict[tuple[str, date], EmployeeLeave] = {}
        leaves = await self._leave_dao.list_by_range(from_date, to_date, employee_id=employee_id)
        if outlet_employee_ids is not None:
            leaves = [lv for lv in leaves if lv.employee_id in outlet_employee_ids]
        for lv in leaves:
            current = max(lv.from_date, from_date)
            end = min(lv.to_date, to_date)
            while current <= end:
                leave_by_emp_date[(lv.employee_id, current)] = lv
                current += timedelta(days=1)

        if employee_id is not None:
            employee_ids = [employee_id]
        else:
            all_emp_ids: set[str] = set()
            for o in overrides:
                all_emp_ids.add(o.employee_id)
            for s in schedules:
                all_emp_ids.add(s.employee_id)
            for emp_id, _d in leave_by_emp_date:
                all_emp_ids.add(emp_id)
            employee_ids = list(all_emp_ids)

        emp_name_map = await self._batch_load_employee_names(employee_ids)

        rules_by_emp_weekday = await self._rule_dao.get_rules_for_employees(employee_ids)

        blocks: list[CalendarBlock] = []

        for emp_id in employee_ids:
            current = from_date
            while current <= to_date:
                key = (emp_id, current)
                emp_name = emp_name_map.get(emp_id)

                if current in closure_map:
                    blocks.extend(
                        self._build_closure_blocks(emp_id, emp_name, current, closure_map[current])
                    )
                elif key in leave_by_emp_date:
                    blocks.append(
                        self._build_leave_block(emp_id, emp_name, current, leave_by_emp_date[key])
                    )
                elif key in override_map:
                    blocks.append(
                        self._build_override_block(emp_id, emp_name, current, override_map[key])
                    )
                elif key in schedule_by_emp_date:
                    blocks.extend(
                        self._build_schedule_blocks(
                            emp_id, emp_name, current, schedule_by_emp_date[key]
                        )
                    )
                else:
                    blocks.extend(
                        self._build_rule_blocks(emp_id, emp_name, current, rules_by_emp_weekday)
                    )

                current += timedelta(days=1)

        blocks.sort(key=lambda b: (b.date, b.employee_id, b.start_time))
        return blocks

    def _make_block(
        self,
        block_type: str,
        emp_id: str,
        emp_name: str | None,
        current: date,
        start_time: str,
        end_time: str,
        **kwargs,
    ) -> CalendarBlock:
        """Construct a CalendarBlock with common fields, forwarding extra kwargs."""
        return CalendarBlock(
            employee_id=emp_id,
            employee_name=emp_name,
            date=current,
            start_time=start_time,
            end_time=end_time,
            type=block_type,
            **kwargs,
        )

    def _build_closure_blocks(
        self,
        emp_id: str,
        emp_name: str | None,
        current: date,
        closures: list[BusinessClosure],
    ) -> list[CalendarBlock]:
        blocks: list[CalendarBlock] = []
        day_start_dt = datetime.combine(current, datetime.min.time()).replace(tzinfo=UTC)
        day_end_dt = day_start_dt + timedelta(days=1)
        for c in closures:
            c_start = max(c.from_datetime, day_start_dt)
            c_end = min(c.to_datetime, day_end_dt)
            is_full_day = c_start <= day_start_dt and c_end >= day_start_dt + timedelta(hours=23)
            blocks.append(
                self._make_block(
                    "closure",
                    emp_id,
                    emp_name,
                    current,
                    c_start.strftime("%H:%M"),
                    c_end.strftime("%H:%M") if not is_full_day else "00:00",
                    is_day_off=is_full_day,
                    notes=c.name,
                    closure_id=c.id,
                )
            )
        return blocks

    def _build_leave_block(
        self,
        emp_id: str,
        emp_name: str | None,
        current: date,
        leave: EmployeeLeave,
    ) -> CalendarBlock:
        return self._make_block(
            "leave",
            emp_id,
            emp_name,
            current,
            "00:00",
            "00:00",
            is_day_off=True,
            notes=leave.leave_type.value,
            leave_id=leave.id,
        )

    def _build_override_block(
        self,
        emp_id: str,
        emp_name: str | None,
        current: date,
        override: AvailabilityOverride,
    ) -> CalendarBlock:
        return self._make_block(
            "override",
            emp_id,
            emp_name,
            current,
            override.start_time or "00:00",
            override.end_time or "00:00",
            is_day_off=override.is_day_off,
            notes=override.notes,
            override_id=override.id,
        )

    def _build_schedule_blocks(
        self,
        emp_id: str,
        emp_name: str | None,
        current: date,
        schedules: list[EmployeeSchedule],
    ) -> list[CalendarBlock]:
        return [
            self._make_block(
                "schedule",
                emp_id,
                emp_name,
                current,
                s.start_time,
                s.end_time,
                notes=s.notes,
                schedule_id=s.id,
            )
            for s in schedules
        ]

    def _build_rule_blocks(
        self,
        emp_id: str,
        emp_name: str | None,
        current: date,
        rules_by_emp_weekday: dict[tuple[str, int], list[AvailabilityRule]],
    ) -> list[CalendarBlock]:
        rules = rules_by_emp_weekday.get((emp_id, current.weekday()), [])
        return [
            self._make_block(
                "rule",
                emp_id,
                emp_name,
                current,
                r.start_time,
                r.end_time,
            )
            for r in rules
        ]

    async def _batch_load_employee_names(self, employee_ids: list[str]) -> dict[str, str]:
        if not employee_ids:
            return {}
        from sqlalchemy import select as sa_select
        from halo.infrastructure.orm import Employee as EmployeeORM

        result = await self.session.execute(
            sa_select(EmployeeORM.id, EmployeeORM.name).where(EmployeeORM.id.in_(employee_ids))
        )
        return {row[0]: row[1] for row in result.all()}


_USE_SCHEDULES = "__schedules__"
_USE_RULES = "__rules__"


def _free_slots_for_window(
    date: datetime,
    start_time: str | None,
    end_time: str | None,
) -> list[TimeSlot]:
    if not start_time or not end_time:
        return []
    day_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
    return _compute_free_slots(
        _apply_time_to_date(day_start, start_time),
        _apply_time_to_date(day_start, end_time),
        [],
    )


def _apply_time_to_date(base: datetime, time_str: str) -> datetime:
    parts = time_str.split(":")
    return base.replace(hour=int(parts[0]), minute=int(parts[1]))


def _compute_free_slots(
    window_start: datetime,
    window_end: datetime,
    booked: list[Appointment],
) -> list[TimeSlot]:
    slots: list[TimeSlot] = []
    cursor = window_start

    for appt in booked:
        if cursor < appt.start_time:
            slots.append(TimeSlot(start=cursor, end=appt.start_time))
        cursor = max(cursor, appt.end_time)

    if cursor < window_end:
        slots.append(TimeSlot(start=cursor, end=window_end))

    return slots


def _clip_slots_for_closures(
    slots: list[TimeSlot],
    closure_windows: list[tuple[datetime, datetime]],
) -> list[TimeSlot]:
    """Remove portions of slots that fall inside closure windows."""
    if not closure_windows:
        return slots
    result: list[TimeSlot] = []
    for slot in slots:
        remaining = [(slot.start, slot.end)]
        for c_start, c_end in closure_windows:
            next_remaining: list[tuple[datetime, datetime]] = []
            for seg_start, seg_end in remaining:
                if seg_start < c_start:
                    next_remaining.append((seg_start, min(seg_end, c_start)))
                if seg_end > c_end:
                    next_remaining.append((max(seg_start, c_end), seg_end))
            remaining = next_remaining
        for seg_start, seg_end in remaining:
            if seg_end > seg_start:
                result.append(TimeSlot(start=seg_start, end=seg_end))
    return result
