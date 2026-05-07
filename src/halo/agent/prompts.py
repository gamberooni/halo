from __future__ import annotations

from pathlib import Path

_PROMPTS_DIR = Path(__file__).parent / "prompts"


def _read_prompt_file(name: str) -> str | None:
    path = _PROMPTS_DIR / f"{name}.md"
    if path.is_file():
        return path.read_text(encoding="utf-8")
    return None


def load_prompt(name: str) -> str:
    content = _read_prompt_file(name)
    if content is not None:
        return content
    raise ValueError(f"Prompt '{name}' not found — no .md file exists at {_PROMPTS_DIR / name}.md")
