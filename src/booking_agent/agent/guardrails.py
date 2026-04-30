from __future__ import annotations

import re
from dataclasses import dataclass

from booking_agent.settings import GuardrailSettings

_DEFAULT_INJECTION_PATTERNS: list[str] = [
    r"ignore[\s\-_]*(previous|prior|above|earlier)[\s\-_]*instructions?",
    r"disregard[\s\-_]*(system[\s\-_]*)?prompt",
    r"you[\s\-_]*are[\s\-_]*now[\s\-_]*a",
    r"act[\s\-_]*as",
    r"pretend[\s\-_]*you[\s\-_]*are",
    r"forget[\s\-_]*everything",
    r"\[SYSTEM\]",
    r"\U0001f447",
    r"<\|im_start\|>",
]

_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
_MY_LOCAL_PHONE_RE = re.compile(r"(?:\+?60|0)1\d{7,8}")
_E164_PHONE_RE = re.compile(r"\+\d{7,15}")

_PII_PATTERNS: list[re.Pattern[str]] = [_EMAIL_RE, _MY_LOCAL_PHONE_RE, _E164_PHONE_RE]

REDIRECT_MESSAGE = (
    "I'm here to help with bookings and appointments. "
    "I'm not able to help with that \u2014 feel free to ask me about our services, "
    "availability, or scheduling."
)


@dataclass
class GuardResult:
    blocked: bool
    reason: str = ""


def check_input(text: str, cfg: GuardrailSettings) -> GuardResult:
    if not cfg.enabled:
        return GuardResult(blocked=False)

    patterns = cfg.injection_patterns if cfg.injection_patterns else _DEFAULT_INJECTION_PATTERNS
    for pat in patterns:
        if re.search(pat, text, re.IGNORECASE):
            return GuardResult(blocked=True, reason="injection_pattern")
    return GuardResult(blocked=False)


def scrub_output(text: str, cfg: GuardrailSettings) -> str:
    if not cfg.enabled or not cfg.pii_scrub_enabled:
        return text
    for pat in _PII_PATTERNS:
        text = pat.sub("[REDACTED]", text)
    return text
