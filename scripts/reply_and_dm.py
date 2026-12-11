#!/usr/bin/env python3
"""
Reply and DM — Reply Agent Worker
Polls comments, replies in brand voice, sends DM guides for CTA keyword
"""

import json
import sys
import os
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List

PIPELINE_DIR = Path(__file__).parent.parent / "pipeline"
SYSTEM_STATE_FILE = PIPELINE_DIR / "system_state.json"
CONTENT_MAP_FILE = PIPELINE_DIR / "content_map.json"
TONE_FILE = Path(__file__).parent.parent / "TONE.md"
ENGAGEMENT_LOG_FILE = PIPELINE_DIR / "engagement_log.json"


def load_json(path: Path) -> Dict:
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_json(path: Path, data: Dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_tone() -> str:
    if TONE_FILE.exists():
        with open(TONE_FILE, "r", encoding="utf-8") as f:
            return f.read()
    return ""


def fetch_new_comments(since_timestamp: str) -> List[Dict]:
    """
    Fetch new comments from platform APIs since last poll.
    Returns list of comment dicts with: id, user_id, username, text, timestamp
    """
    # TODO: Integrate with Instagram/TikTok/YouTube APIs
    print("[Reply] Fetching comments... (API integration needed)")
    return []


def generate_reply(comment_text: str, cta_keyword: str, tone: str) -> str:
    """Generate a brand-voice reply to a comment"""
    # Simplified - in production, use LLM with TONE.md as system prompt
    comment_lower = comment_text.lower()

    if cta_keyword.lower() in comment_lower:
        return "Sent! 📩 Check DMs for the guide."
    elif "?" in comment_text:
        return "Great q — the short answer: consistency beats intensity. Want the full breakdown?"
    elif any(w in comment_lower for w in ["love", "great", "awesome", "thanks", "helpful"]):
        return "Appreciate it! What part hit hardest?"
    elif any(w in comment_lower for w in ["disagree", "wrong", "nah", "nope"]):
        return "Fair point — different strokes! What's your take?"
    else:
        return "Good insight — thanks for sharing 🙌"


def send_dm_guide(user_id: str, username: str, cta_keyword: str, topic_title: str) -> bool:
    """Send DM with guide to user who commented CTA keyword"""
    # TODO: Integrate with platform DM APIs
    print(f"[DM] Would send guide to @{username} (id: {user_id}) for '{cta_keyword}'")
    return True


def main():
    parser = argparse.ArgumentParser(description="Poll comments, reply, send DMs")
    parser.add_argument("--once", action="store_true", help="Run single poll cycle")
    args = parser.parse_args()

    system_state = load_json(SYSTEM_STATE_FILE)
    content_map = load_json(CONTENT_MAP_FILE)
    engagement_log = load_json(ENGAGEMENT_LOG_FILE)

    if not system_state.get("timestamps", {}).get("published_at"):
        print("[Reply] No published_at timestamp - video not published yet")
        sys.exit(0)

    script = system_state.get("script", {})
    cta_keyword = script.get("cta_keyword", "guide")
    topic = system_state.get("topic", {})
    topic_title = topic.get("title", "video")

    sent_user_ids = set(content_map.get("sent_user_ids", []))

    # Get last poll time
    last_poll = engagement_log.get("last_poll", system_state["timestamps"]["published_at"])

    # Fetch new comments
    new_comments = fetch_new_comments(last_poll)

    if not new_comments:
        print("[Reply] No new comments")
        if not args.once:
            print("[Reply] Daemon mode: would schedule next poll in 15 min")
        sys.exit(0)

    print(f"[Reply] Processing {len(new_comments)} new comments")

    replies_sent = 0
    dms_sent = 0

    for comment in new_comments:
        user_id = comment.get("user_id", "")
        username = comment.get("username", "")
        text = comment.get("text", "")

        # Generate and post reply
        reply_text = generate_reply(text, cta_keyword, load_tone())
        print(f"  [Reply] @{username}: {reply_text}")
        # TODO: Post reply via platform API
        replies_sent += 1

        # Check for CTA keyword
        if cta_keyword.lower() in text.lower():
            if user_id not in sent_user_ids:
                if send_dm_guide(user_id, username, cta_keyword, topic_title):
                    sent_user_ids.add(user_id)
                    dms_sent += 1
                    print(f"  [DM] Sent guide to @{username}")
            else:
                print(f"  [DM] Skipped @{username} - already sent")

    # Update state
    content_map["sent_user_ids"] = list(sent_user_ids)
    save_json(CONTENT_MAP_FILE, content_map)

    # Log engagement
    engagement_log["last_poll"] = datetime.utcnow().isoformat() + "Z"
    engagement_log.setdefault("polls", []).append({
        "timestamp": engagement_log["last_poll"],
        "new_comments": len(new_comments),
        "replies_sent": replies_sent,
        "dms_sent": dms_sent
    })
    save_json(ENGAGEMENT_LOG_FILE, engagement_log)

    print(f"[Reply] Done. Replies: {replies_sent}, DMs: {dms_sent}")
    if not args.once:
        print("[Reply] Daemon mode: next poll in 15 minutes")


if __name__ == "__main__":
    main()