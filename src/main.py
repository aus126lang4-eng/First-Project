import argparse
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

from . import classifier, config, gainsight, outlook


def run(target_date: datetime, write_output: bool = True) -> list[dict]:
    print(f"=== Engagement automation: {target_date.date()} ({config.MODE} mode) ===")

    if config.MODE == "mock":
        meetings = outlook.load_mock_meetings()
        print(f"Loaded {len(meetings)} mock meetings")
    else:
        meetings = outlook.fetch_meetings_for_day(target_date)
        print(f"Fetched {len(meetings)} meetings from Outlook")

    results = []
    for m in meetings:
        print(f"\n- {m['subject']} ({m['start']})")
        try:
            analysis = classifier.analyze_meeting(m)
        except Exception as e:
            print(f"  ! Claude analysis failed: {e}")
            continue

        print(f"  customer_engagement: {analysis['is_customer_engagement']} "
              f"(confidence: {analysis.get('confidence')})")

        if not analysis["is_customer_engagement"]:
            print("  skip (internal/personal)")
            continue

        payload = gainsight.build_timeline_payload(m, analysis)
        resp = gainsight.post_activity(payload)

        results.append({
            "meeting": m,
            "analysis": analysis,
            "payload": payload,
            "gainsight_response": resp,
        })

    if write_output and results:
        out_dir = Path("output")
        out_dir.mkdir(exist_ok=True)
        out_file = out_dir / f"{target_date.date()}.json"
        out_file.write_text(json.dumps(results, ensure_ascii=False, indent=2))
        print(f"\nSaved {len(results)} drafts to {out_file}")

    print(f"\n=== Done. {len(results)} customer engagements processed. ===")
    return results


def main():
    parser = argparse.ArgumentParser(description="Auto-log Outlook meetings to Gainsight Timeline")
    parser.add_argument("--date", help="YYYY-MM-DD (default: today)")
    parser.add_argument("--yesterday", action="store_true", help="Run for yesterday")
    args = parser.parse_args()

    if args.yesterday:
        target = datetime.now() - timedelta(days=1)
    elif args.date:
        target = datetime.fromisoformat(args.date)
    else:
        target = datetime.now()

    try:
        run(target)
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
