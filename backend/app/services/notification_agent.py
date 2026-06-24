"""Notification Agent — calls N8N webhooks for email notifications."""

import httpx
import logging
from datetime import datetime, timezone
from app.config import settings

logger = logging.getLogger("safecare.notifications")

WEBHOOK_PATHS = {
    "prescription.approved": "/prescription-approved",
    "prescription.rejected": "/prescription-rejected",
    "documents.pending": "/documents-pending",
    "postinfusion.approved": "/postinfusion-approved",
    "postinfusion.rejected": "/postinfusion-rejected",
    "cycle.closed": "/cycle-closed",
}


class NotificationAgent:
    def __init__(self):
        self.base_url = settings.N8N_WEBHOOK_BASE
        self.api_key = settings.N8N_WEBHOOK_SECRET
        self.header_name = settings.N8N_API_HEADER_NAME
        logger.info(f"NotificationAgent init: base_url={self.base_url}")

    async def send(self, event_type: str, payload: dict) -> bool:
        if event_type not in WEBHOOK_PATHS:
            logger.error(f"Unknown event type: {event_type}")
            return False

        url = f"{self.base_url}{WEBHOOK_PATHS[event_type]}"
        headers = {
            self.header_name: self.api_key,
            "Content-Type": "application/json",
        }
        data = {
            "event": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **payload,
        }

        logger.info(f"Sending N8N webhook: {event_type} to {url}")
        logger.debug(f"Payload: {data}")

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(url, json=data, headers=headers)
                logger.info(f"N8N response: {response.status_code}")
                if response.status_code == 200:
                    return True
                else:
                    logger.warning(f"N8N error: {response.status_code} {response.text[:200]}")
                    return False
        except httpx.TimeoutException:
            logger.error(f"N8N TIMEOUT for {event_type} after 10s")
            return False
        except httpx.ConnectError as e:
            logger.error(f"N8N CONNECTION FAILED for {event_type}: {e}")
            return False
        except Exception as e:
            logger.error(f"N8N EXCEPTION for {event_type}: {type(e).__name__}: {e}")
            return False


notification_agent = NotificationAgent()
