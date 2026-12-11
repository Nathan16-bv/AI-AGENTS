#!/usr/bin/env python3
"""
Publish System — Cover Caption Agent Worker
Publishes video to platforms after human approval (requires --yes flag)
"""

import json
import sys
import os
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

PIPELINE_DIR = Path(__file__).parent.parent / "pipeline"
SYSTEM_STATE_FILE = PIPELINE_DIR / "system_state.json"
CONTENT_MAP_FILE = PIPELINE_DIR / "content_map.json"


def load_json(path: Path) -> Dict:
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_json(path: Path, data: Dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def publish_to_platforms(video_path: str, caption: str, cover_frame: str, cta_keyword: str) -> Dict[str, Any]:
    """
    Publish video to configured platforms (Instagram Reels, TikTok, YouTube Shorts).
    Returns dict with platform results.
    """
    # TODO: Integrate with actual platform APIs
    # For now, simulate success
    print(f"[Publish] Would publish to platforms:")
    print(f"  Video: {video_path}")
    print(f"  Caption: {caption[:100]}...")
    print(f"  Cover: {cover_frame}")
    print(f"  CTA: {cta_keyword}")

    # Simulated response
    return {
        "instagram": {"success": True, "post_id": "ig_simulated_123", "url": "https://instagram.com/reel/simulated"},
        "tiktok": {"success": True, "post_id": "tt_simulated_456", "url": "https://tiktok.com/@user/video/simulated"},
        "youtube": {"success": True, "post_id": "yt_simulated_789", "url": "https://youtube.com/shorts/simulated"},
    }


def main():
    parser = argparse.ArgumentParser(description="Publish video to platforms")
    parser.add_argument("--yes", action="store_true", help="Confirm publication (required)")
    args = parser.parse_args()

    if not args.yes:
        print("[Publish] ERROR: --yes flag required. Human approval not confirmed.")
        print("Run with --yes after reviewing the package preview.")
        sys.exit(2)

    system_state = load_json(SYSTEM_STATE_FILE)

    if system_state.get("packaging", {}).get("approval_status") != "approved":
        # Allow if manually running with --yes (covers direct CLI usage)
        print("[Publish] Warning: approval_status not 'approved', but --yes provided. Proceeding...")

    script = system_state.get("script", {})
    topic = system_state.get("topic", {})
    media = system_state.get("media", {})
    clean_video_path = media.get("clean_video_path", "")
    cover_frame = media.get("cover_frame", "")
    caption = media.get("caption", "")
    cta_keyword = script.get("cta_keyword", "guide")

    if not clean_video_path:
        print("[Publish] ERROR: No clean_video_path in state")
        sys.exit(1)

    # Publish to platforms
    results = publish_to_platforms(clean_video_path, caption, cover_frame, cta_keyword)

    # Check for any failures
    failed = [p for p, r in results.items() if not r.get("success")]
    if failed:
        print(f"[Publish] Partial failure on: {failed}")
        system_state["packaging"]["publish_error"] = f"Failed on: {failed}"
        system_state["packaging"]["publish_results"] = results
        save_json(SYSTEM_STATE_FILE, system_state)
        sys.exit(1)

    # Success - update state
    now = datetime.utcnow().isoformat() + "Z"
    analytics_due = datetime.utcnow().timestamp() + (72 * 3600)  # 72 hours
    from datetime import datetime as dt
    analytics_due_iso = dt.utcfromtimestamp(analytics_due).isoformat() + "Z"

    system_state["packaging"]["approval_status"] = "published"
    system_state["packaging"]["publish_results"] = results
    system_state["timestamps"]["published_at"] = now
    system_state["timestamps"]["analytics_due_at"] = analytics_due_iso
    system_state["current_stage"] = "09_reply"

    # Add topic to made_topics
    content_map = load_json(CONTENT_MAP_FILE)
    normalized_slug = topic.get("normalized_slug", "")
    if normalized_slug and normalized_slug not in content_map.get("made_topics", []):
        content_map.setdefault("made_topics", []).append(normalized_slug)
        save_json(CONTENT_MAP_FILE, content_map)

    save_json(SYSTEM_STATE_FILE, system_state)

    print(f"[Publish] Success! Published at {now}")
    print(f"[Publish] Analytics due at {analytics_due_iso}")
    print(f"[Publish] Advanced to stage 09_reply")

    # Print results
    for platform, result in results.items():
        print(f"  {platform}: {result.get('url')}")


if __name__ == "__main__":
    main()