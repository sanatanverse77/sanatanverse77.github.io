"""Upload generated Reels as Facebook Page unpublished drafts (and optionally stage/publish IG)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import requests

GRAPH_VERSION = os.environ.get("META_GRAPH_VERSION", "v22.0").strip() or "v22.0"


def upload_facebook_draft(video_path: Path, spec: dict[str, Any]) -> dict[str, Any]:
    """
    Upload MP4 video to Facebook Page as an UNPUBLISHED DRAFT (published=false).
    It appears inside Meta Business Suite -> Content -> Drafts / Unpublished posts.
    """
    page_id = os.environ.get("FB_PAGE_ID", "").strip()
    token = os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip()

    if not page_id or not token:
        return {
            "platform": "facebook",
            "status": "staged_no_secrets",
            "message": "FB_PAGE_ID / FB_PAGE_ACCESS_TOKEN not configured yet. Saved to web dashboard for manual upload.",
            "video_id": None,
        }

    url = f"https://graph-video.facebook.com/{GRAPH_VERSION}/{page_id}/videos"
    title = spec.get("title", "SanatanVerse")[:250]
    description = spec.get("full_description", spec.get("caption", ""))

    # Attach song reminder right inside internal draft note if silent devotional reel
    if not spec.get("needs_voice") and spec.get("recommended_song"):
        description = (
            f"{description}\n\n"
            f"🎵 Suggested Audio (remove before publishing if desired): {spec['recommended_song']}"
        )

    try:
        with video_path.open("rb") as fh:
            resp = requests.post(
                url,
                data={
                    "access_token": token,
                    "title": title,
                    "description": description,
                    "published": "false",  # Sends straight to unpublished drafts!
                },
                files={"source": (video_path.name, fh, "video/mp4")},
                timeout=180,
            )
        body = resp.json()
        if resp.status_code >= 400 or "error" in body:
            err = body.get("error", {}).get("message", resp.text[:300])
            print(f"[meta] Facebook draft upload error: {err}")
            return {
                "platform": "facebook",
                "status": "error",
                "message": err,
                "video_id": None,
            }
        video_id = body.get("id")
        print(f"[meta] Uploaded Facebook unpublished draft: video_id={video_id}")
        return {
            "platform": "facebook",
            "status": "draft_uploaded",
            "message": "Uploaded to Facebook Page Drafts (Meta Business Suite -> Content -> Drafts).",
            "video_id": video_id,
        }
    except Exception as exc:
        print(f"[meta] Facebook draft upload exception: {exc}")
        return {
            "platform": "facebook",
            "status": "error",
            "message": str(exc),
            "video_id": None,
        }


def build_instagram_status(spec: dict[str, Any]) -> dict[str, Any]:
    """
    Note: Instagram's public Graph API does NOT provide a native 'Save as Draft' endpoint
    inside the Meta Business Suite Drafts UI, and trending licensed songs cannot be attached via API.
    So by default reels are staged in the SanatanVerse Studio dashboard with 1-click Copy buttons!
    """
    ig_user_id = os.environ.get("IG_USER_ID", "").strip()
    auto_publish = os.environ.get("IG_AUTO_PUBLISH", "false").lower() == "true"

    if not ig_user_id:
        return {
            "platform": "instagram",
            "status": "staged_for_audio",
            "message": "Ready in Dashboard! Open video, copy caption/tags, and attach recommended song in Instagram/Meta Business Suite.",
            "recommended_song": spec.get("recommended_song", ""),
        }

    if not auto_publish:
        return {
            "platform": "instagram",
            "status": "staged_for_draft",
            "message": "IG Graph API cannot create native UI drafts or attach trending songs. Use the Dashboard copy buttons + Meta Business Suite.",
            "recommended_song": spec.get("recommended_song", ""),
        }

    return {
        "platform": "instagram",
        "status": "requires_public_video_url",
        "message": "Set IG_AUTO_PUBLISH=false for manual trending audio staging, or host MP4 at a public HTTPS URL for direct Reels publish.",
        "recommended_song": spec.get("recommended_song", ""),
    }


def publish_to_meta_drafts(video_path: Path, spec: dict[str, Any]) -> dict[str, Any]:
    fb = upload_facebook_draft(video_path, spec)
    ig = build_instagram_status(spec)
    return {"facebook": fb, "instagram": ig}
