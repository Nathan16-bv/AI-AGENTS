# Unified 12-Stage Self-Improving Content System

## Core Architecture

**State persistence:** `pipeline/system_state.json` — single source of truth for current stage, script status, media paths, timestamps, and daemon config.

**Data flow:** Each stage reads from `system_state.json` + supporting files (`outliers.json`, `hook_bank.json`, `content_map.json`), writes its outputs, and advances `current_stage`.

**Orchestration:** `scripts/daemon_24_7.py` runs continuously, advancing stages automatically except at the 7:00 PM approval gate.

---

## 12-Stage Loop

| Stage | Agent | Input | Output | Next Stage |
|-------|-------|-------|--------|------------|
| **01_research** | `@research-agent` | `content_map.json` (target_accounts, thresholds), `system_state.json` | `outliers.json` (ranked 10x+ reels) | `02_hook` |
| **02_hook** | `@hook-agent` | `outliers.json`, `hook_bank.json`, `system_state.json` | `hook_bank.json` (ranked templates), `selected_hook` | `03_strategy` |
| **03_strategy** | `@strategy-agent` | `content_map.json`, `outliers.json`, `hook_bank.json`, `system_state.json` | `topic`, `selected_hook` (pop remake or pick new outlier) | `04_script` |
| **04_script** | `@script-agent` | `system_state.json` (`selected_hook`), `hook_bank.json` | `script` (hook_text, body_lines[], cta_keyword, claims[]), `fact_check_status=pending` | `05_fact_style` |
| **05_fact_style** | `@fact-style-agent` | `system_state.json` (`script.claims`), `content_map.json`, `STYLES.md` | `script.fact_check_status=verified` OR `flagged` (bounce to 04), `visual_style` | `06_video` |
| **06_video** | `@video-agent` | `system_state.json` (`script`, `visual_style`) | `raw_video_path` (voiceover + frames + word-level captions) | `07_frame_check` |
| **07_frame_check** | `@frame-check-agent` | `raw_video_path` | `clean_video_path` (redrawn frames ≤ `max_redraws_per_frame`) | `08_cover_caption` |
| **08_cover_caption** | `@cover-caption-agent` | `clean_video_path`, `system_state.json` | Cover frame, caption + `cta_keyword`, preview text; **waits for `YES`** | `09_reply` (after publish) |
| **09_reply** | `@reply-agent` | `TONE.md`, `cta_keyword`, `sent_user_ids` | Replies + auto-DM guide to commenters (deduped) | — (runs 15-min polling post-publish) |
| **10_analytics** | `@analytics-agent` | `published_at` + 72h | Metrics (views, shares, saves, follows); **Hits → queue 3 new hooks**, **Flops → tag root causes** | `11_lesson` |
| **11_lesson** | `@lesson-agent` | Analytics results, `content_map.json` | New `lessons[]`, updated `style_stats`, `remake_queue`; reset `current_stage=01_research` | `01_research` (next cycle) |

---

## Key Invariants

1. **Fact-check gate:** Stage 05 *must* verify every claim. Unverified → bounce to 04 (max `max_rewrites=3`).
2. **Frame quality gate:** Stage 07 redraws broken frames up to `max_redraws_per_frame=3`; failures halt pipeline.
3. **Approval gate:** Stage 08 *requires* explicit `YES` before `python scripts/publish_system.py --yes` runs.
4. **Deduplication:** `sent_user_ids` prevents repeat DMs; `made_topics` prevents duplicate content.
5. **Remake priority:** Stage 03 always drains `remake_queue` (Hit remakes with 3 test hooks) before new topics.

---

## 24/7 Operation

```
┌─────────────────────────────────────────────────────────────────┐
│                    DAEMON LOOP (daemon_24_7.py)                 │
├─────────────────────────────────────────────────────────────────┤
│  01→02→03→04→05→06→07  (auto-advance, ~minutes each)           │
│                           ↓                                     │
│              08 @ 19:00 — PREVIEW → WAIT "YES" → PUBLISH       │
│                           ↓                                     │
│  09 — Reply/DM polling every 15 min (post-publish)             │
│                           ↓                                     │
│  10 — At 72h post-publish: pull metrics                         │
│  11 — Write lessons, queue remakes, reset to 01                │
└─────────────────────────────────────────────────────────────────┘
```

**Crash recovery:** `SessionStart` hook reinjects `system_state.json` on resume; daemon has exponential backoff on errors.

**Start daemon:**
```bash
python scripts/daemon_24_7.py
```

**Windows auto-start:** Task Scheduler → `pythonw scripts/daemon_24_7.py` at logon.

---

## Supporting Files

| File | Purpose |
|------|---------|
| `pipeline/content_map.json` | Config: thresholds, target_accounts, pillars, styles, style_stats, made_topics, remake_queue, lessons |
| `pipeline/outliers.json` | Scanned 10x+ outliers per account (accounts[], outliers[]) |
| `pipeline/hook_bank.json` | Ranked hook templates (hooks[] with type, multiplier, components) |
| `pipeline/system_state.json` | Runtime state: current_stage, script{}, media{}, timestamps{}, daemon{}, packaging{} |
| `STYLES.md` | Visual style reference for `@fact-style-agent` |
| `TONE.md` | Reply/DM voice guide for `@reply-agent` |