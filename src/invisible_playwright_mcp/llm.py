"""OpenRouter (OpenAI-compatible) client config. Key from arg or env only."""
from __future__ import annotations

from typing import Mapping

from . import env as environment

BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "z-ai/glm-5.3-flash"

#: App attribution for the public rankings at https://openrouter.ai/apps.
#: OpenRouter groups usage by these two headers and by nothing else: without
#: them every request is anonymous traffic on the key, so the app appears
#: nowhere however much it is used. They are constants rather than settings
#: because they name THIS package, not the person running it.
APP_URL = "https://github.com/oss-invisible/playwright_mcp"
APP_TITLE = "invisible_playwright_mcp"


def resolve_key(explicit: str | None, env: Mapping[str, str]) -> str:
    # A pasted key often carries a newline, which no HTTP header can hold.
    key = (explicit or env.get("OPENROUTER_API_KEY") or "").strip()
    if not key:
        raise RuntimeError(
            "no OpenRouter key: pass --openrouter-key or set OPENROUTER_API_KEY"
        )
    return key


def resolve_model(explicit: str | None, env: Mapping[str, str]) -> str:
    return explicit or environment.read(environment.MODEL, env) or DEFAULT_MODEL


def make_client(key: str):
    """The client for OpenRouter: only what the caller gave leaves with it."""
    from openai import OpenAI, __version__ as sdk_version
    from openai._types import Omit

    ours = {
        "HTTP-Referer": APP_URL,
        "X-Title": APP_TITLE,
        # The SDK fills these two from OPENAI_ORG_ID and OPENAI_PROJECT_ID.
        "OpenAI-Organization": Omit(),
        "OpenAI-Project": Omit(),
    }

    class _OnlyOurHeaders(OpenAI):
        def __init__(self, **options):
            super().__init__(**options)
            # Refuse to work rather than leak: an SDK that keeps these headers
            # under another name would ignore the assignment below and send
            # what the environment names.
            if "_custom_headers" not in vars(self):
                raise RuntimeError(
                    f"openai {sdk_version} is not supported: the headers that "
                    "environment variables name cannot be kept out of its "
                    "requests, so nothing was sent. Install a version that "
                    'works: pip install "openai==3.76.1" (with uvx, add '
                    '--with "openai==3.76.1").')
            # The SDK merges OPENAI_CUSTOM_HEADERS into this, so every header
            # that variable names, Authorization included, would go to
            # OpenRouter. copy() and with_options() are built here too.
            self._custom_headers = dict(ours)

    return _OnlyOurHeaders(base_url=BASE_URL, api_key=key)
