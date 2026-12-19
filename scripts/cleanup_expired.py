"""Remove SanatanVerse reels & preview files older than 48 hours from the web dashboard."""

from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path
from typing import Any

import pytz

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "docs" / "data" / "catalog.json"
DOCS_DIR = ROOT / "docs"
IST = pytz.timezone("Asia/Kolkata")
RETENTION_HOURS = 48


def parse_created_utc(reel: dict[str, Any]) -> dt.datetime | None:
    iso = reel.get("created_at_utc")
    if iso:
        try:
            parsed = dt.datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
            return parsed.astimezone(dt.timezone.utc) if parsed.tzinfo else parsed.replace(tzinfo=dt.timezone.utc)
        except Exception:
            pass

    ist_str = str(reel.get("created_at_ist", "")).replace("IST", "").strip()
    if ist_str:
        for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S"):
            try:
                naive = dt.datetime.strptime(ist_str, fmt)
                return IST.localize(naive).astimezone(dt.timezone.utc)
            except Exception:
                continue

    date_str = str(reel.get("date", "")).strip()
    if date_str:
        try:
            naive = dt.datetime.strptime(date_str, "%Y-%m-%d")
            return IST.localize(naive).astimezone(dt.timezone.utc)
        except Exception:
            pass
    return None


def prune_expired_reels(catalog: dict[str, Any], retention_hours: int = RETENTION_HOURS) -> int:
    now_utc = dt.datetime.now(dt.timezone.utc)
    cutoff = now_utc - dt.timedelta(hours=retention_hours)

    kept: list[dict[str, Any]] = []
    removed = 0
    for reel in catalog.get("reels", []):
        created = parse_created_utc(reel)
        if created is not None and created < cutoff:
            removed += 1
            for key in ("thumbnail", "video_preview"):
                rel = reel.get(key) or ""
                if rel:
                    p = DOCS_DIR / rel
                    if p.exists():
                        try:
                            p.unlink()
                            print(f"[cleanup] Deleted expired file: {rel}")
                        except Exception as exc:
                            print(f"[cleanup] Could not delete {rel}: {exc}")
        else:
            # Ensure timestamps exist for accurate client-side countdown
            if created is not None and not reel.get("created_at_utc"):
                reel["created_at_utc"] = created.isoformat()
            if created is not None and not reel.get("expires_at_utc"):
                reel["expires_at_utc"] = (created + dt.timedelta(hours=retention_hours)).isoformat()
            kept.append(reel)

    catalog["reels"] = kept
    catalog["stats"] = {
        "total_generated": len(kept),
        "event_reels": sum(1 for r in kept if r.get("type") == "event_explainer"),
        "devotional_reels": sum(1 for r in kept if r.get("type") == "devotional_visual"),
        "fb_drafts_uploaded": sum(
            1 for r in kept if r.get("publish", {}).get("facebook", {}).get("status") == "draft_uploaded"
        ),
    }
    return removed


def main() -> int:
    if not CATALOG_PATH.exists():
        print("[cleanup] catalog.json not found.")
        return 0
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    removed = prune_expired_reels(catalog, RETENTION_HOURS)
    catalog["last_updated_ist"] = dt.datetime.now(IST).strftime("%Y-%m-%d %H:%M IST")
    CATALOG_PATH.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[cleanup] Removed {removed} expired reel(s) older than {RETENTION_HOURS}h. Remaining: {len(catalog['reels'])}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
