"""Gemini API integration for GreenSpec AI.

Uses Google's supported google-genai Python SDK and Interactions API.
The helper is deliberately injectable so tests can run without network access
or a real API key.
"""

from __future__ import annotations

from typing import Callable, Optional

DEFAULT_GEMINI_MODEL = "gemini-4-hydrogen"


def generate_gemini_text(
    prompt: str,
    api_key: str,
    model: str = DEFAULT_GEMINI_MODEL,
    client_factory: Optional[Callable[..., object]] = None,
    timeout_seconds: float = 25.0,
) -> str:
    """Generate text with Gemini and return the response's output_text.

    Args:
        prompt: User-facing prompt to send to Gemini.
        api_key: Google AI Studio Gemini API key.
        model: Gemini model identifier. Defaults to Gemini 4 Hydrogen.
        client_factory: Optional client factory for tests; normally the SDK's
            ``google.genai.Client`` is imported and used automatically.

    Raises:
        ValueError: If required inputs are missing.
        RuntimeError: If Gemini returns no usable text.
        SDK exceptions: Propagated to the caller for fallback/error handling.
    """
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("The Gemini prompt cannot be empty.")
    if not isinstance(api_key, str) or not api_key.strip():
        raise ValueError("A Gemini API key is required.")
    if not isinstance(model, str) or not model.strip():
        raise ValueError("A Gemini model identifier is required.")
    if not isinstance(timeout_seconds, (int, float)) or timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be a positive number.")

    if client_factory is None:
        try:
            from google import genai
        except ImportError as exc:
            raise RuntimeError(
                "The Google Gemini SDK is not installed. Run: "
                "python -m pip install -r requirements.txt"
            ) from exc
        client_factory = genai.Client

    client = client_factory(api_key=api_key.strip())
    # `timeout` is a wall-clock budget for the complete Interactions API call.
    # Disabling automatic continuation avoids unexpectedly long multi-hop outputs.
    interaction = client.interactions.create(
        model=model.strip(),
        input=prompt.strip(),
        timeout=float(timeout_seconds),
        automatic_continuation=False,
    )
    answer = getattr(interaction, "output_text", "")
    if not isinstance(answer, str) or not answer.strip():
        raise RuntimeError("Gemini returned an empty text response.")
    return answer.strip()
