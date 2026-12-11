#!/usr/bin/env python3
"""
Package and Notify — Video Agent Worker
Creates cover frame, caption, preview text, and prepares for approval gate
"""

import json
import sys
import os
import argparse
from pathlib import Path
from typing import Dict, Any

PIPELINE_DIR = Path(__file__).parent.parent / "pipeline"
SYSTEM_STATE_FILE = PIPELINE_DIR / "system_state.json"
CONTENT_MAP_FILE = PIPELINE_DIR / "content_map.json"
OUTPUT_DIR = Path(__file__).parent.parent / "output"


def load_json(path: Path) -> Dict:
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_json(path: Path, data: Dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def generate_cover_frame(video_path: str, topic: Dict, visual_style: str) -> str:
    """Extract or generate cover frame from video"""
    # TODO: Use ffmpeg to extract first frame or generate styled cover
    # ffmpeg -i video.mp4 -vframes 1 -q:v 2 cover.jpg
    cover_path = OUTPUT_DIR / f"cover_{topic.get('normalized_slug', 'video')}.jpg"
    # Placeholder - create empty file for now
    cover_path.touch()
    return str(cover_path)


def generate_caption(script: Dict, selected_hook: Dict, cta_keyword: str, topic: Dict) -> str:
    """Generate caption with hook preview, value bullets, and CTA hashtag"""
    hook_preview = script.get("hook_text", "")[:100]
    body_lines = script.get("body_lines", [])
    # Take first 2-3 body lines as value bullets - extract spoken text
    bullets = [b.get("spoken", "") if isinstance(b, dict) else str(b) for b in body_lines[:3]]
    caption_parts = [
        hook_preview,
        "",
        *[f"- {b}" for b in bullets],
        "",
        f"#{cta_keyword} #shorts #reels #tiktok"
    ]
    return "\n".join(caption_parts)


def generate_preview_text(script: Dict, cta_keyword: str) -> str:
    """Generate one-line preview for notifications"""
    hook = script.get("hook_text", "")[:80]
    return f"{hook} -> {cta_keyword}"


def main():
    parser = argparse.ArgumentParser(description="Package video for publishing")
    parser.add_argument("--preview-only", action="store_true", help="Only show preview, don't update state")
    args = parser.parse_args()

    system_state = load_json(SYSTEM_STATE_FILE)

    if system_state.get("current_stage") != "08_cover_caption" and not args.preview_only:
        print(f"[Package] Wrong stage: {system_state.get('current_stage')}")
        sys.exit(1)

    script = system_state.get("script", {})
    topic = system_state.get("topic", {})
    selected_hook = system_state.get("selected_hook", {})
    visual_style = system_state.get("visual_style", "Blocky 3D")
    clean_video_path = system_state.get("media", {}).get("clean_video_path", "")
    cta_keyword = script.get("cta_keyword", "guide")

    if not clean_video_path:
        print("[Package] No clean_video_path in state")
        sys.exit(1)

    # Generate packaging assets
    cover_frame = generate_cover_frame(clean_video_path, topic, visual_style)
    caption = generate_caption(script, selected_hook, cta_keyword, topic)
    preview_text = generate_preview_text(script, cta_keyword)

    # Update state
    system_state["media"]["cover_frame"] = cover_frame
    system_state["media"]["caption"] = caption
    system_state["media"]["preview_text"] = preview_text
    system_state["packaging"]["approval_status"] = "awaiting_approval"

    if not args.preview_only:
        save_json(SYSTEM_STATE_FILE, system_state)

    # Print for human review
    print("=" * 60)
    print("PACKAGE PREVIEW - Awaiting Human Approval")
    print("=" * 60)
    print(f"Topic: {topic.get('title', 'Unknown')}")
    print(f"Style: {visual_style}")
    print(f"CTA Keyword: {cta_keyword}")
    print(f"Cover: {cover_frame}")
    print(f"Video: {clean_video_path}")
    print("-" * 60)
    print("CAPTION:")
    print(caption)
    print("-" * 60)
    print(f"PREVIEW: {preview_text}")
    print("=" * 60)
    print("Reply 'YES' to approve and publish, or 'NO' to reject.")
    if args.preview_only:
        print("[Preview-only mode: state not updated]")
    else:
        print("[State updated: packaging.approval_status = awaiting_approval]")


if __name__ == "__main__":
    main()