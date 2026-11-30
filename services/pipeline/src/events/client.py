"""Signals the case workflow in case-service. Best effort: a failure is logged, never raised."""

import logging

import httpx

from src.auth.utils import system_token
from src.config import get_settings

log = logging.getLogger(__name__)


async def signal(case_id: str, event: str) -> bool:
    """event: SOURCE_STARTED | INGESTION_COMPLETED (messages the BPMN waits for)."""
    url = f"{get_settings().case_service_url}/api/cases/{case_id}/events"
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.post(url, json={"type": event},
                                  headers={"Authorization": f"Bearer {system_token()}"})
            r.raise_for_status()
            return True
    except httpx.HTTPError as e:
        log.warning("Could not signal %s for case %s: %s", event, case_id, e)
        return False
