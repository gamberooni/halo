from __future__ import annotations

import json
import logging
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, UTC

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from halo.agent.prompts import load_prompt
from halo.domain.customers.models import CustomerAIInsights
from halo.infrastructure.orm import Appointment as AppointmentORM
from halo.infrastructure.orm import CustomerAIInsights as CustomerAIInsightsORM
from halo.infrastructure.orm import Employee as EmployeeORM
from halo.infrastructure.orm import EmployeeOutlet as EmployeeOutletORM
from halo.infrastructure.orm import Outlet as OutletORM
from halo.infrastructure.orm import Message as MessageORM
from halo.infrastructure.orm import Service as ServiceORM
from halo.infrastructure.orm import Conversation as ConversationORM
from halo.settings import settings

logger = logging.getLogger(__name__)

_RECENT_VISIT_DAYS = 90
_PAIN_POINT_MAX_MESSAGES = 50
_PAIN_POINT_MAX_TOKENS = 200

_INSIGHT_KEYS = [
    "visit_frequency",
    "preferred_services",
    "preferred_employee",
    "preferred_outlet",
    "preferred_time_slots",
    "cancellation_rate",
    "pain_points",
    "booking_lead_time",
    "no_show_count",
    "lifetime_value",
]


@dataclass
class CustomerAIInsightsDAO:
    session: AsyncSession

    async def upsert(self, insights: CustomerAIInsights) -> CustomerAIInsights:
        stmt = (
            pg_insert(CustomerAIInsightsORM)
            .values(
                id=insights.id,
                customer_id=insights.customer_id,
                insights=insights.insights,
                generated_at=insights.generated_at,
                created_at=insights.created_at,
                updated_at=insights.updated_at,
            )
            .on_conflict_do_update(
                constraint="uq_customer_ai_insights_customer_id",
                set_={
                    "insights": insights.insights,
                    "generated_at": insights.generated_at,
                    "updated_at": func.now(),
                },
            )
        )
        await self.session.execute(stmt)
        await self.session.commit()
        return insights

    async def get_by_customer(self, customer_id: str) -> CustomerAIInsights | None:
        result = await self.session.execute(
            select(CustomerAIInsightsORM).where(CustomerAIInsightsORM.customer_id == customer_id)
        )
        row = result.scalar_one_or_none()
        return _insights_from_row(row) if row else None


