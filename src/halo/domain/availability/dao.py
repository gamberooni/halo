from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.availability.models import (
    AvailabilityRule,
    EmployeeSchedule,
    AvailabilityOverride,
)
from halo.exceptions import ConflictError
from halo.infrastructure.orm import AvailabilityRule as AvailabilityRuleORM
from halo.infrastructure.orm import AvailabilityRuleService
from halo.infrastructure.orm import EmployeeSchedule as EmployeeScheduleORM
from halo.infrastructure.orm import EmployeeScheduleService
from halo.infrastructure.orm import AvailabilityOverride as AvailabilityOverrideORM


@dataclass
class AvailabilityRuleDAO:
    """CRUD operations for recurring availability rules."""

    session: AsyncSession

    async def create(self, rule: AvailabilityRule) -> AvailabilityRule:
        self.session.add(rule.to_orm())
        for service_id in rule.service_ids:
            self.session.add(AvailabilityRuleService(rule_id=rule.id, service_id=service_id))
        try:
            await self.session.commit()
        except IntegrityError as e:
            await self.session.rollback()
            if "uq_availability_rules_employee_day_slot" in str(e.orig):
                raise ConflictError(
                    "An availability rule already exists for this employee, day, and time slot."
                ) from e
            raise
        return rule

    async def list_all(self) -> list[AvailabilityRule]:
        result = await self.session.execute(
            select(AvailabilityRuleORM).order_by(
                AvailabilityRuleORM.day_of_week,
                AvailabilityRuleORM.start_time,
            )
        )
        rows = result.scalars().all()
        service_map = await self._load_service_ids([r.id for r in rows])
        return [_from_row(r, service_map.get(r.id, [])) for r in rows]

    async def get_by_day_of_week(self, day_of_week: int) -> list[AvailabilityRule]:
        result = await self.session.execute(
            select(AvailabilityRuleORM)
            .where(AvailabilityRuleORM.day_of_week == day_of_week)
            .order_by(AvailabilityRuleORM.start_time)
        )
        rows = result.scalars().all()
        service_map = await self._load_service_ids([r.id for r in rows])
        return [_from_row(r, service_map.get(r.id, [])) for r in rows]

    async def get_employee_rules(
        self, employee_id: str, day_of_week: int
    ) -> list[AvailabilityRule]:
        result = await self.session.execute(
            select(AvailabilityRuleORM)
            .where(AvailabilityRuleORM.employee_id == employee_id)
            .where(AvailabilityRuleORM.day_of_week == day_of_week)
            .order_by(AvailabilityRuleORM.start_time)
        )
        rows = result.scalars().all()
        service_map = await self._load_service_ids([r.id for r in rows])
        return [_from_row(r, service_map.get(r.id, [])) for r in rows]

    async def get_rules_for_employees(
        self, employee_ids: list[str]
    ) -> dict[tuple[str, int], list[AvailabilityRule]]:
        if not employee_ids:
            return {}
        result = await self.session.execute(
            select(AvailabilityRuleORM)
            .where(AvailabilityRuleORM.employee_id.in_(employee_ids))
            .order_by(AvailabilityRuleORM.start_time)
        )
        rows = result.scalars().all()
        service_map = await self._load_service_ids([r.id for r in rows])
        rules_by_key: dict[tuple[str, int], list[AvailabilityRule]] = {}
        for r in rows:
            key = (r.employee_id, r.day_of_week)
            rules_by_key.setdefault(key, []).append(_from_row(r, service_map.get(r.id, [])))
        return rules_by_key

    async def get_global_rules(self, day_of_week: int) -> list[AvailabilityRule]:
        result = await self.session.execute(
            select(AvailabilityRuleORM)
            .where(AvailabilityRuleORM.employee_id.is_(None))
            .where(AvailabilityRuleORM.day_of_week == day_of_week)
            .order_by(AvailabilityRuleORM.start_time)
        )
        rows = result.scalars().all()
        service_map = await self._load_service_ids([r.id for r in rows])
        return [_from_row(r, service_map.get(r.id, [])) for r in rows]

    async def delete(self, rule_id: str) -> bool:
        row = await self.session.get(AvailabilityRuleORM, rule_id)
        if row is None:
            return False
        await self.session.delete(row)
        await self.session.commit()
        return True

    async def _load_service_ids(self, rule_ids: list[str]) -> dict[str, list[str]]:
        if not rule_ids:
            return {}
        result = await self.session.execute(
            select(AvailabilityRuleService).where(AvailabilityRuleService.rule_id.in_(rule_ids))
        )
        service_map: dict[str, list[str]] = {}
        for row in result.scalars().all():
            service_map.setdefault(row.rule_id, []).append(row.service_id)
        return service_map


