from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.domain.appointments.dao import AppointmentDAO
from booking_agent.domain.appointments.models import Appointment
from booking_agent.domain.availability.dao import (
    AvailabilityRuleDAO,
    EmployeeScheduleDAO,
    AvailabilityOverrideDAO,
)
from booking_agent.domain.availability.models import (
    AvailabilityRule,
    EmployeeSchedule,
    AvailabilityOverride,
    CalendarBlock,
    TimeSlot,
)
from booking_agent.domain.closures.dao import BusinessClosureDAO
from booking_agent.domain.closures.models import BusinessClosure
from booking_agent.domain.leaves.dao import EmployeeLeaveDAO
from booking_agent.domain.leaves.models import EmployeeLeave

_MAX_CALENDAR_RANGE_DAYS = 42


@dataclass
class AvailabilityService:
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

    async def check_slots(
        self,
        date: datetime,
        employee_id: str | None = None,
        exclude_id: str | None = None,
        outlet_id: str | None = None,
    ) -> list[TimeSlot]:
        if outlet_id is not None:
            closure = await self._closure_dao.get_for_date(outlet_id, date.date())
            if closure is not None:
                return []

        if employee_id is not None:
            on_leave = await self._leave_dao.is_on_leave(employee_id, date.date())
            if on_leave:
                return []

            override = await self._override_dao.get_for_date(employee_id, date.date())
            if override is not None:
                if override.is_day_off:
                    return []
                return _free_slots_for_window(
                    date,
                    override.start_time,
                    override.end_time,
                )

            schedules = await self._schedule_dao.list_by_range(
                date.date(), date.date(), employee_id=employee_id
            )
            if schedules:
                slots: list[TimeSlot] = []
                day_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
                day_end = day_start + timedelta(days=1)
                confirmed = await self._appt_dao.list_confirmed_in_range(
                    day_start, day_end, employee_id=employee_id, exclude_id=exclude_id
                )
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
                return slots

            rules = await self._rule_dao.get_employee_rules(employee_id, date.weekday())
        else:
            rules = await self._rule_dao.get_global_rules(date.weekday())

        if not rules:
            return []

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

        return slots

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
            raise ValueError(
                f"Calendar range must be between 0 and {_MAX_CALENDAR_RANGE_DAYS} days"
            )

        overrides = await self._override_dao.list_by_range(
            from_date, to_date, employee_id=employee_id
        )
        override_map: dict[tuple[str, date], AvailabilityOverride] = {}
        for o in overrides:
            override_map[(o.employee_id, o.date)] = o

        schedules = await self._schedule_dao.list_by_range(
            from_date, to_date, employee_id=employee_id
        )
        schedule_by_emp_date: dict[tuple[str, date], list[EmployeeSchedule]] = {}
        for s in schedules:
            schedule_by_emp_date.setdefault((s.employee_id, s.date), []).append(s)

        # Prefetch closures for the outlet and date range
        closure_map: dict[date, BusinessClosure] = {}
        if outlet_id is not None:
            closures = await self._closure_dao.list_by_range(outlet_id, from_date, to_date)
            for c in closures:
                current_date = max(c.from_date, from_date)
                end = min(c.to_date, to_date)
                while current_date <= end:
                    closure_map[current_date] = c
                    current_date += timedelta(days=1)

        # Prefetch leave records for the date range
        leave_by_emp_date: dict[tuple[str, date], EmployeeLeave] = {}
        leaves = await self._leave_dao.list_by_range(from_date, to_date, employee_id=employee_id)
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

        blocks: list[CalendarBlock] = []

        for emp_id in employee_ids:
            current = from_date
            while current <= to_date:
                key = (emp_id, current)

                if current in closure_map:
                    c = closure_map[current]
                    blocks.append(
                        CalendarBlock(
                            employee_id=emp_id,
                            date=current,
                            start_time="00:00",
                            end_time="00:00",
                            type="closure",
                            is_day_off=True,
                            notes=c.name,
                            closure_id=c.id,
                        )
                    )
                elif key in leave_by_emp_date:
                    lv = leave_by_emp_date[key]
                    blocks.append(
                        CalendarBlock(
                            employee_id=emp_id,
                            date=current,
                            start_time="00:00",
                            end_time="00:00",
                            type="leave",
                            is_day_off=True,
                            notes=lv.leave_type.value,
                            leave_id=lv.id,
                        )
                    )
                elif key in override_map:
                    o = override_map[key]
                    blocks.append(
                        CalendarBlock(
                            employee_id=emp_id,
                            date=current,
                            start_time=o.start_time or "00:00",
                            end_time=o.end_time or "00:00",
                            type="override",
                            is_day_off=o.is_day_off,
                            notes=o.notes,
                            override_id=o.id,
                        )
                    )
                elif key in schedule_by_emp_date:
                    for s in schedule_by_emp_date[key]:
                        blocks.append(
                            CalendarBlock(
                                employee_id=emp_id,
                                date=current,
                                start_time=s.start_time,
                                end_time=s.end_time,
                                type="schedule",
                                notes=s.notes,
                                schedule_id=s.id,
                            )
                        )
                else:
                    rules = await self._rule_dao.get_employee_rules(emp_id, current.weekday())
                    for r in rules:
                        blocks.append(
                            CalendarBlock(
                                employee_id=emp_id,
                                date=current,
                                start_time=r.start_time,
                                end_time=r.end_time,
                                type="rule",
                            )
                        )

                current += timedelta(days=1)

        blocks.sort(key=lambda b: (b.date, b.employee_id, b.start_time))
        return blocks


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
