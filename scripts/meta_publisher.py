"""Upload generated Reels as Facebook Page unpublished drafts (auto-resolves real Page ID)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import requests

GRAPH_VERSION = os.environ.get("META_GRAPH_VERSION", "v22.0").strip() or "v22.0"


def _resolve_page_credentials(configured_page_id: str, token: str) -> tuple[str, str, str]:
    """
    Resolve the real Graph API Page ID and Page Access Token.
    Fixes the common mistake of pasting the New Pages Experience profile/global ID (615...)
    or a User Access Token instead of the true Page ID + Page Token.
    Returns (page_id, page_token, note).
    """
    base = f"https://graph.facebook.com/{GRAPH_VERSION}"

    # 1. Check what /me returns for this token
    me_id = ""
    me_name = ""
    try:
        r_me = requests.get(
            f"{base}/me",
            params={"fields": "id,name", "access_token": token},
            timeout=20,
        )
        me_data = r_me.json()
        if "error" not in me_data:
            me_id = str(me_data.get("id", "")).strip()
            me_name = str(me_data.get("name", "")).strip()
    except Exception as exc:
        print(f"[meta] /me check skipped: {exc}")

    # 2. Check /me/accounts (succeeds if token is a User Access Token managing Pages)
    try:
        r_acc = requests.get(
            f"{base}/me/accounts",
            params={"fields": "id,name,access_token", "access_token": token},
            timeout=20,
        )
        acc_data = r_acc.json()
        pages = acc_data.get("data", []) if isinstance(acc_data, dict) else []
        if pages:
            chosen = None
            for p in pages:
                if str(p.get("id")) == configured_page_id:
                    chosen = p
                    break
            if chosen is None:
                for p in pages:
                    if "sanatan" in str(p.get("name", "")).lower():
                        chosen = p
                        break
            if chosen is None:
                chosen = pages[0]
            resolved_id = str(chosen["id"])
            resolved_token = str(chosen.get("access_token") or token)
            note = f"Auto-resolved Page '{chosen.get('name')}' ({resolved_id}) via /me/accounts."
            print(f"[meta] {note}")
            return resolved_id, resolved_token, note
    except Exception as exc:
        print(f"[meta] /me/accounts check skipped: {exc}")

    # 3. If token is already a Page Access Token, /me returns that exact Page's real ID
    #    (avoid using a 615... global profile ID which causes Graph error #100).
    if me_id and not me_id.startswith("615"):
        note = f"Using Page ID {me_id} ({me_name}) from /me."
        if configured_page_id and configured_page_id != me_id:
            print(f"[meta] Replacing configured ID {configured_page_id} with real Page ID {me_id}.")
        return me_id, token, note

    # 4. Fallback to configured value
    return configured_page_id, token, "Using configured FB_PAGE_ID."


def upload_facebook_draft(video_path: Path, spec: dict[str, Any]) -> dict[str, Any]:
    """
    Upload MP4 video to Facebook Page as an UNPUBLISHED DRAFT (published=false).
    It appears inside Meta Business Suite -> Content -> Drafts / Unpublished posts.
    """
    configured_page_id = os.environ.get("FB_PAGE_ID", "").strip()
    raw_token = os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip()

    if not raw_token:
        return {
            "platform": "facebook",
            "status": "staged_no_secrets",
            "message": "FB_PAGE_ACCESS_TOKEN not configured yet. Saved to web dashboard for manual upload.",
            "video_id": None,
        }

    if not video_path.exists():
        return {
            "platform": "facebook",
            "status": "error",
            "message": f"Video file not found: {video_path.name}",
            "video_id": None,
        }

    page_id, token, resolve_note = _resolve_page_credentials(configured_page_id, raw_token)
    if not page_id:
        return {
            "platform": "facebook",
            "status": "error",
            "message": "Could not determine Facebook Page ID. Check FB_PAGE_ID / token permissions.",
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
                    "published": "false",
                    "unpublished_content_type": "DRAFT",  # Required so it shows inside Meta Business Suite -> Drafts!
                },
                files={"source": (video_path.name, fh, "video/mp4")},
                timeout=180,
            )
        body = resp.json()
        if resp.status_code >= 400 or "error" in body:
            err = body.get("error", {}).get("message", resp.text[:300])
            print(f"[meta] Facebook draft upload error: {err} ({resolve_note})")
            return {
                "platform": "facebook",
                "status": "error",
                "message": err,
                "video_id": None,
            }
        video_id = body.get("id")
        print(f"[meta] Uploaded Facebook unpublished draft: video_id={video_id} ({resolve_note})")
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
