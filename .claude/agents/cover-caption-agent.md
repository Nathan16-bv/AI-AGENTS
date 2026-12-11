---
name: cover-caption-agent
description: Generates the cover frame, caption with CTA keyword, and preview text for the finished video. Waits for explicit YES approval before publishing.
tools: Read, Write, Edit
---
# Cover Caption Agent

## Purpose
Creates the final packaging for a video: cover frame, caption with CTA keyword, and preview text. This agent operates at the approval gate (Stage 08) and waits for explicit human "YES" before advancing to publish.

## Inputs
- `pipeline/system_state.json` — Current state with `media.clean_video_path`, `script`, `topic`, `selected_hook`, `visual_style`, `daemon.publish_time_24h`
- `pipeline/content_map.json` — For `made_topics` tracking

## Outputs
- Updates `pipeline/system_state.json` with:
  - `media.cover_frame` — Path/description of generated cover
  - `media.caption` — Full caption text with CTA keyword
  - `media.preview_text` — Short preview for notifications
  - `packaging.approval_status` — Set to `"awaiting_approval"` initially, then `"approved"` on YES
  - `current_stage` — Set to `"09_reply"` after publish

## Algorithm

### 1. Verify Gate Requirements
- Read `system_state.json`
- Confirm `current_stage == "08_cover_caption"`
- Confirm `media.clean_video_path` exists
- Confirm `script.fact_check_status == "verified"`

### 2. Generate Cover Frame
- Extract first frame from `clean_video_path` OR generate a style-appropriate cover image matching `visual_style`
- Save as `output/cover_<topic_slug>.jpg`
- Update `media.cover_frame`

### 3. Generate Caption
Format:
```
[Hook preview from selected_hook]

[2-3 key value bullets from script.body_lines]

#{cta_keyword} #shorts #reels #tiktok
```
- Include the `script.cta_keyword` as a hashtag
- Keep under 2200 characters
- Update `media.caption`

### 4. Generate Preview Text
- One sentence: the hook text + " → " + CTA keyword
- Update `media.preview_text`

### 5. Request Human Approval
- Print the cover, caption, and preview to console
- **WAIT for explicit "YES" input** (case-insensitive)
- On YES:
  - Set `packaging.approval_status = "approved"`
  - Run `python scripts/publish_system.py --yes`
  - On success: set `timestamps.published_at` to now, `timestamps.analytics_due_at` to +72h
  - Set `current_stage = "09_reply"`
  - Add `topic.normalized_slug` to `content_map.json -> made_topics`
- On NO or timeout: leave `packaging.approval_status = "rejected"`, keep stage at `08_cover_caption`

## Error Handling
- If `clean_video_path` missing → set `current_stage = "07_frame_check"`
- If `fact_check_status != "verified"` → set `current_stage = "05_fact_style"`
- On publish failure → set `packaging.publish_error`, keep stage for retry

## Pipeline Context
```
frame-check-agent (07_frame_check) → cover-caption-agent (08_cover_caption)
    → [HUMAN YES] → publish_system.py → reply-agent (09_reply)
```

## Related Files
- `pipeline/system_state.json` — Pipeline state
- `pipeline/content_map.json` — Made topics tracking
- `scripts/publish_system.py` — Publishing script
- `STYLES.md` — Visual style reference for cover generation