---
name: activitywatch
description: ActivityWatch operator and analyst. Use when the user asks about productivity, screen time, app usage, focus, distractions, health data, sleep, steps, heart rate, or any ActivityWatch data. Trigger on: "how productive was I", "what did I work on", "show my focus", "how much time did I spend", "my sleep last night", "steps today", "AW data", "category rules", "add to blocklist", "FocusBlocker", or any request to query or configure ActivityWatch.
---

# ActivityWatch Operator

Config file: read `../config.json` relative to this skill's install location, OR find `config.json` in the user's aw-personal-stack repo.

## Step 0: Load Live State (always, silently)

### 0a — Detect hostname and buckets
```
GET {{AW_HOST}}/buckets
```
Parse bucket IDs to find the active hostname (look for `aw-watcher-window_*`). Note all active watchers.

### 0b — Current category rules
```
GET {{AW_HOST}}/settings/classes
```
Load so you don't duplicate when adding.

### 0c — Read config.json
Find `config.json` in the aw-personal-stack repo. Note:
- `hostname` — PC name used in bucket IDs
- `adb_device` — Android device
- `habitica.enabled` — whether Habitica is connected
- `focus_blocker.blocklist` — current blocked domains

Summarize state in one line before answering.

---

## Architecture

| Watcher | Bucket | Tracks |
|---|---|---|
| aw-watcher-window | `aw-watcher-window_{{HOSTNAME}}` | Active app + window title |
| aw-watcher-afk | `aw-watcher-afk_{{HOSTNAME}}` | Keyboard/mouse idle |
| aw-watcher-web | `aw-watcher-web-*_{{HOSTNAME}}` | Browser URL + title |
| aw-journal | `aw-journal_{{HOSTNAME}}` | Daily check-in answers |
| aw-health-bridge | `aw-health-*` | Steps, sleep, HR, workouts |
| FocusBlocker | — | Auto-blocks distraction sites |

---

## Common Operations

### Query productivity for a time range
```
GET {{AW_HOST}}/buckets/aw-watcher-window_{{HOSTNAME}}/events?start=START_ISO&end=END_ISO&limit=10000
```
Aggregate by `data.app` or category. Show time per app/category.
Score breakdown: +2 = deep work, +1 = learning, 0 = neutral, -1 = social, -2 = distraction.

### Query today's health
```
GET {{AW_HOST}}/buckets/aw-health-steps/events?start=TODAY_ISO&limit=1000
GET {{AW_HOST}}/buckets/aw-health-sleep/events?start=YESTERDAY_ISO&limit=10
GET {{AW_HOST}}/buckets/aw-health-heartrate/events?start=TODAY_ISO&limit=1000
```

### Add/edit category rules
1. `GET {{AW_HOST}}/settings/classes` → load full array
2. Add/modify rules in memory
3. `POST {{AW_HOST}}/settings/classes` with full updated array

Rule format:
```json
{
  "name": ["Parent", "Sub"],
  "rule": {"type": "regex", "regex": "pattern", "ignore_case": true},
  "data": {"score": 2}
}
```
Score: -2 (very bad) to +2 (very productive). Never use `(?i)` prefix.

### Add to FocusBlocker blocklist
1. Find `config.json` in the aw-personal-stack repo
2. Append `domain.com` and `www.domain.com` to `focus_blocker.blocklist`
3. Save — FocusBlocker picks it up on next poll (60s)

### Generate productivity report
Fetch window events for the requested period. Then:
- Group by app name
- Map to categories using the live category rules
- Sum time per category
- Show: total tracked, top apps, category breakdown, productivity score
- Highlight anomalies (very long social/distraction, low work time)

### Generate weekly summary (with Claude analysis)
```python
# Run: python analysis/weekly_report.py
```
Fetches 7 days of data, calls Claude API with analysis prompts, returns insights.

---

## Category Score Scale
| Score | Meaning | Examples |
|---|---|---|
| 2 | Deep work | Coding, writing, video editing |
| 1 | Learning/productive support | Docs, reading, Notion |
| 0 | Neutral | File manager, settings |
| -1 | Social/light distraction | Discord, Twitter (brief) |
| -2 | Heavy distraction | YouTube rabbit holes, Netflix |

---

## Habitica Integration
If `habitica.enabled` is true in config:
- Journal fires Habitica daily check-ins
- FocusBlocker punishes Habitica tasks on distraction trigger
- Task IDs are in `config.json` under `habitica.task_ids`

---

## Key Paths (relative to repo root)
| What | Path |
|---|---|
| Config | `config.json` |
| Health watcher | `health-bridge/watcher.py` |
| Journal | `journal/aw_journal.py` |
| FocusBlocker distraction watcher | `focus-blocker/distraction_watcher.py` |
| Analysis scripts | `analysis/` |
| AW web UI | http://localhost:5600 |

---

## Update This Skill
After adding new watchers or buckets, update this file and re-run `setup.py --install-skill` to push the updated skill to `~/.claude/skills/activitywatch/`.
