from datetime import datetime
import requests

from . import config


def build_timeline_payload(meeting: dict, analysis: dict) -> dict:
    """Build a Gainsight Timeline (Activity) API payload from a meeting + Claude analysis.

    Field names follow the Gainsight Timeline API. Some fields (CompanyId,
    activityTypeId) are tenant-specific GUIDs and must be filled in once known.
    """
    duration_min = _duration_minutes(meeting["start"], meeting["end"])
    notes = analysis.get("summary", "")
    if analysis.get("next_actions"):
        notes += "\n\nNext actions:\n- " + "\n- ".join(analysis["next_actions"])

    return {
        "subject": analysis.get("subject") or meeting["subject"],
        "notes": notes,
        "activityDate": meeting["start"],
        "durationInMinutes": duration_min,
        "type": analysis.get("activity_type", "Meeting"),
        "customerName": analysis.get("customer_name"),
        "internalAttendees": [meeting.get("organizer", "")],
        "externalAttendees": [
            a for a in meeting.get("attendees", [])
            if a and not a.endswith("@sap.example.com")
        ],
        "source": "Claude-Code-Automation",
        "sourceId": meeting["id"],
    }


def _duration_minutes(start_iso: str, end_iso: str) -> int:
    try:
        s = datetime.fromisoformat(start_iso.replace("Z", "+00:00"))
        e = datetime.fromisoformat(end_iso.replace("Z", "+00:00"))
        return int((e - s).total_seconds() / 60)
    except Exception:
        return 0


def post_activity(payload: dict) -> dict:
    """POST to Gainsight Timeline API. No-op if DRY_RUN is true."""
    if config.DRY_RUN:
        print(f"  [DRY_RUN] Would POST to Gainsight: {payload['subject']}")
        return {"dry_run": True, "payload": payload}

    url = f"https://{config.GAINSIGHT_DOMAIN}/v1/ant/activity/"
    headers = {
        "accesskey": config.GAINSIGHT_ACCESS_KEY,
        "Content-Type": "application/json",
    }
    r = requests.post(url, headers=headers, json=payload, timeout=30)
    r.raise_for_status()
    return r.json()
