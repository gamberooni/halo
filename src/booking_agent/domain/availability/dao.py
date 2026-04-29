from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.domain.availability.models import AvailabilityRule
from booking_agent.infrastructure.orm import AvailabilityRule as AvailabilityRuleORM
from booking_agent.infrastructure.orm import AvailabilityRuleService


@dataclass
class AvailabilityRuleDAO:
    session: AsyncSession

    async def create(self, rule: AvailabilityRule) -> AvailabilityRule:
        self.session.add(rule.to_orm())
        for service_id in rule.service_ids:
            self.session.add(
                AvailabilityRuleService(rule_id=rule.id, service_id=service_id)
            )
        try:
            await self.session.commit()
        except IntegrityError as e:
            await self.session.rollback()
            if "uq_availability_rules_employee_day_slot" in str(e.orig):
                raise ValueError(
                    "An availability rule already exists for this employee, "
                    "day, and time slot."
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
            select(AvailabilityRuleService).where(
                AvailabilityRuleService.rule_id.in_(rule_ids)
            )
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