def _from_row(row: AvailabilityRuleORM, service_ids: list[str]) -> AvailabilityRule:
    return AvailabilityRule(
        id=row.id,
        day_of_week=row.day_of_week,
        start_time=row.start_time,
        end_time=row.end_time,
        employee_id=row.employee_id,
        service_ids=service_ids,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _schedule_from_row(row: EmployeeScheduleORM, service_ids: list[str]) -> EmployeeSchedule:
    return EmployeeSchedule(
        id=row.id,
        employee_id=row.employee_id,
        date=row.date,
        start_time=row.start_time,
        end_time=row.end_time,
        service_ids=service_ids,
        notes=row.notes,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _override_from_row(row: AvailabilityOverrideORM) -> AvailabilityOverride:
    return AvailabilityOverride(
        id=row.id,
        employee_id=row.employee_id,
        date=row.date,
        is_day_off=row.is_day_off,
        start_time=row.start_time,
        end_time=row.end_time,
        notes=row.notes,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@dataclass
class EmployeeScheduleDAO:
    """CRUD operations for per-date employee schedule entries."""

    session: AsyncSession

    async def create(self, schedule: EmployeeSchedule) -> EmployeeSchedule:
        self.session.add(schedule.to_orm())
        for service_id in schedule.service_ids:
            self.session.add(
                EmployeeScheduleService(schedule_id=schedule.id, service_id=service_id)
            )
        try:
            await self.session.commit()
        except IntegrityError as e:
            await self.session.rollback()
            raise ConflictError(
                "A schedule entry already exists for this employee, date, and time slot."
            ) from e
        return schedule

    async def list_by_range(
        self,
        from_date: date,
        to_date: date,
        employee_id: str | None = None,
    ) -> list[EmployeeSchedule]:
        stmt = (
            select(EmployeeScheduleORM)
            .where(EmployeeScheduleORM.date >= from_date)
            .where(EmployeeScheduleORM.date <= to_date)
            .order_by(EmployeeScheduleORM.date, EmployeeScheduleORM.start_time)
        )
        if employee_id is not None:
            stmt = stmt.where(EmployeeScheduleORM.employee_id == employee_id)
        result = await self.session.execute(stmt)
        rows = result.scalars().all()
        service_map = await self._load_service_ids([r.id for r in rows])
        return [_schedule_from_row(r, service_map.get(r.id, [])) for r in rows]

    async def delete(self, schedule_id: str) -> bool:
        row = await self.session.get(EmployeeScheduleORM, schedule_id)
        if row is None:
            return False
        await self.session.delete(row)
        await self.session.commit()
        return True

    async def _load_service_ids(self, schedule_ids: list[str]) -> dict[str, list[str]]:
        if not schedule_ids:
            return {}
        result = await self.session.execute(
            select(EmployeeScheduleService).where(
                EmployeeScheduleService.schedule_id.in_(schedule_ids)
            )
        )
        service_map: dict[str, list[str]] = {}
        for row in result.scalars().all():
            service_map.setdefault(row.schedule_id, []).append(row.service_id)
        return service_map


@dataclass
class AvailabilityOverrideDAO:
    """CRUD operations for one-off availability overrides."""

    session: AsyncSession

    async def create(self, override: AvailabilityOverride) -> AvailabilityOverride:
        self.session.add(override.to_orm())
        try:
            await self.session.commit()
        except IntegrityError as e:
            await self.session.rollback()
            raise ConflictError("An override already exists for this employee and date.") from e
        return override

    async def list_by_range(
        self,
        from_date: date,
        to_date: date,
        employee_id: str | None = None,
    ) -> list[AvailabilityOverride]:
        stmt = (
            select(AvailabilityOverrideORM)
            .where(AvailabilityOverrideORM.date >= from_date)
            .where(AvailabilityOverrideORM.date <= to_date)
            .order_by(AvailabilityOverrideORM.date, AvailabilityOverrideORM.employee_id)
        )
        if employee_id is not None:
            stmt = stmt.where(AvailabilityOverrideORM.employee_id == employee_id)
        result = await self.session.execute(stmt)
        rows = result.scalars().all()
        return [_override_from_row(r) for r in rows]

    async def get_for_date(self, employee_id: str, date: date) -> AvailabilityOverride | None:
        result = await self.session.execute(
            select(AvailabilityOverrideORM)
            .where(AvailabilityOverrideORM.employee_id == employee_id)
            .where(AvailabilityOverrideORM.date == date)
        )
        row = result.scalar_one_or_none()
        if row is None:
            return None
        return _override_from_row(row)

    async def delete(self, override_id: str) -> bool:
        row = await self.session.get(AvailabilityOverrideORM, override_id)
        if row is None:
            return False
        await self.session.delete(row)
        await self.session.commit()
        return True
