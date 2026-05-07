import aiohttp
import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)


async def send_to_notion(url: str, tag: str, text: str) -> bool:
    """
    Send structured data to n8n webhook.
    n8n handles: Claude API call → Notion database entry.

    Payload schema:
    {
        "url":  "https://instagram.com/reel/...",  # source URL or "screenshot"
        "tag":  "london",                           # user-defined tag
        "text": "Raw text from reel description"   # processed by Claude in n8n
    }

    Returns True if webhook accepted the request (HTTP 200).
    """
    webhook_url = os.getenv('N8N_WEBHOOK_URL')

    if not webhook_url:
        logger.error("N8N_WEBHOOK_URL is not set")
        return False

    payload = {
        'url': url,
        'tag': tag,
        'text': text
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(webhook_url, json=payload) as response:
                status = response.status
                logger.info(f"Webhook response: {status} for url={url} tag={tag}")
                return status == 200
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return False