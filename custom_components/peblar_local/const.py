"""Constants for the Peblar (Local REST API) integration."""

from __future__ import annotations

import logging

DOMAIN = "peblar_local"
LOGGER = logging.getLogger(__package__)

CONF_TOKEN = "token"
CONF_MAX_CURRENT = "max_current"

DEFAULT_MAX_CURRENT = 16
MIN_CHARGE_CURRENT = 6
# The API allows 5 requests/s shared over all clients; each poll uses 4 requests.
SCAN_INTERVAL_SECONDS = 10

ACCESS_MODE_READ_WRITE = "ReadWrite"
