#!/usr/bin/env python3
"""
AW Personal Stack — Setup Wizard
Runs once to generate config.json and register Task Scheduler tasks.
"""

import json
import os
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
CONFIG_PATH = ROOT / "config.json"
EXAMPLE_PATH = ROOT / "config.json.example"


def banner():
    print()
    print("=" * 60)
    print("  ActivityWatch Personal Stack — Setup Wizard")
    print("=" * 60)
    print()


def ask(prompt, default=None, required=True):
    hint = f" [{default}]" if default else ""
    while True:
        val = input(f"  {prompt}{hint}: ").strip()
        if not val and default is not None:
            return default
        if val or not required:
            return val
        print("  (required)")


def ask_bool(prompt, default=True):
    hint = "Y/n" if default else "y/N"
    val = input(f"  {prompt} [{hint}]: ").strip().lower()
    if not val:
        return default
    return val in ("y", "yes")


def detect_hostname():
    return socket.gethostname()


def detect_adb_devices():
    try:
        result = subprocess.run(["adb", "devices"], capture_output=True, text=True, timeout=5)
        lines = result.stdout.strip().splitlines()[1:]
        devices = [l.split("\t")[0] for l in lines if "\tdevice" in l]
        return devices
    except Exception:
        return []


def setup_basic(config):
    print("── Basic Setup ──────────────────────────────────────────")
    detected = detect_hostname()
    config["hostname"] = ask("PC hostname", default=detected)

    aw_port = ask("ActivityWatch port", default="5600")
    config["aw_host"] = f"http://localhost:{aw_port}/api/0"

    print()


def setup_health_bridge(config):
    print("── Health Bridge (Android → AW) ────────────────────────")
    if not ask_bool("Enable Android health sync (requires ADB)?", default=True):
        config["adb_device"] = None
        print()
        return

    devices = detect_adb_devices()
    if devices:
        print(f"  Detected: {', '.join(devices)}")
        config["adb_device"] = ask("ADB device ID", default=devices[0])
    else:
        print("  No ADB devices found. Connect your phone and enable USB debugging.")
        config["adb_device"] = ask("ADB device ID (leave blank to skip)", required=False) or None

    config["poll_interval"] = int(ask("Health sync interval (seconds)", default="300"))
    print()


def setup_habitica(config):
    print("── Habitica Integration ─────────────────────────────────")
    if not ask_bool("Enable Habitica (gamified habit tracking)?", default=False):
        config["habitica"] = {"enabled": False, "user_id": "", "api_token": "", "task_ids": {}}
        print()
        return

    user_id = ask("Habitica User ID")
    api_token = ask("Habitica API Token")

    print("  Task IDs (from habitica.com — optional, for FocusBlocker punishment):")
    impulse_id = ask("  Impulse Control task ID", required=False) or ""
    bad_habits_id = ask("  No Bad Habits task ID", required=False) or ""

    config["habitica"] = {
        "enabled": True,
        "user_id": user_id,
        "api_token": api_token,
        "task_ids": {
            "impulse_control": impulse_id,
            "no_bad_habits": bad_habits_id,
        },
    }
    print()


def setup_journal(config):
    print("── Daily Journal ─────────────────────────────────────────")
    if not ask_bool("Enable RPG daily journal?", default=True):
        config["journal"] = {"enabled": False}
        print()
        return

    sessions = []
    for s in ["morning", "midday", "evening"]:
        if ask_bool(f"  Enable {s} session?", default=True):
            sessions.append(s)

    times = {}
    defaults = {"morning": "07:30", "midday": "13:00", "evening": "21:30"}
    for s in sessions:
        times[s] = ask(f"  {s.capitalize()} check-in time (HH:MM)", default=defaults[s])

    whisper = ask("Whisper model for voice transcription", default="base")

    config["journal"] = {
        "enabled": True,
        "sessions": sessions,
        "times": times,
        "whisper_model": whisper,
    }
    print()


def setup_focus_blocker(config):
    print("── FocusBlocker ─────────────────────────────────────────")
    if not ask_bool("Enable FocusBlocker (auto-block distractions)?", default=True):
        config["focus_blocker"] = {"enabled": False}
        print()
        return

    threshold = int(ask("Minutes before blocking a site", default="3"))

    with open(EXAMPLE_PATH) as f:
        example = json.load(f)

    config["focus_blocker"] = {
        "enabled": True,
        "threshold_minutes": threshold,
        "poll_interval": 60,
        "title_keywords": example["focus_blocker"]["title_keywords"],
        "blocklist": example["focus_blocker"]["blocklist"],
    }
    print()


def write_config(config):
    CONFIG_PATH.write_text(json.dumps(config, indent=2))
    print(f"  Config written → {CONFIG_PATH}")


def setup_scheduler(config):
    print("── Task Scheduler ───────────────────────────────────────")
    if not ask_bool("Register Windows Task Scheduler tasks now?", default=True):
        print("  Skipped. Run scheduler/setup_tasks.ps1 manually later.")
        print()
        return

    ps1 = ROOT / "scheduler" / "setup_tasks.ps1"
    try:
        result = subprocess.run(
            ["powershell", "-ExecutionPolicy", "Bypass", "-File", str(ps1),
             "-ConfigPath", str(CONFIG_PATH)],
            capture_output=True, text=True
        )
        if result.returncode == 0:
            print("  Tasks registered successfully.")
        else:
            print(f"  Warning: {result.stderr[:200]}")
            print("  Run scheduler/setup_tasks.ps1 manually as Administrator.")
    except FileNotFoundError:
        print("  PowerShell not found. Run scheduler/setup_tasks.ps1 manually.")
    print()


def setup_aw_categories(config):
    import urllib.request
    import urllib.error

    print("── AW Category Rules ────────────────────────────────────")
    if not ask_bool("Push recommended category rules to ActivityWatch?", default=True):
        print()
        return

    categories = [
        {"name": ["Work", "Code"], "rule": {"type": "regex", "regex": "code|cursor|vim|nvim|terminal|powershell|git|github|vscode|intellij|pycharm|webstorm", "ignore_case": True}, "data": {"score": 2}},
        {"name": ["Work", "Productivity Tools"], "rule": {"type": "regex", "regex": "notion|habitica|activitywatch|gmail|calendar|todoist|linear|jira|asana|clickup|trello", "ignore_case": True}, "data": {"score": 2}},
        {"name": ["Work", "Video Production"], "rule": {"type": "regex", "regex": "davinci|resolve|remotion|ffmpeg|kdenlive|premiere|after effects|capcut|audacity", "ignore_case": True}, "data": {"score": 2}},
        {"name": ["Learning", "Study"], "rule": {"type": "regex", "regex": "khan academy|coursera|udemy|edx|duolingo|anki|university|textbook|lecture", "ignore_case": True}, "data": {"score": 2}},
        {"name": ["Learning", "Docs"], "rule": {"type": "regex", "regex": "mdn|stack overflow|stackoverflow|documentation|docs\\.python|developer\\.mozilla|w3schools|github\\.com", "ignore_case": True}, "data": {"score": 1}},
        {"name": ["Health"], "rule": {"type": "regex", "regex": "health|fitness|workout|gym|sleep|steps|heart rate", "ignore_case": True}, "data": {"score": 1}},
        {"name": ["Social"], "rule": {"type": "regex", "regex": "instagram|twitter|x\\.com|whatsapp|discord|telegram|messenger|snapchat", "ignore_case": True}, "data": {"score": -1}},
        {"name": ["Entertainment", "Anime"], "rule": {"type": "regex", "regex": "crunchyroll|funimation|9anime|animix|anime", "ignore_case": True}, "data": {"score": -1}},
        {"name": ["Entertainment", "Gaming"], "rule": {"type": "regex", "regex": "steam|epic games|battlenet|riot|minecraft|valorant|league of legends|roblox|xbox|playstation", "ignore_case": True}, "data": {"score": -1}},
        {"name": ["Distraction"], "rule": {"type": "regex", "regex": "youtube|tiktok|reddit|twitch|netflix|facebook|primevideo|disneyplus|hbo", "ignore_case": True}, "data": {"score": -2}},
    ]

    aw_host = config.get("aw_host", "http://localhost:5600/api/0")
    url = f"{aw_host}/settings/classes"

    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(categories).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        urllib.request.urlopen(req, timeout=5)
        print(f"  {len(categories)} category rules pushed to AW.")
    except urllib.error.URLError as e:
        print(f"  Could not reach AW: {e}. Start AW and re-run or push manually.")
    print()


def print_next_steps(config):
    print("=" * 60)
    print("  Setup complete!")
    print("=" * 60)
    print()
    print("  Next steps:")
    print()
    print("  1. Install Python dependencies:")
    print("     pip install -r requirements.txt")
    print()

    if config.get("adb_device"):
        print("  2. Health Bridge — install the Android APK:")
        print("     See health-bridge/README.md")
        print()

    print("  3. Install the Claude Code skill:")
    print("     Copy claude/SKILL.md to ~/.claude/skills/activitywatch/SKILL.md")
    print("     (or run: python setup.py --install-skill)")
    print()
    print("  4. Open ActivityWatch: http://localhost:5600")
    print()
    print("  Done! Ask Claude: 'how productive was I today?'")
    print()


def install_claude_skill(config):
    skill_src = ROOT / "claude" / "SKILL.md"
    skill_dir = Path.home() / ".claude" / "skills" / "activitywatch"
    skill_dir.mkdir(parents=True, exist_ok=True)
    dest = skill_dir / "SKILL.md"

    content = skill_src.read_text()
    content = content.replace("{{HOSTNAME}}", config.get("hostname", ""))
    content = content.replace("{{AW_HOST}}", config.get("aw_host", "http://localhost:5600/api/0"))
    dest.write_text(content)
    print(f"  Claude skill installed → {dest}")


def main():
    banner()

    # Handle --install-skill flag
    if "--install-skill" in sys.argv:
        if not CONFIG_PATH.exists():
            print("  Run setup.py first to generate config.json")
            sys.exit(1)
        config = json.loads(CONFIG_PATH.read_text())
        install_claude_skill(config)
        return

    if CONFIG_PATH.exists():
        overwrite = ask_bool(f"config.json already exists. Overwrite?", default=False)
        if not overwrite:
            print("  Aborted.")
            return

    config = {}

    setup_basic(config)
    setup_health_bridge(config)
    setup_habitica(config)
    setup_journal(config)
    setup_focus_blocker(config)
    write_config(config)
    setup_aw_categories(config)

    # Offer to install Claude skill
    if ask_bool("Install Claude Code AW skill now?", default=True):
        install_claude_skill(config)
        print()

    setup_scheduler(config)
    print_next_steps(config)


if __name__ == "__main__":
    main()
