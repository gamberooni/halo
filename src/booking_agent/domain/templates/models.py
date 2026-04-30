from __future__ import annotations

from datetime import datetime, UTC
from typing import TYPE_CHECKING
from uuid import uuid4

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from booking_agent.infrastructure.orm import (
        MetaTemplateConfig as MetaTemplateConfigORM,
        ReplySnippet as ReplySnippetORM,
    )


class MetaTemplateConfig(BaseModel):
    id: str
    event_type: str
    template_name: str
    language_code: str
    is_active: bool = True
    updated_by: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def new(
        cls,
        event_type: str,
        template_name: str,
        language_code: str,
        updated_by: str | None = None,
    ) -> MetaTemplateConfig:
        return cls(
            id=str(uuid4()),
            event_type=event_type,
            template_name=template_name,
            language_code=language_code,
            updated_by=updated_by,
        )

    def to_orm(self) -> MetaTemplateConfigORM:
        from booking_agent.infrastructure.orm import (
            MetaTemplateConfig as MetaTemplateConfigORM,
        )

        return MetaTemplateConfigORM(
            id=self.id,
            event_type=self.event_type,
            template_name=self.template_name,
            language_code=self.language_code,
            is_active=self.is_active,
            updated_by=self.updated_by,
        )


class ReplySnippet(BaseModel):
    id: str
    title: str
    category: str
    content: str
    locale: str
    is_active: bool = True
    created_by: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def new(
        cls,
        title: str,
        category: str,
        content: str,
        locale: str,
        created_by: str | None = None,
    ) -> ReplySnippet:
        return cls(
            id=str(uuid4()),
            title=title,
            category=category,
            content=content,
            locale=locale,
            created_by=created_by,
        )

    def to_orm(self) -> ReplySnippetORM:
        from booking_agent.infrastructure.orm import (
            ReplySnippet as ReplySnippetORM,
        )

        return ReplySnippetORM(
            id=self.id,
            title=self.title,
            category=self.category,
            content=self.content,
            locale=self.locale,
            is_active=self.is_active,
            created_by=self.created_by,
        )