@dataclass
class CustomerInsightsService:
    session: AsyncSession
    _dao: CustomerAIInsightsDAO = field(init=False)

    def __post_init__(self) -> None:
        self._dao = CustomerAIInsightsDAO(self.session)

    async def get_insights(self, customer_id: str) -> CustomerAIInsights | None:
        return await self._dao.get_by_customer(customer_id)

    async def refresh_insights(self, customer_id: str) -> CustomerAIInsights:
        return await self.generate_insights(customer_id)

    async def generate_insights(self, customer_id: str) -> CustomerAIInsights:
        """Compute and persist AI insights for a customer, returning the upserted record."""
        stats = await self._compute_stats(customer_id)
        pain_points = await self._extract_pain_points(customer_id)
        insights_dict = {**stats, "pain_points": pain_points}
        record = CustomerAIInsights.new(customer_id=customer_id, insights=insights_dict)
        return await self._dao.upsert(record)

    async def _compute_stats(self, customer_id: str) -> dict:
        """Aggregate all statistical insight fields for a customer from appointment history."""
        result = await self.session.execute(
            select(AppointmentORM).where(AppointmentORM.customer_id == customer_id)
        )
        appts = result.scalars().all()

        visit_stats = await self._compute_visit_stats(appts)
        service_stats = await self._compute_service_stats(appts)
        timing_stats = self._compute_timing_stats(appts)

        return {**visit_stats, **service_stats, **timing_stats}

    async def _compute_visit_stats(self, appts) -> dict:
        """Compute visit frequency, cancellation rate, no-show count, and lifetime value."""
        total = len(appts)
        confirmed = [a for a in appts if a.status == "confirmed"]
        cancelled = [a for a in appts if a.status == "cancelled"]

        cancellation_rate = (
            f"{len(cancelled)} of {total} ({round(len(cancelled) / total * 100)}%)"
            if total > 0
            else "No appointments"
        )

        now = datetime.now(UTC)

        def _to_utc(dt: datetime) -> datetime:
            return dt.astimezone(UTC) if dt.tzinfo else dt.replace(tzinfo=UTC)

        recent = [a for a in appts if (now - _to_utc(a.start_time)).days <= _RECENT_VISIT_DAYS]
        visit_frequency = f"{len(recent)} visits in the last 3 months ({total} total)"
        lifetime_value = f"{len(confirmed)} confirmed appointments"
        no_show_count = str(len([a for a in appts if a.status == "no_show"]))

        return {
            "visit_frequency": visit_frequency,
            "cancellation_rate": cancellation_rate,
            "no_show_count": no_show_count,
            "lifetime_value": lifetime_value,
        }

    async def _compute_service_stats(self, appts) -> dict:
        """Compute preferred services, employee, and outlet from appointment history."""
        total = len(appts)

        svc_ids = [a.service_id for a in appts if a.service_id]
        preferred_services = "No service data"
        if svc_ids:
            svc_counts = Counter(svc_ids).most_common(3)
            svc_result = await self.session.execute(
                select(ServiceORM).where(ServiceORM.id.in_([s for s, _ in svc_counts]))
            )
            svc_map = {s.id: s.name for s in svc_result.scalars().all()}
            preferred_services = ", ".join(
                f"{svc_map.get(sid, sid)} ({cnt}x)" for sid, cnt in svc_counts
            )

        emp_ids = [a.employee_id for a in appts if a.employee_id]
        preferred_employee = "No employee data"
        if emp_ids:
            top_emp_id, top_count = Counter(emp_ids).most_common(1)[0]
            emp_result = await self.session.execute(
                select(EmployeeORM).where(EmployeeORM.id == top_emp_id)
            )
            emp = emp_result.scalar_one_or_none()
            preferred_employee = (
                f"{emp.name if emp else top_emp_id} ({top_count} of {total} visits)"
            )

        preferred_outlet = "No outlet data"
        if emp_ids:
            unique_emp_ids = list(set(emp_ids))
            outlet_rows = await self.session.execute(
                select(EmployeeOutletORM.employee_id, EmployeeOutletORM.outlet_id).where(
                    EmployeeOutletORM.employee_id.in_(unique_emp_ids)
                )
            )
            emp_to_outlets: dict[str, list[str]] = {}
            for emp_id, outlet_id in outlet_rows.all():
                emp_to_outlets.setdefault(emp_id, []).append(outlet_id)

            outlet_counter: Counter = Counter()
            for appt in appts:
                if not appt.employee_id:
                    continue
                for outlet_id in emp_to_outlets.get(appt.employee_id, []):
                    outlet_counter[outlet_id] += 1
            if outlet_counter:
                top_outlet_id, top_outlet_count = outlet_counter.most_common(1)[0]
                outlet_result = await self.session.execute(
                    select(OutletORM).where(OutletORM.id == top_outlet_id)
                )
                outlet = outlet_result.scalar_one_or_none()
                outlet_name = outlet.name if outlet else top_outlet_id
                preferred_outlet = f"{outlet_name} ({top_outlet_count} of {total} visits)"

        return {
            "preferred_services": preferred_services,
            "preferred_employee": preferred_employee,
            "preferred_outlet": preferred_outlet,
        }

    def _compute_timing_stats(self, appts) -> dict:
        """Compute preferred time slots and booking lead time from appointment history."""
        hours = [a.start_time.hour for a in appts]
        preferred_time_slots = "No data"
        if hours:
            avg_hour = round(sum(hours) / len(hours))
            preferred_time_slots = f"Usually around {avg_hour:02d}:00"

        lead_times = [
            (a.start_time - a.created_at).days
            for a in appts
            if hasattr(a, "created_at") and a.created_at and a.start_time > a.created_at
        ]
        booking_lead_time = (
            f"Usually {round(sum(lead_times) / len(lead_times))} days in advance"
            if lead_times
            else "No data"
        )

        return {
            "preferred_time_slots": preferred_time_slots,
            "booking_lead_time": booking_lead_time,
        }

    async def _extract_pain_points(self, customer_id: str) -> list[str]:
        conv_result = await self.session.execute(
            select(ConversationORM).where(ConversationORM.customer_id == customer_id)
        )
        conv_ids = [c.id for c in conv_result.scalars().all()]
        if not conv_ids:
            return []

        msg_result = await self.session.execute(
            select(MessageORM)
            .where(MessageORM.conversation_id.in_(conv_ids))
            .where(MessageORM.role == "customer")
            .order_by(MessageORM.created_at.desc())
            .limit(_PAIN_POINT_MAX_MESSAGES)
        )
        messages = [m.content for m in msg_result.scalars().all()]
        if not messages:
            return []

        transcript = "\n".join(f"- {m}" for m in reversed(messages))

        try:
            system_prompt = load_prompt("pain_points")
            messages = [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": (f"Customer messages:\n{transcript}\n\nReturn a JSON array only."),
                },
            ]
            if settings.llm_provider == "deepseek":
                from openai import AsyncOpenAI

                client = AsyncOpenAI(
                    api_key=settings.deepseek.api_key.get_secret_value(),
                    base_url=settings.deepseek.base_url,
                )
                response = await client.chat.completions.create(
                    model=settings.deepseek.model,
                    messages=messages,
                    temperature=0,
                    max_completion_tokens=_PAIN_POINT_MAX_TOKENS,
                )
            else:
                from openai import AsyncAzureOpenAI

                client = AsyncAzureOpenAI(
                    azure_endpoint=settings.azure_openai.endpoint,
                    api_key=settings.azure_openai.api_key.get_secret_value(),
                    api_version=settings.azure_openai.api_version,
                )
                response = await client.chat.completions.create(
                    model=settings.azure_openai.model,
                    messages=messages,
                    temperature=0,
                    max_completion_tokens=_PAIN_POINT_MAX_TOKENS,
                )
            raw = response.choices[0].message.content or "[]"
            raw = (
                raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            )
            pain_points = json.loads(raw)
            return pain_points if isinstance(pain_points, list) else []
        except (json.JSONDecodeError, Exception) as e:
            logger.warning(
                "Pain point extraction failed: %s — raw LLM output: %r", e, locals().get("raw")
            )
            return []


def _insights_from_row(row: CustomerAIInsightsORM) -> CustomerAIInsights:
    return CustomerAIInsights(
        id=row.id,
        customer_id=row.customer_id,
        insights=row.insights,
        generated_at=row.generated_at,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )
