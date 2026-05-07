from __future__ import annotations

from pydantic import BaseModel


class MetaTemplateConfigOut(BaseModel):
    id: str
    event_type: str
    template_name: str
    language_code: str
    is_active: bool
    updated_by: str | None = None
    updated_at: str | None = None


class UpdateMetaTemplateRequest(BaseModel):
    template_name: str
    language_code: str = "en_US"


class ReplySnippetOut(BaseModel):
    id: str
    title: str
    category: str
    content: str
    locale: str
    is_active: bool
    created_by: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class CreateSnippetRequest(BaseModel):
    title: str
    category: str
    content: str
    locale: str


class UpdateSnippetRequest(BaseModel):
    title: str | None = None
    category: str | None = None
    content: str | None = None
    locale: str | None = None


class SnippetVariableOut(BaseModel):
    name: str
    description: str
