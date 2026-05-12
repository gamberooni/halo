from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.templates.dao import (
    MetaTemplateConfigDAO,
    ReplySnippetDAO,
)
from halo.domain.templates.models import (
    MetaTemplateConfig,
    ReplySnippet,
)


@dataclass
class TemplateService:
    """Manages Meta template configs and reply snippets."""

    session: AsyncSession
    _meta_dao: MetaTemplateConfigDAO = field(init=False)
    _snippet_dao: ReplySnippetDAO = field(init=False)

    def __post_init__(self) -> None:
        self._meta_dao = MetaTemplateConfigDAO(self.session)
        self._snippet_dao = ReplySnippetDAO(self.session)

    async def get_meta_config(self, event_type: str) -> MetaTemplateConfig | None:
        return await self._meta_dao.get_by_event_type(event_type)

    async def list_meta_configs(self) -> list[MetaTemplateConfig]:
        return await self._meta_dao.list_all()

    async def update_meta_config(
        self,
        event_type: str,
        template_name: str,
        language_code: str,
        updated_by: str | None = None,
    ) -> MetaTemplateConfig:
        return await self._meta_dao.upsert(
            event_type=event_type,
            template_name=template_name,
            language_code=language_code,
            updated_by=updated_by,
        )

    async def list_snippets(
        self,
        category: str | None = None,
        locale: str | None = None,
        is_active: bool | None = True,
    ) -> list[ReplySnippet]:
        return await self._snippet_dao.list_filtered(
            category=category, locale=locale, is_active=is_active
        )

    async def get_snippet(self, snippet_id: str) -> ReplySnippet | None:
        return await self._snippet_dao.get_by_id(snippet_id)

    async def create_snippet(
        self,
        title: str,
        category: str,
        content: str,
        locale: str,
        created_by: str | None = None,
    ) -> ReplySnippet:
        snippet = ReplySnippet.new(
            title=title,
            category=category,
            content=content,
            locale=locale,
            created_by=created_by,
        )
        return await self._snippet_dao.create(snippet)

    async def update_snippet(
        self,
        snippet_id: str,
        title: str | None = None,
        category: str | None = None,
        content: str | None = None,
        locale: str | None = None,
    ) -> ReplySnippet:
        return await self._snippet_dao.update(
            snippet_id=snippet_id,
            title=title,
            category=category,
            content=content,
            locale=locale,
        )

    async def deactivate_snippet(self, snippet_id: str) -> ReplySnippet:
        return await self._snippet_dao.soft_delete(snippet_id)
