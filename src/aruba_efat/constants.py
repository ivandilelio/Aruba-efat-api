"""Base URLs and environment configuration for the Aruba API."""

from __future__ import annotations

from enum import Enum
from typing import Dict


class Environment(str, Enum):
    """Available Aruba environments."""

    DEMO = "demo"
    PROD = "prod"


ENDPOINTS: Dict[Environment, Dict[str, str]] = {
    Environment.DEMO: {
        "auth": "https://demoauth.fatturazioneelettronica.aruba.it",
        "api": "https://demows.fatturazioneelettronica.aruba.it",
    },
    Environment.PROD: {
        "auth": "https://auth.fatturazioneelettronica.aruba.it",
        "api": "https://ws.fatturazioneelettronica.aruba.it",
    },
}

DEFAULT_TIMEOUT = 30
"""Default HTTP timeout (seconds) for all requests."""

DEFAULT_USER_AGENT = "aruba-efat-api-python"
