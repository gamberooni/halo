from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.templates.models import (
    MetaTemplateConfig,
    ReplySnippet,
)
from halo.exceptions import NotFoundError
from halo.infrastructure.orm import (
    MetaTemplateConfig as MetaTemplateConfigORM,
    ReplySnippet as ReplySnippetORM,
)


@dataclass
class MetaTemplateConfigDAO:
    """CRUD operations for Meta template configuration mappings."""

    session: AsyncSession

    async def get_by_event_type(self, event_type: str) -> MetaTemplateConfig | None:
        result = await self.session.execute(
            select(MetaTemplateConfigORM).where(MetaTemplateConfigORM.event_type == event_type)
        )
        row = result.scalar_one_or_none()
        return _meta_config_from_row(row) if row else None

    async def list_all(self) -> list[MetaTemplateConfig]:
        result = await self.session.execute(
            select(MetaTemplateConfigORM).order_by(MetaTemplateConfigORM.event_type)
        )
        rows = result.scalars().all()
        return [_meta_config_from_row(r) for r in rows]

    async def upsert(
        self,
        event_type: str,
        template_name: str,
        language_code: str,
        updated_by: str | None = None,
    ) -> MetaTemplateConfig:
        result = await self.session.execute(
            select(MetaTemplateConfigORM).where(MetaTemplateConfigORM.event_type == event_type)
        )
        row = result.scalar_one_or_none()
        if row:
            row.template_name = template_name
            row.language_code = language_code
            row.updated_by = updated_by
            await self.session.commit()
            await self.session.refresh(row)
        else:
            config = MetaTemplateConfig.new(
                event_type=event_type,
                template_name=template_name,
                language_code=language_code,
                updated_by=updated_by,
            )
            self.session.add(config.to_orm())
            await self.session.commit()
            return config

        return _meta_config_from_row(row)


@dataclass
class ReplySnippetDAO:
    """CRUD operations for reply snippet templates."""

    session: AsyncSession

    async def create(self, snippet: ReplySnippet) -> ReplySnippet:
        self.session.add(snippet.to_orm())
        await self.session.commit()
        return snippet

    async def get_by_id(self, snippet_id: str) -> ReplySnippet | None:
        row = await self.session.get(ReplySnippetORM, snippet_id)
        return _snippet_from_row(row) if row else None

    async def list_filtered(
        self,
        category: str | None = None,
        locale: str | None = None,
        is_active: bool | None = True,
    ) -> list[ReplySnippet]:
        stmt = select(ReplySnippetORM).order_by(ReplySnippetORM.category, ReplySnippetORM.title)
        if category is not None:
            stmt = stmt.where(ReplySnippetORM.category == category)
        if locale is not None:
            stmt = stmt.where(ReplySnippetORM.locale == locale)
        if is_active is not None:
            stmt = stmt.where(ReplySnippetORM.is_active == is_active)
        result = await self.session.execute(stmt)
        rows = result.scalars().all()
        return [_snippet_from_row(r) for r in rows]

    async def update(
        self,
        snippet_id: str,
        title: str | None = None,
        category: str | None = None,
        content: str | None = None,
        locale: str | None = None,
    ) -> ReplySnippet:
        row = await self.session.get(ReplySnippetORM, snippet_id)
        if row is None:
            raise NotFoundError(f"ReplySnippet {snippet_id} not found")
        if title is not None:
            row.title = title
        if category is not None:
            row.category = category
        if content is not None:
            row.content = content
        if locale is not None:
            row.locale = locale
        await self.session.commit()
        await self.session.refresh(row)
        return _snippet_from_row(row)

    async def soft_delete(self, snippet_id: str) -> ReplySnippet:
        row = await self.session.get(ReplySnippetORM, snippet_id)
        if row is None:
            raise NotFoundError(f"ReplySnippet {snippet_id} not found")
        row.is_active = False
        await self.session.commit()
        await self.session.refresh(row)
        return _snippet_from_row(row)


def _meta_config_from_row(row: MetaTemplateConfigORM) -> MetaTemplateConfig:
    return MetaTemplateConfig(
        id=row.id,
        event_type=row.event_type,
        template_name=row.template_name,
        language_code=row.language_code,
        is_active=row.is_active,
        updated_by=row.updated_by,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _snippet_from_row(row: ReplySnippetORM) -> ReplySnippet:
    return ReplySnippet(
        id=row.id,
        title=row.title,
        category=row.category,
        content=row.content,
        locale=row.locale,
        is_active=row.is_active,
        created_by=row.created_by,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )
