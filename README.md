# ActivityWatch Personal Stack

A companion toolkit for [ActivityWatch](https://activitywatch.net/) that adds:

- **Android health sync** — Steps, sleep, workouts, heart rate via ADB + Health Connect
- **RPG daily journal** — Morning/midday/evening check-ins with voice transcription
- **FocusBlocker** — Auto-detects and blocks distraction sites after N minutes
- **Claude integration** — Ask Claude to analyze your productivity data in plain English

## Quick Start

```bash
git clone https://github.com/YOUR_USERNAME/aw-personal-stack
cd aw-personal-stack
pip install -r requirements.txt
python setup.py
```

The setup wizard will ask ~10 questions and configure everything.

## What the wizard sets up

1. Detects your PC hostname and AW port
2. Configures Android health sync (optional — needs ADB)
3. Links Habitica for gamified habit tracking (optional)
4. Enables the RPG journal with your preferred session times
5. Sets FocusBlocker thresholds and blocklist
6. Pushes productivity category rules to AW
7. Registers Windows Task Scheduler tasks
8. Installs the Claude Code skill

## After Setup

**Ask Claude anything about your data:**
- "How productive was I today?"
- "Show my top apps this week"
- "How much did I sleep last night?"
- "Add crunchyroll to my blocklist"
- "What's my average focus score this month?"

**Run a daily report:**
```bash
python analysis/daily_report.py
python analysis/daily_report.py 2026-04-06   # specific date
```

## Folder Structure

```
aw-personal-stack/
├── setup.py                 # Onboarding wizard (run this first)
├── config.json.example      # Config template
├── requirements.txt
├── health-bridge/
│   └── watcher.py           # Android → AW health sync
├── journal/
│   └── aw_journal.py        # RPG daily check-in journal
├── focus-blocker/
│   └── distraction_watcher.py
├── claude/
│   └── SKILL.md             # Claude Code skill
├── analysis/
│   └── daily_report.py      # Claude-powered productivity report
└── scheduler/
    └── setup_tasks.ps1      # Windows Task Scheduler registration
```

## Requirements

- Python 3.10+
- [ActivityWatch](https://activitywatch.net/) running on localhost:5600
- ADB (for Android health sync) — install via Android Platform Tools
- Health Connect app on Android 14+
- Claude Code (for the AW skill) — `npm install -g @anthropic-ai/claude-code`

## Android Health Bridge

The health bridge reads from [Health Connect](https://health.google/) on Android via ADB.
You need the companion Android app (APK) installed on your phone.

See `health-bridge/README.md` for APK install instructions.

## Security Note

`config.json` contains your ADB device ID and Habitica credentials. It is gitignored — never commit it. Only `config.json.example` (no secrets) is tracked.

## License

MIT
