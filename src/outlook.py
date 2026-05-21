import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import msal
import requests

from . import config

TOKEN_CACHE_FILE = Path(".token_cache.json")
GRAPH_BASE = "https://graph.microsoft.com/v1.0"


def load_mock_meetings(path: str = "sample_data/meetings.json") -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _get_token() -> str:
    cache = msal.SerializableTokenCache()
    if TOKEN_CACHE_FILE.exists():
        cache.deserialize(TOKEN_CACHE_FILE.read_text())

    app = msal.PublicClientApplication(
        config.MS_CLIENT_ID,
        authority=f"https://login.microsoftonline.com/{config.MS_TENANT_ID}",
        token_cache=cache,
    )

    accounts = app.get_accounts()
    result = None
    if accounts:
        result = app.acquire_token_silent(config.MS_SCOPES, account=accounts[0])

    if not result:
        flow = app.initiate_device_flow(scopes=config.MS_SCOPES)
        if "user_code" not in flow:
            raise RuntimeError(f"Device flow failed: {flow}")
        print("\n=== Microsoft sign-in ===")
        print(flow["message"])
        print("=========================\n")
        result = app.acquire_token_by_device_flow(flow)

    if cache.has_state_changed:
        TOKEN_CACHE_FILE.write_text(cache.serialize())

    if "access_token" not in result:
        raise RuntimeError(f"Auth failed: {result.get('error_description')}")
    return result["access_token"]


def fetch_meetings_for_day(target_date: datetime) -> list[dict]:
    token = _get_token()
    start = target_date.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)

    params = {
        "startDateTime": start.astimezone(timezone.utc).isoformat(),
        "endDateTime": end.astimezone(timezone.utc).isoformat(),
        "$select": "id,subject,start,end,organizer,attendees,bodyPreview,isOnlineMeeting,categories",
        "$top": "100",
        "$orderby": "start/dateTime",
    }
    headers = {
        "Authorization": f"Bearer {token}",
        "Prefer": f'outlook.timezone="{config.TIMEZONE}"',
    }
    r = requests.get(f"{GRAPH_BASE}/me/calendarView", headers=headers, params=params, timeout=30)
    r.raise_for_status()
    raw = r.json().get("value", [])

    return [_normalize(ev) for ev in raw]


def _normalize(ev: dict) -> dict:
    return {
        "id": ev.get("id"),
        "subject": ev.get("subject", ""),
        "start": ev.get("start", {}).get("dateTime"),
        "end": ev.get("end", {}).get("dateTime"),
        "organizer": ev.get("organizer", {}).get("emailAddress", {}).get("address", ""),
        "attendees": [
            a.get("emailAddress", {}).get("address", "")
            for a in ev.get("attendees", [])
        ],
        "body_preview": ev.get("bodyPreview", ""),
        "is_online_meeting": ev.get("isOnlineMeeting", False),
        "categories": ev.get("categories", []),
    }
