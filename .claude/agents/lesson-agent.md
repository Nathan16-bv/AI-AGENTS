---
name: lesson-agent
description: Synthesizes analytics results into actionable lessons, updates style_stats and remake_queue, and resets the pipeline to stage 01_research for the next cycle.
tools: Read, Write, Edit
---
# Lesson Agent

## Purpose
Final stage of the 12-stage loop. Consumes analytics results, writes distilled lessons to `content_map.json`, updates `style_stats` performance tracking, manages the `remake_queue`, and resets `current_stage` to `01_research` to begin the next production cycle.

## Inputs
- `pipeline/system_state.json` — Contains `topic`, `selected_hook`, `visual_style`, `timestamps.published_at`, analytics results
- `pipeline/content_map.json` — Contains `lessons`, `style_stats`, `remake_queue`, `made_topics`, `pillars`
- `pipeline/hook_bank.json` — For hook performance correlation

## Outputs
- Updates `pipeline/content_map.json`:
  - Appends synthesized `lessons[]` entries
  - Updates `style_stats[visual_style]` with latest performance
  - Maintains `remake_queue` (prunes old, keeps fresh)
- Updates `pipeline/system_state.json`:
  - `current_stage = "01_research"`
  - Clears `topic`, `selected_hook`, `script`, `media` for fresh cycle

## Algorithm

### 1. Read Final State
- Read `system_state.json` and `content_map.json`
- Confirm `current_stage == "11_lesson"`
- Extract the completed video's: `topic`, `visual_style`, `selected_hook.hook_type`, `engagement_score`, `classification` (Hit/Flop)

### 2. Synthesize Lessons (Beyond Analytics Agent's Raw Tags)
The analytics-agent adds raw tagged lessons. This agent **synthesizes** them into generalized, actionable rules:

**For HITs:**
- Identify what worked: hook_type + visual_style + pillar combination
- Create positive rule: "When [pillar] topic + [hook_type] + [visual_style] → high engagement"
- Confidence: "high" if multiple Hits confirm, "medium" if single

**For FLOPs:**
- Identify failure pattern from analytics tags
- Create avoidance rule: "Avoid [hook_type] for [pillar] topics" or "Test [visual_style] with stronger hooks first"
- Confidence: "medium" (single data point), "high" if pattern repeats

**Cross-Video Patterns:**
- Scan `lessons[]` for recurring themes (3+ similar tags)
- Promote to high-confidence strategic rules
- Example: If 3 finance videos with "question" hooks flop → "Finance topics: avoid question hooks, prefer mistake/contrarian"

### 3. Update Style Stats
- `style_stats[visual_style].runs += 1`
- `style_stats[visual_style].avg_score = rolling_average(previous_avg, new_score, runs)`
- Track `style_stats[visual_style].best_hook_type` (most frequent hook_type for Hits in this style)

### 4. Manage Remake Queue
- **Prune**: Remove remake_queue items older than 14 days (stale remakes)
- **Cap**: Keep max 10 items in remake_queue (prevent backlog)
- **Priority**: Ensure Hit remakes stay at front (FIFO within Hit items)

### 5. Update Made Topics
- Ensure `topic.normalized_slug` is in `made_topics` (idempotent)
- Prune `made_topics` if > 500 entries (keep recent 500)

### 6. Reset Pipeline for Next Cycle
Write `system_state.json`:
```json
{
  "current_stage": "01_research",
  "topic": null,
  "selected_hook": null,
  "script": {
    "fact_check_status": "pending",
    "rewrite_count": 0,
    "max_rewrites": 3,
    "flagged_claims": []
  },
  "visual_style": null,
  "media": {
    "broken_frames": [],
    "clean_video_path": "",
    "max_redraws_per_frame": 3
  },
  "daemon": {
    "publish_time_24h": "10:00"
  },
  "packaging": {
    "approval_status": "pending"
  },
  "timestamps": {
    "published_at": null,
    "analytics_due_at": null
  }
}
```
- Note: Preserve `daemon.publish_time_24h` and `media.max_redraws_per_frame` as config

### 7. Trigger Next Cycle
- Daemon will pick up `current_stage = "01_research"` and invoke research-agent
- Log cycle completion to `pipeline/cycle_log.json` with:
  - `cycle_end`: timestamp
  - `topic`: completed topic title
  - `classification`: Hit/Flop
  - `engagement_score`: final score
  - `visual_style`: used style
  - `hook_type`: used hook type

## Pipeline Context
```
analytics-agent (10_analytics) → lesson-agent (11_lesson)
    → RESET → research-agent (01_research) [NEXT CYCLE]
```

## Related Files
- `pipeline/system_state.json` — Pipeline state (reset here)
- `pipeline/content_map.json` — Long-term memory (lessons, style_stats, remake_queue, made_topics)
- `pipeline/hook_bank.json` — Hook performance reference
- `pipeline/cycle_log.json` — Historical cycle record (create if missing)

## Error Handling
- If `content_map.json` corrupted: rebuild from `cycle_log.json` + `hook_bank.json`
- If `system_state.json` write fails: retry 3x, then alert daemon
- Always preserve `lessons[]` and `style_stats` — they are the system's accumulated intelligence