#!/usr/bin/env python3
"""
Outlier Scanner — Research Agent Worker
Scans target accounts for 10x+ outlier reels, saves to pipeline/outliers.json
"""

import json
import sys
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

PIPELINE_DIR = Path(__file__).parent.parent / "pipeline"
OUTLIERS_FILE = PIPELINE_DIR / "outliers.json"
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


def compute_median(values: List[int]) -> float:
    if not values:
        return 0.0
    sorted_vals = sorted(values)
    n = len(sorted_vals)
    if n % 2 == 0:
        return (sorted_vals[n//2 - 1] + sorted_vals[n//2]) / 2
    return sorted_vals[n//2]


def normalize_slug(text: str) -> str:
    """Create URL-safe slug from topic title"""
    import re
    slug = re.sub(r'[^\w\s-]', '', text.lower())
    slug = re.sub(r'[\s_-]+', '-', slug).strip('-')
    return slug[:80]


def scan_account(account: str, min_multiplier: int, min_views: int) -> List[Dict]:
    """
    Placeholder for actual platform API scanning.
    In production, replace with Instagram/TikTok/YouTube API calls.
    Returns list of outlier dicts.
    """
    # TODO: Integrate with actual platform APIs
    # For now, returns empty - research-agent will use WebSearch/WebFetch
    print(f"[Scanner] Scanning {account}... (API integration needed)")
    return []


def main():
    content_map = load_json(CONTENT_MAP_FILE)
    outliers_data = load_json(OUTLIERS_FILE)

    min_multiplier = content_map.get("min_outlier_multiplier", 10)
    min_views = content_map.get("min_outlier_views", 10000)
    target_accounts = content_map.get("target_accounts", [])

    if not target_accounts:
        print("[Scanner] No target_accounts configured in content_map.json")
        sys.exit(0)

    all_outliers = outliers_data.get("outliers", [])
    existing_ids = {o["reel_id"] for o in all_outliers}

    for account in target_accounts:
        print(f"[Scanner] Processing {account}...")
        new_outliers = scan_account(account, min_multiplier, min_views)

        for outlier in new_outliers:
            if outlier["reel_id"] in existing_ids:
                continue

            # Compute multiplier
            median_views = outlier.get("median_views", 1)
            views = outlier.get("views", 0)
            multiplier = views / median_views if median_views > 0 else 0

            if multiplier >= min_multiplier and views >= min_views:
                outlier["multiplier"] = round(multiplier, 1)
                outlier["normalized_slug"] = normalize_slug(outlier.get("topic_title", ""))
                outlier["scanned_at"] = datetime.utcnow().isoformat() + "Z"
                all_outliers.append(outlier)
                existing_ids.add(outlier["reel_id"])
                print(f"  [+] Outlier: {outlier['reel_id']} ({multiplier:.1f}x, {views} views)")

    # Sort by multiplier descending
    all_outliers.sort(key=lambda x: x.get("multiplier", 0), reverse=True)

    # Update accounts list with last scan time
    accounts_data = outliers_data.get("accounts", [])
    for account in target_accounts:
        existing = next((a for a in accounts_data if a["handle"] == account), None)
        if existing:
            existing["last_scanned"] = datetime.utcnow().isoformat() + "Z"
        else:
            accounts_data.append({
                "handle": account,
                "last_scanned": datetime.utcnow().isoformat() + "Z",
                "baseline_median": 0
            })

    save_json(OUTLIERS_FILE, {"accounts": accounts_data, "outliers": all_outliers})
    print(f"[Scanner] Done. Total outliers: {len(all_outliers)}")


if __name__ == "__main__":
    main()