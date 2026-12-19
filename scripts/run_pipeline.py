"""Main SanatanVerse pipeline: creates 2x >=30s Reels/day, uploads FB Drafts, updates dashboard catalog."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any

from generate_content import (
    CATALOG_PATH,
    ROOT,
    build_reel_spec,
    get_ist_now,
    get_upcoming_events,
    load_json,
)
from generate_visuals import render_scene_images
from generate_voice import generate_audio_track
from meta_publisher import publish_to_meta_drafts
from render_video import render_reel_mp4

GENERATED_DIR = ROOT / "assets" / "generated"
PREVIEWS_DIR = ROOT / "docs" / "previews"


def save_catalog(catalog: dict[str, Any]) -> None:
    CATALOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CATALOG_PATH.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")


def run_single_slot(slot: int, force_mode: str = "auto", skip_upload: bool = False) -> dict[str, Any]:
    spec = build_reel_spec(slot=slot, force_mode=force_mode)
    work_dir = GENERATED_DIR / spec["id"]
    work_dir.mkdir(parents=True, exist_ok=True)
    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)

    print(f"\n=== SanatanVerse Slot {slot} | {spec['type']} | {spec['title']} ===")
    audio_path, audio_dur, voice_engine = generate_audio_track(spec, work_dir)
    scenes = render_scene_images(spec, work_dir)

    output_mp4 = GENERATED_DIR / f"{spec['id']}.mp4"
    thumb_src = work_dir / "thumb.jpg"
    final_dur = render_reel_mp4(scenes, audio_path, audio_dur, output_mp4, thumb_src)

    # Copy lightweight preview thumbnail into docs/previews/ for GitHub Pages dashboard
    thumb_dest = PREVIEWS_DIR / f"{spec['id']}.jpg"
    shutil.copy2(thumb_src, thumb_dest)

    # Optionally publish lightweight web MP4 preview if <= 10 MB (capped to last 6 previews)
    video_preview_rel = ""
    size_mb = output_mp4.stat().st_size / (1024 * 1024)
    if size_mb <= 10.0:
        preview_mp4 = PREVIEWS_DIR / f"{spec['id']}.mp4"
        shutil.copy2(output_mp4, preview_mp4)
        video_preview_rel = f"previews/{spec['id']}.mp4"

    if skip_upload:
        publish_status = {
            "facebook": {"platform": "facebook", "status": "skipped", "message": "Upload skipped by flag.", "video_id": None},
            "instagram": {"platform": "instagram", "status": "staged_for_audio", "message": "Ready for manual audio attach.", "recommended_song": spec["recommended_song"]},
        }
    else:
        publish_status = publish_to_meta_drafts(output_mp4, spec)

    record = {
        **spec,
        "duration_sec": round(final_dur, 1),
        "video_size_mb": round(size_mb, 2),
        "voice_engine": voice_engine,
        "thumbnail": f"previews/{spec['id']}.jpg",
        "video_preview": video_preview_rel,
        "artifact_filename": output_mp4.name,
        "publish": publish_status,
    }
    return record


def prune_old_preview_videos(catalog: dict[str, Any], keep_videos: int = 6) -> None:
    reels = catalog.get("reels", [])
    kept = 0
    for r in reels:
        vp = r.get("video_preview", "")
        if not vp:
            continue
        kept += 1
        if kept > keep_videos:
            old_file = ROOT / "docs" / vp
            if old_file.exists():
                old_file.unlink()
            r["video_preview"] = ""


def main() -> int:
    parser = argparse.ArgumentParser(description="SanatanVerse daily Reels pipeline")
    parser.add_argument("--slots", type=int, default=2, help="Number of reels to generate (default: 2)")
    parser.add_argument("--mode", choices=["auto", "event", "devotional"], default="auto")
    parser.add_argument("--skip-upload", action="store_true")
    args = parser.parse_args()

    now = get_ist_now()
    catalog = load_json(CATALOG_PATH, {"reels": [], "upcoming_events": [], "stats": {}})
    new_records: list[dict[str, Any]] = []

    for slot in range(1, args.slots + 1):
        rec = run_single_slot(slot=slot, force_mode=args.mode, skip_upload=args.skip_upload)
        new_records.append(rec)
        # Prepend newest first so upcoming run sees already-used event/theme IDs
        catalog.setdefault("reels", []).insert(0, rec)
        save_catalog(catalog)

    # Keep catalog bounded to latest 60 reels (30 days x 2/day)
    catalog["reels"] = catalog["reels"][:60]
    prune_old_preview_videos(catalog, keep_videos=6)
    catalog["upcoming_events"] = get_upcoming_events(now.date(), max_days=60)
    catalog["last_updated_ist"] = now.strftime("%Y-%m-%d %H:%M IST")
    catalog["stats"] = {
        "total_generated": len(catalog["reels"]),
        "event_reels": sum(1 for r in catalog["reels"] if r.get("type") == "event_explainer"),
        "devotional_reels": sum(1 for r in catalog["reels"] if r.get("type") == "devotional_visual"),
        "fb_drafts_uploaded": sum(
            1 for r in catalog["reels"] if r.get("publish", {}).get("facebook", {}).get("status") == "draft_uploaded"
        ),
    }
    save_catalog(catalog)

    print(f"\n[done] Generated {len(new_records)} reel(s). Catalog updated: {CATALOG_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
