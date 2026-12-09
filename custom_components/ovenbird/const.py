"""Constants of the ovenbird integration."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Final

DOMAIN: Final = "ovenbird"
LOGGER: Final = logging.getLogger(__package__)

SUPPORTED_API_VERSIONS: Final = frozenset({1})

CONF_SCAN_INTERVAL: Final = "scan_interval"
DEFAULT_SCAN_INTERVAL_S: Final = 30
MIN_SCAN_INTERVAL_S: Final = 10
MAX_SCAN_INTERVAL_S: Final = 300

SLOW_REFRESH: Final = timedelta(minutes=5)
UNREACHABLE_ISSUE_AFTER: Final = timedelta(minutes=15)
REQUEST_TIMEOUT_S: Final = 10.0

ISSUE_UNREACHABLE: Final = "unreachable"
ISSUE_UNSUPPORTED_API: Final = "unsupported_api_version"

ALARM_PROBLEM_SEVERITIES: Final = frozenset({"warning", "critical"})

FRONTEND_URL_BASE: Final = "/ovenbird_frontend"
CARD_FILENAME: Final = "ovenbird-card.js"
