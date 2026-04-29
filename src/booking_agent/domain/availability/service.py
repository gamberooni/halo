from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.domain.appointments.dao import AppointmentDAO
from booking_agent.domain.appointments.models import Appointment
from booking_agent.domain.availability.dao import AvailabilityRuleDAO
from booking_agent.domain.availability.models import AvailabilityRule, TimeSlot


@dataclass
class AvailabilityService:
    session: AsyncSession
    _appt_dao: AppointmentDAO = field(init=False)
    _rule_dao: AvailabilityRuleDAO = field(init=False)

    def __post_init__(self) -> None:
        self._appt_dao = AppointmentDAO(self.session)
        self._rule_dao = AvailabilityRuleDAO(self.session)

    async def check_slots(
        self,
        date: datetime,
        employee_id: str | None = None,
        exclude_id: str | None = None,
    ) -> list[TimeSlot]:
        if employee_id is not None:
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
