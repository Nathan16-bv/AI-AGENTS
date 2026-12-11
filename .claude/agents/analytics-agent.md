---
name: analytics-agent
description: Pulls 72-hour post-publish metrics (views, shares, saves, follows), computes engagement_score, classifies Hit vs Flop, and queues remakes or tags root causes.
tools: Read, Write, Edit, Bash
---
# Analytics Agent

## Purpose
Runs at 72 hours post-publish to fetch performance metrics, classify the video as Hit or Flop using the weighted engagement_score, and either queue 3 new hook variations for remakes (Hits) or tag root causes for learning (Flops).

## Inputs
- `pipeline/system_state.json` — Contains `timestamps.published_at`, `timestamps.analytics_due_at`, `topic`, `selected_hook`, `visual_style`, `script.cta_keyword`
- `pipeline/content_map.json` — Contains `style_stats`, `lessons`, `remake_queue`
- `pipeline/hook_bank.json` — For hook performance reference

## Outputs
- Updates `pipeline/content_map.json`:
  - `style_stats[visual_style].runs` +1
  - `style_stats[visual_style].avg_score` updated with new engagement_score
  - If Hit: pushes 3 items to `remake_queue`
  - If Flop: appends to `lessons` with root cause tags
- Updates `pipeline/system_state.json`:
  - `current_stage = "11_lesson"`

## Algorithm

### 1. Verify Timing
- Read `system_state.json`
- Confirm `current_stage == "10_analytics"`
- Confirm `timestamps.analytics_due_at` <= now (72h post-publish)
- If early: wait/schedule for correct time

### 2. Fetch Metrics (via scripts/pull_analytics.py)
Call platform APIs for the published video:
- `views` — Total views at 72h
- `shares` — Share count
- `saves` — Save/bookmark count
- `follows` — New follows attributed to this video
- `comments` — Comment count (for context)
- `likes` — Like count (for context)

### 3. Compute Engagement Score
```
engagement_score = (shares + saves + follows) / views
```
- This weights high-intent actions (shares, saves, follows) over passive views
- Threshold from `content_map.json -> hit_engagement_threshold` (default 0.08)

### 4. Classify Hit vs Flop
- **HIT**: `engagement_score >= hit_engagement_threshold`
- **FLOP**: `engagement_score < hit_engagement_threshold`

### 5. Handle HIT → Queue Remakes
If HIT:
- Generate 3 hook variations from `hook_bank.json`:
  1. Same `hook_type`, different angle
  2. Different high-performing `hook_type` for this topic
  3. Top universal hook from `hook_bank.json`
- Each remake task:
  ```json
  {
    "original_outlier_id": "<topic.original_id>",
    "topic_title": "<topic.title> (Remake N)",
    "three_test_hooks": [
      { "pattern_id": "...", "hook_text": "...", "hook_type": "..." },
      { "pattern_id": "...", "hook_text": "...", "hook_type": "..." },
      { "pattern_id": "...", "hook_text": "...", "hook_type": "..." }
    ],
    "base_engagement_score": <score>,
    "base_visual_style": "<visual_style>"
  }
  ```
- Push all 3 to `content_map.json -> remake_queue` (FIFO)
- Update `style_stats[visual_style].avg_score` with rolling average

### 6. Handle FLOP → Tag Root Causes
If FLOP:
- Analyze failure signals:
  - Low views + low engagement → Hook failed (wrong hook_type or weak opener)
  - Decent views, low engagement → Content delivery failed (script, pacing, style mismatch)
  - Low saves/shares → CTA weak or value not clear
  - Low follows → Topic not aligned with audience growth
- Create lesson entry:
  ```json
  {
    "date": "2026-12-11",
    "rule": "Specific actionable insight (e.g., 'Question hooks underperform for finance topics; use mistake hooks instead')",
    "confidence": "high|medium|low",
    "evidence": {
      "video_topic": "<topic.title>",
      "visual_style": "<visual_style>",
      "hook_type": "<selected_hook.hook_type>",
      "engagement_score": <score>,
      "views": <views>,
      "shares": <shares>,
      "saves": <saves>,
      "follows": <follows>
    },
    "tags": ["hook_type:question", "style:Blocky 3D", "pillar:finance", "root_cause:weak_hook"]
  }
  ```
- Append to `content_map.json -> lessons`
- Update `style_stats[visual_style].avg_score` with rolling average

### 7. Advance Pipeline
- Set `system_state.json -> current_stage = "11_lesson"`

## Pipeline Context
```
reply-agent (09_reply) → [72h wait] → analytics-agent (10_analytics)
    → lesson-agent (11_lesson) → research-agent (01_research) [next cycle]
```

## Related Files
- `pipeline/system_state.json` — Pipeline state and timestamps
- `pipeline/content_map.json` — `style_stats`, `lessons`, `remake_queue`, `hit_engagement_threshold`
- `pipeline/hook_bank.json` — Hook performance reference
- `scripts/pull_analytics.py` — Platform API integration

## Error Handling
- API failures: retry with exponential backoff (max 3 retries)
- Missing metrics: log warning, use available data, mark confidence="low"
- If `published_at` null: set stage back to `08_cover_caption`