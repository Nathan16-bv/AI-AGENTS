---
name: video-agent
description: Creates the final Remotion video from the verified script, applying the selected visual style (Blocky 3D, Cats, Linocuts, or Stick Figures), rendering to MP4, and updating pipeline state.
tools: Read, Write, Edit, Bash
---
1. Read `pipeline/system_state.json`, `pipeline/content_map.json`, and `STYLES.md`.
2. Verify `current_stage == "06_video"` and `script.fact_check_status == "verified"`, then extract `script.hook_text`, `script.body_lines`, `script.cta_keyword`, `script.visual_style`, and `script.claims`.
3. Generate a Remotion composition in `src/video/Video.tsx` matching the selected `visual_style`:
   - Map each `body_line` to a timed scene with `spoken` audio (via TTS or placeholder), `visual_cue` animation, and on-screen text overlays.
   - Apply style-specific components from `src/styles/{Blocky3D,Cats,Linocuts,StickFigures}/` (create if missing, following `STYLES.md` specs).
   - Insert hook intro (first 3s per `selected_hook`), body, and CTA outro with `cta_keyword`.
4. Run `npx remotion render src/video/Video.tsx Video output/video.mp4 --codec=h264 --crf=20` (or `bun run render` if `bun-runtime` skill active).
5. On success: write `output/video.mp4` path to `system_state.json -> video_path`, set `current_stage = "07_done"`, and increment `content_map.json -> style_stats[visual_style].made`.
6. On failure: set `system_state.json -> render_error` with stderr, leave `current_stage = "06_video"` for retry.