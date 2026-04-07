"""
AW Daily Report — Claude-powered productivity analysis.
Usage: python analysis/daily_report.py [YYYY-MM-DD]
"""

import json
import sys
import datetime
from pathlib import Path
from urllib.request import urlopen

import anthropic

ROOT = Path(__file__).parent.parent
CONFIG_PATH = ROOT / "config.json"


def load_config():
    return json.loads(CONFIG_PATH.read_text())


def today_range():
    if len(sys.argv) > 1:
        day = datetime.date.fromisoformat(sys.argv[1])
    else:
        day = datetime.date.today()
    local_tz = datetime.datetime.now().astimezone().tzinfo
    start = datetime.datetime(day.year, day.month, day.day, tzinfo=local_tz)
    end = start + datetime.timedelta(days=1)
    return start.isoformat(), end.isoformat(), day


def fetch_events(aw_host, bucket, start, end):
    url = f"{aw_host}/buckets/{bucket}/events?start={start}&end={end}&limit=10000"
    try:
        return json.loads(urlopen(url, timeout=5).read())
    except Exception:
        return []


def fetch_categories(aw_host):
    try:
        return json.loads(urlopen(f"{aw_host}/settings/classes", timeout=5).read())
    except Exception:
        return []


def summarize_window_events(events):
    """Aggregate time by app."""
    totals = {}
    for e in events:
        app = e.get("data", {}).get("app", "Unknown")
        totals[app] = totals.get(app, 0) + e.get("duration", 0)
    return sorted(totals.items(), key=lambda x: x[1], reverse=True)


def format_duration(seconds):
    h, m = divmod(int(seconds // 60), 60)
    return f"{h}h {m:02d}m" if h else f"{m}m"


def main():
    cfg = load_config()
    aw_host = cfg["aw_host"]
    hostname = cfg["hostname"]

    start, end, day = today_range()
    print(f"Fetching data for {day}...")

    # Fetch window events
    window_bucket = f"aw-watcher-window_{hostname}"
    window_events = fetch_events(aw_host, window_bucket, start, end)

    # Fetch health
    health = {}
    for bucket in ["aw-health-steps", "aw-health-sleep", "aw-health-exercises"]:
        health[bucket] = fetch_events(aw_host, bucket, start, end)

    # Summarize
    app_totals = summarize_window_events(window_events)
    total_tracked = sum(e.get("duration", 0) for e in window_events)

    top_apps_text = "\n".join(
        f"  {app}: {format_duration(sec)}" for app, sec in app_totals[:15]
    )

    steps_today = sum(
        e.get("data", {}).get("steps", 0) for e in health.get("aw-health-steps", [])
    )
    sleep_events = health.get("aw-health-sleep", [])
    sleep_min = sum(e.get("data", {}).get("duration_min", 0) for e in sleep_events)
    workouts = [
        e.get("data", {}).get("title", "Workout")
        for e in health.get("aw-health-exercises", [])
    ]

    # Build prompt for Claude
    prompt = f"""You are analyzing ActivityWatch productivity data for {day}.

## Screen Time Summary
Total tracked: {format_duration(total_tracked)}

Top apps by time:
{top_apps_text}

## Health Data
- Steps today: {steps_today:,}
- Sleep last night: {format_duration(sleep_min * 60)} ({round(sleep_min/60, 1)}h)
- Workouts: {', '.join(workouts) if workouts else 'none logged'}

## Analysis Task
Provide a concise daily report with:
1. **Productivity score** (0-10) based on app usage patterns
2. **What went well** (2-3 bullet points)
3. **What to improve** (1-2 bullet points)
4. **One specific recommendation** for tomorrow

Be direct and honest. If there's too much distraction time, say so. Keep the report under 300 words.
"""

    client = anthropic.Anthropic()
    print("\nGenerating report with Claude...\n")
    print("=" * 60)

    with client.messages.stream(
        model="claude-opus-4-6",
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        for text in stream.text_stream:
            print(text, end="", flush=True)

    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
