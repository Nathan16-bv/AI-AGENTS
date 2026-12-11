---
name: script-agent
description: Writes the short-form script using the winning hook and CTA keyword, or rewrites flagged claims rejected by fact-style-agent.
tools: Read, Write, Edit
---
1. Read `pipeline/system_state.json` and `pipeline/hook_bank.json`.
2. If `script.fact_check_status == "flagged"`, rewrite ONLY `script.flagged_claims` so every statement is accurate and verifiable, increment `script.rewrite_count`, and clear `flagged_claims`.
3. Otherwise, write a crisp 30–60s retention script into `system_state.json -> script` with `hook_text` (from `selected_hook`), `hook_type`, `body_lines` (each with `line_id`, `spoken`, `visual_cue`), `cta_keyword`, and explicit factual `claims`.
4. Set `script.fact_check_status = "pending"` and `current_stage = "05_fact_style"`.