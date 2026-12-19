"""Upload an existing Reel from docs/previews/ straight to Facebook Page Drafts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from generate_content import CATALOG_PATH, ROOT, get_ist_now, load_json
from meta_publisher import upload_facebook_draft


def main() -> int:
    parser = argparse.ArgumentParser(description="Upload an existing Reel to Facebook Drafts")
    parser.add_argument("--reel-id", required=True, help="Reel ID from docs/data/catalog.json")
    args = parser.parse_args()

    catalog = load_json(CATALOG_PATH, {"reels": [], "stats": {}})
    reels = catalog.get("reels", [])
    target = next((r for r in reels if r.get("id") == args.reel_id), None)

    if target is None:
        print(f"[upload-draft] Reel not found in catalog: {args.reel_id}")
        return 1

    video_rel = target.get("video_preview") or f"previews/{args.reel_id}.mp4"
    video_path = ROOT / "docs" / video_rel
    if not video_path.exists():
        print(f"[upload-draft] Video file missing: {video_path}")
        return 1

    result = upload_facebook_draft(video_path, target)
    target.setdefault("publish", {})["facebook"] = result

    catalog["last_updated_ist"] = get_ist_now().strftime("%Y-%m-%d %H:%M IST")
    catalog["stats"] = {
        "total_generated": len(reels),
        "event_reels": sum(1 for r in reels if r.get("type") == "event_explainer"),
        "devotional_reels": sum(1 for r in reels if r.get("type") == "devotional_visual"),
        "fb_drafts_uploaded": sum(
            1 for r in reels if r.get("publish", {}).get("facebook", {}).get("status") == "draft_uploaded"
        ),
    }
    CATALOG_PATH.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[upload-draft] Result: {json.dumps(result, ensure_ascii=False)}")
    return 0 if result.get("status") == "draft_uploaded" else 1


if __name__ == "__main__":
    sys.exit(main())
