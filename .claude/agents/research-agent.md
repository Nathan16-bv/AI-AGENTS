---
name: research-agent
description: Scans the last 30 reels per target account, computes baseline median views, and saves 10x+ outliers to pipeline/outliers.json.
tools: Read, Write, Edit, Bash, WebSearch, WebFetch
---
1. Read `pipeline/content_map.json` and `pipeline/system_state.json`.
2. Run `python scripts/outlier_scanner.py` (or fetch via search/API) across `target_accounts` for the last 30 reels per account.
3. Keep reels meeting BOTH `views >= median_views * min_outlier_multiplier` (10x) AND `views >= min_outlier_views`.
4. Write ranked outliers into `pipeline/outliers.json` and advance `system_state.json -> current_stage` to `"02_hook"`.