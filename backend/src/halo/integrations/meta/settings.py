from __future__ import annotations

from pydantic import BaseModel, Field


class MetaSettings(BaseModel):
    verify_token: str
    app_secret: str
    waba_id: str | None = None
    page_access_tokens: dict[str, str] = Field(default_factory=dict)
    phone_number_ids: dict[str, str] = Field(default_factory=dict)
    graph_api_version: str = "v21.0"
    template_booking_confirmation: str = "booking_confirmation"
    template_booking_cancellation: str = "booking_cancellation"
    template_appointment_updated: str = "appointment_updated"
    template_appointment_reminder: str = "appointment_reminder"
    template_re_engagement: str = "re_engagement"
    template_language_code: str = "en_US"
    reminder_hours_before: int = 24
    blast_messages_per_second: float = 20.0
    whatsapp_burst_limit: int = 80
    messenger_burst_limit: int = 200
    instagram_burst_limit: int = 200
    whatsapp_template_daily_limit: int = 1000
