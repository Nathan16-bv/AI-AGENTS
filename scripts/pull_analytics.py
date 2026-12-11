#!/usr/bin/env python3
"""
Pull Analytics — Analytics Agent Worker
Fetches 72-hour metrics, computes engagement_score, classifies Hit/Flop
"""

import json
import sys
import os
import argparse
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any

PIPELINE_DIR = Path(__file__).parent.parent / "pipeline"
SYSTEM_STATE_FILE = PIPELINE_DIR / "system_state.json"
CONTENT_MAP_FILE = PIPELINE_DIR / "content_map.json"
HOOK_BANK_FILE = PIPELINE_DIR / "hook_bank.json"


def load_json(path: Path) -> Dict:
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_json(path: Path, data: Dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def fetch_metrics(post_ids: Dict[str, str]) -> Dict[str, Any]:
    """
    Fetch metrics from platform APIs for published video.
    Returns aggregated metrics across platforms.
    """
    # TODO: Integrate with Instagram/TikTok/YouTube Analytics APIs
    print("[Analytics] Fetching metrics... (API integration needed)")

    # Simulated metrics for testing
    return {
        "views": 150000,
        "shares": 3000,
        "saves": 5000,
        "follows": 2000,
        "comments": 800,
        "likes": 12000,
        "platform_breakdown": {
            "instagram": {"views": 60000, "shares": 1200, "saves": 2000, "follows": 800},
            "tiktok": {"views": 50000, "shares": 1000, "saves": 1500, "follows": 700},
            "youtube": {"views": 40000, "shares": 800, "saves": 1500, "follows": 500},
        }
    }


def compute_engagement_score(metrics: Dict) -> float:
    """Compute weighted engagement score: (shares + saves + follows) / views"""
    views = metrics.get("views", 0)
    if views == 0:
        return 0.0
    shares = metrics.get("shares", 0)
    saves = metrics.get("saves", 0)
    follows = metrics.get("follows", 0)
    return (shares + saves + follows) / views


def classify_hit_flop(engagement_score: float, threshold: float) -> str:
    """Classify as Hit or Flop based on threshold"""
    return "Hit" if engagement_score >= threshold else "Flop"


def generate_remake_tasks(topic: Dict, selected_hook: Dict, visual_style: str,
                          engagement_score: float, hook_bank: Dict) -> List[Dict]:
    """Generate 3 hook variations for Hit remakes"""
    hooks = hook_bank.get("hooks", {})

    # Get hook types from bank
    hook_types = {}
    for pattern_id, hook_data in hooks.items():
        htype = hook_data.get("hook_type", "unknown")
        if htype not in hook_types:
            hook_types[htype] = []
        hook_types[htype].append(hook_data)

    current_hook_type = selected_hook.get("hook_type", "mistake")

    tasks = []

    # Variation 1: Same hook_type, different angle
    same_type_hooks = hook_types.get(current_hook_type, [])
    if same_type_hooks:
        best_same = max(same_type_hooks, key=lambda h: h.get("avg_multiplier", 0))
        tasks.append({
            "pattern_id": best_same.get("pattern_id"),
            "hook_text": best_same.get("template", "").format(common_mistake="this habit"),
            "hook_type": current_hook_type
        })
    else:
        tasks.append({
            "pattern_id": selected_hook.get("pattern_id"),
            "hook_text": selected_hook.get("hook_text", ""),
            "hook_type": current_hook_type
        })

    # Variation 2: Different high-performing hook_type
    other_types = [ht for ht in hook_types.keys() if ht != current_hook_type]
    if other_types:
        # Pick type with highest avg multiplier
        best_other_type = max(other_types,
            key=lambda ht: max(h.get("avg_multiplier", 0) for h in hook_types[ht]))
        best_other = max(hook_types[best_other_type], key=lambda h: h.get("avg_multiplier", 0))
        tasks.append({
            "pattern_id": best_other.get("pattern_id"),
            "hook_text": best_other.get("template", "").format(common_mistake="this habit"),
            "hook_type": best_other_type
        })
    else:
        tasks.append(tasks[0])

    # Variation 3: Top universal hook
    all_hooks = []
    for hook_list in hook_types.values():
        all_hooks.extend(hook_list)
    if all_hooks:
        top_universal = max(all_hooks, key=lambda h: h.get("avg_multiplier", 0) * (h.get("sample_count", 1) ** 0.5))
        tasks.append({
            "pattern_id": top_universal.get("pattern_id"),
            "hook_text": top_universal.get("template", "").format(common_mistake="this habit"),
            "hook_type": top_universal.get("hook_type")
        })
    else:
        tasks.append(tasks[0])

    return tasks


def analyze_flop_root_causes(metrics: Dict, topic: Dict, selected_hook: Dict, visual_style: str) -> List[str]:
    """Analyze Flop metrics to determine root cause tags"""
    tags = []
    views = metrics.get("views", 0)
    shares = metrics.get("shares", 0)
    saves = metrics.get("saves", 0)
    follows = metrics.get("follows", 0)
    engagement_score = compute_engagement_score(metrics)

    hook_type = selected_hook.get("hook_type", "unknown")

    # Low views + low engagement = hook failed
    if views < 10000 and engagement_score < 0.05:
        tags.append("root_cause:weak_hook")
        tags.append(f"hook_type:{hook_type}")

    # Decent views but low engagement = content delivery failed
    elif views >= 10000 and engagement_score < 0.05:
        tags.append("root_cause:content_delivery")
        tags.append(f"style:{visual_style}")

    # Low saves/shares = CTA weak or value unclear
    if (shares + saves) / max(views, 1) < 0.02:
        tags.append("root_cause:weak_cta_or_value")

    # Low follows = topic not aligned with audience growth
    if follows / max(views, 1) < 0.005:
        tags.append("root_cause:topic_audience_mismatch")

    # Add context tags
    tags.append(f"style:{visual_style}")
    tags.append(f"hook_type:{hook_type}")

    # Pillar tag (simplified)
    pillar = topic.get("pillar", "unknown")
    tags.append(f"pillar:{pillar.lower().replace(' ', '_')}")

    return tags


def main():
    parser = argparse.ArgumentParser(description="Pull 72-hour analytics and classify Hit/Flop")
    parser.add_argument("--force", action="store_true", help="Run even if not 72h yet")
    args = parser.parse_args()

    system_state = load_json(SYSTEM_STATE_FILE)
    content_map = load_json(CONTENT_MAP_FILE)
    hook_bank = load_json(HOOK_BANK_FILE)

    if system_state.get("current_stage") != "10_analytics" and not args.force:
        print(f"[Analytics] Wrong stage: {system_state.get('current_stage')}")
        sys.exit(1)

    published_at = system_state.get("timestamps", {}).get("published_at")
    analytics_due = system_state.get("timestamps", {}).get("analytics_due_at")

    if not published_at:
        print("[Analytics] No published_at timestamp")
        sys.exit(1)

    # Check if 72h have passed (unless forced)
    if not args.force and analytics_due:
        due_dt = datetime.fromisoformat(analytics_due.replace("Z", "+00:00"))
        if datetime.now(timezone.utc) < due_dt:
            print(f"[Analytics] Too early. Due at {analytics_due}")
            sys.exit(0)

    topic = system_state.get("topic", {})
    selected_hook = system_state.get("selected_hook", {})
    visual_style = system_state.get("visual_style", "Blocky 3D")

    # Fetch metrics
    post_ids = system_state.get("packaging", {}).get("publish_results", {})
    metrics = fetch_metrics(post_ids)

    # Compute engagement score
    engagement_score = compute_engagement_score(metrics)
    threshold = content_map.get("hit_engagement_threshold", 0.08)
    classification = classify_hit_flop(engagement_score, threshold)

    print(f"[Analytics] Views: {metrics.get('views')}, Engagement: {engagement_score:.4f}")
    print(f"[Analytics] Threshold: {threshold}, Classification: {classification}")

    # Update style_stats
    style_stats = content_map.setdefault("style_stats", {})
    if visual_style not in style_stats:
        style_stats[visual_style] = {"runs": 0, "avg_score": 0.0, "best_hook_type": None}

    style_stat = style_stats[visual_style]
    runs = style_stat.get("runs", 0)
    prev_avg = style_stat.get("avg_score", 0.0)
    new_avg = (prev_avg * runs + engagement_score) / (runs + 1) if runs > 0 else engagement_score
    style_stat["runs"] = runs + 1
    style_stat["avg_score"] = round(new_avg, 4)

    # Track best hook type for this style
    if classification == "Hit":
        hook_type = selected_hook.get("hook_type")
        style_stat["best_hook_type"] = hook_type

    # Handle Hit vs Flop
    if classification == "Hit":
        print("[Analytics] HIT! Queueing 3 remake variations...")
        remake_tasks = generate_remake_tasks(topic, selected_hook, visual_style,
                                              engagement_score, hook_bank)

        remake_queue = content_map.setdefault("remake_queue", [])
        for i, task in enumerate(remake_tasks):
            remake_queue.append({
                "original_outlier_id": topic.get("original_id", ""),
                "topic_title": f"{topic.get('title', 'Video')} (Remake {i+1})",
                "three_test_hooks": remake_tasks,  # All 3 for the strategy agent to pick from
                "base_engagement_score": engagement_score,
                "base_visual_style": visual_style,
                "created_at": datetime.now(timezone.utc).isoformat() + "Z"
            })
        print(f"[Analytics] Added {len(remake_tasks)} tasks to remake_queue")

    else:  # Flop
        print("[Analytics] FLOP. Analyzing root causes...")
        root_cause_tags = analyze_flop_root_causes(metrics, topic, selected_hook, visual_style)

        lesson = {
            "date": datetime.now(timezone.utc).isoformat()[:10],
            "rule": f"Flop analysis: {', '.join(root_cause_tags)}",
            "confidence": "medium",
            "evidence": {
                "video_topic": topic.get("title", ""),
                "visual_style": visual_style,
                "hook_type": selected_hook.get("hook_type", ""),
                "engagement_score": round(engagement_score, 4),
                "views": metrics.get("views"),
                "shares": metrics.get("shares"),
                "saves": metrics.get("saves"),
                "follows": metrics.get("follows")
            },
            "tags": root_cause_tags
        }

        lessons = content_map.setdefault("lessons", [])
        lessons.append(lesson)
        print(f"[Analytics] Added lesson with tags: {root_cause_tags}")

    # Save updates
    save_json(CONTENT_MAP_FILE, content_map)

    # Advance stage
    system_state["current_stage"] = "11_lesson"
    system_state["analytics"] = {
        "engagement_score": round(engagement_score, 4),
        "classification": classification,
        "metrics": metrics,
        "analyzed_at": datetime.now(timezone.utc).isoformat() + "Z"
    }
    save_json(SYSTEM_STATE_FILE, system_state)

    print(f"[Analytics] Complete. Advanced to 11_lesson")


if __name__ == "__main__":
    main()