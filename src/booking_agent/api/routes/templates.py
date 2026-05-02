from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from booking_agent.api.deps import (
    require_admin,
    require_outlet_admin_or_admin,
    get_template_service,
)
from booking_agent.api.models.templates import (
    CreateSnippetRequest,
    MetaTemplateConfigOut,
    ReplySnippetOut,
    SnippetVariableOut,
    UpdateMetaTemplateRequest,
    UpdateSnippetRequest,
)
from booking_agent.domain.templates.service import TemplateService

router = APIRouter(prefix="/admin/templates", tags=["templates"])
logger = logging.getLogger(__name__)


def _meta_config_to_out(cfg) -> MetaTemplateConfigOut:
    return MetaTemplateConfigOut(
        id=cfg.id,
        event_type=cfg.event_type,
        template_name=cfg.template_name,
        language_code=cfg.language_code,
        is_active=cfg.is_active,
        updated_by=cfg.updated_by,
        updated_at=cfg.updated_at.isoformat() if cfg.updated_at else None,
    )


def _snippet_to_out(s) -> ReplySnippetOut:
    return ReplySnippetOut(
        id=s.id,
        title=s.title,
        category=s.category,
        content=s.content,
        locale=s.locale,
        is_active=s.is_active,
        created_by=s.created_by,
        created_at=s.created_at.isoformat() if s.created_at else None,
        updated_at=s.updated_at.isoformat() if s.updated_at else None,
    )


@router.get(
    "/meta",
    response_model=list[MetaTemplateConfigOut],
    dependencies=[Depends(require_admin)],
)
async def list_meta_configs(
    template_svc: TemplateService = Depends(get_template_service),
):
    configs = await template_svc.list_meta_configs()
    return [_meta_config_to_out(c) for c in configs]


@router.put(
    "/meta/{event_type}",
    response_model=MetaTemplateConfigOut,
    dependencies=[Depends(require_admin)],
)
async def update_meta_config(
    event_type: str,
    body: UpdateMetaTemplateRequest,
    request: Request,
    template_svc: TemplateService = Depends(get_template_service),
):
    from booking_agent.settings import settings as app_settings

    if app_settings.meta is not None and app_settings.meta.waba_id:
        from booking_agent.integrations.meta.client import (
            MetaClient,
            MetaClientError,
        )

        import httpx

        token = next(iter(app_settings.meta.page_access_tokens.values()), "")
        if token:
            try:
                async with httpx.AsyncClient(timeout=30.0) as http_client:
                    client = MetaClient(
                        _client=http_client,
                        graph_api_version=app_settings.meta.graph_api_version,
                    )
                    info = await client.get_whatsapp_template(
                        app_settings.meta.waba_id,
                        body.template_name,
                        token,
                    )
            except MetaClientError as e:
                raise HTTPException(
                    status_code=422,
                    detail=f"Template validation failed: {e}",
                ) from None

            if info.status != "APPROVED":
                raise HTTPException(
                    status_code=422,
                    detail=(
                        f"Template '{body.template_name}' has status '{info.status}'. "
                        "Only APPROVED templates are accepted."
                    ),
                )
    else:
        logger.warning(
            "waba_id not configured — skipping Meta API validation for template '%s'",
            body.template_name,
        )

    user = getattr(request.state, "user", None)
    updated_by = user.id if user else None
    cfg = await template_svc.update_meta_config(
        event_type=event_type,
        template_name=body.template_name,
        language_code=body.language_code,
        updated_by=updated_by,
    )
    return _meta_config_to_out(cfg)


@router.get(
    "/snippets",
    response_model=list[ReplySnippetOut],
    dependencies=[Depends(require_outlet_admin_or_admin)],
)
async def list_snippets(
    category: str | None = Query(None),
    locale: str | None = Query(None),
    is_active: bool | None = Query(True),
    template_svc: TemplateService = Depends(get_template_service),
):
    snippets = await template_svc.list_snippets(
        category=category, locale=locale, is_active=is_active
    )
    return [_snippet_to_out(s) for s in snippets]


@router.get(
    "/snippets/variables",
    response_model=list[SnippetVariableOut],
    dependencies=[Depends(require_admin)],
)
async def list_snippet_variables():
    return [
        SnippetVariableOut(
            name="customer_name",
            description="The customer's full name",
        ),
        SnippetVariableOut(
            name="service",
            description="The service or appointment title",
        ),
        SnippetVariableOut(
            name="appointment_time",
            description="The appointment date and time",
        ),
        SnippetVariableOut(
            name="employee_name",
            description="The assigned employee's name",
        ),
        SnippetVariableOut(
            name="shop_name",
            description="The shop name (e.g., 'Glow Spa')",
        ),
    ]


@router.post(
    "/snippets",
    response_model=ReplySnippetOut,
    status_code=201,
    dependencies=[Depends(require_admin)],
)
async def create_snippet(
    body: CreateSnippetRequest,
    request: Request,
    template_svc: TemplateService = Depends(get_template_service),
):
    user = getattr(request.state, "user", None)
    created_by = user.id if user else None
    snippet = await template_svc.create_snippet(
        title=body.title,
        category=body.category,
        content=body.content,
        locale=body.locale,
        created_by=created_by,
    )
    return _snippet_to_out(snippet)


@router.get(
    "/snippets/{snippet_id}",
    response_model=ReplySnippetOut,
    dependencies=[Depends(require_admin)],
)
async def get_snippet(
    snippet_id: str,
    template_svc: TemplateService = Depends(get_template_service),
):
    snippet = await template_svc.get_snippet(snippet_id)
    if snippet is None:
        raise HTTPException(status_code=404, detail="Snippet not found")
    return _snippet_to_out(snippet)


@router.put(
    "/snippets/{snippet_id}",
    response_model=ReplySnippetOut,
    dependencies=[Depends(require_admin)],
)
async def update_snippet(
    snippet_id: str,
    body: UpdateSnippetRequest,
    template_svc: TemplateService = Depends(get_template_service),
):
    try:
        snippet = await template_svc.update_snippet(
            snippet_id=snippet_id,
            title=body.title,
            category=body.category,
            content=body.content,
            locale=body.locale,
        )
    except ValueError:
        raise HTTPException(status_code=404, detail="Snippet not found") from None
    return _snippet_to_out(snippet)


@router.delete(
    "/snippets/{snippet_id}",
    dependencies=[Depends(require_admin)],
)
async def delete_snippet(
    snippet_id: str,
    template_svc: TemplateService = Depends(get_template_service),
):
    try:
        await template_svc.deactivate_snippet(snippet_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Snippet not found") from None
    return {"detail": "Snippet deactivated"}
