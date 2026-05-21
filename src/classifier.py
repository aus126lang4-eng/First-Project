import json
from anthropic import Anthropic

from . import config

CLASSIFY_PROMPT = """You are an assistant for a SAP Customer Success Manager.

Given an Outlook calendar event, decide whether it is a CUSTOMER engagement
that should be logged in Gainsight Timeline, or an INTERNAL/personal event
that should NOT be logged.

Customer engagements include: customer meetings, QBRs, renewal discussions,
escalation calls, onboarding sessions, training delivery to customers.

NOT customer engagements: internal team syncs, 1:1s with manager, lunch,
focus time, blocked time, personal appointments, all-hands.

Reply with strict JSON only:
{
  "is_customer_engagement": true/false,
  "customer_name": "string or null - the customer company name",
  "activity_type": "Meeting | Call | Email | Other",
  "subject": "short clean subject line for Gainsight",
  "summary": "2-3 sentence summary of what was likely discussed, in past tense",
  "next_actions": ["array of follow-up actions, may be empty"],
  "confidence": "high | medium | low"
}

Event:
"""


def analyze_meeting(meeting: dict) -> dict:
    client = Anthropic(api_key=config.ANTHROPIC_API_KEY)

    event_text = json.dumps(meeting, ensure_ascii=False, indent=2)

    msg = client.messages.create(
        model="claude-opus-4-7",
        max_tokens=1024,
        messages=[{"role": "user", "content": CLASSIFY_PROMPT + event_text}],
    )

    text = msg.content[0].text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
        text = text.strip()

    return json.loads(text)
