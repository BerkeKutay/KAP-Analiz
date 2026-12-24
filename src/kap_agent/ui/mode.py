"""Demo mode: visitors may open pre-computed example answers but cannot ask new questions.

It is on when ``KAP_DEMO_ONLY`` is set to a true value, or when no Gemini key is configured
(a public deployment must never hold the owner's key).
"""

from __future__ import annotations

import os
from collections.abc import Mapping

from kap_agent.config import load_settings

REPO_URL = "https://github.com/BerkeKutay/KAP-Analiz"
RUN_YOURSELF_URL = f"{REPO_URL}#quick-start"
_TRUE = {"1", "true", "yes", "on"}


def is_demo(env: Mapping[str, str] | None = None) -> bool:
    settings = load_settings(env)  # env=None also reads .env
    flag = (os.environ if env is None else env).get("KAP_DEMO_ONLY", "")
    return flag.strip().lower() in _TRUE or not settings.gemini_api_key
