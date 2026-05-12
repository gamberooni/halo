from __future__ import annotations

import base64
import logging
from io import BytesIO

import httpx
from openai import AsyncAzureOpenAI

from halo.settings import settings

logger = logging.getLogger(__name__)


async def _transcribe_audio(audio_bytes: bytes) -> str:
    audio_file = BytesIO(audio_bytes)
    audio_file.name = "audio.ogg"

    files = {"file": (audio_file.name, audio_file, "audio/ogg")}
    data = {"model": "whisper"}

    params = {"api-version": settings.azure_openai.api_version}

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{settings.azure_openai.endpoint.rstrip('/')}/openai/deployments/whisper/audio/transcriptions",
            params=params,
            headers={"api-key": settings.azure_openai.api_key.get_secret_value()},
            files=files,
            data=data,
        )

    if response.status_code >= 400:
        logger.error(
            "Whisper transcription failed: status=%s body=%s", response.status_code, response.text
        )
        raise RuntimeError(f"Whisper transcription failed: {response.status_code}")

    result = response.json()
    return result.get("text", "[Voice note: transcription unavailable]")


async def _describe_image(image_bytes: bytes) -> str:
    encoded = base64.b64encode(image_bytes).decode("utf-8")
    data_url = f"data:image/jpeg;base64,{encoded}"

    client = AsyncAzureOpenAI(
        azure_endpoint=settings.azure_openai.endpoint,
        api_key=settings.azure_openai.api_key.get_secret_value(),
        api_version=settings.azure_openai.api_version,
    )

    response = await client.chat.completions.create(
        model=settings.azure_openai.model,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Describe this image concisely in English. "
                            "Focus on what's relevant for a business "
                            "appointment booking context. Keep it under 3 sentences."
                        ),
                    },
                    {"type": "image_url", "image_url": {"url": data_url}},
                ],
            }
        ],
        max_tokens=300,
    )

    description = response.choices[0].message.content
    if not description:
        return "[Image: no description available]"
    return description
