"""Select upcoming spiritual event or devotional theme and generate metadata/script."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
from pathlib import Path
from typing import Any

import pytz
import requests

ROOT = Path(__file__).resolve().parent.parent
EVENTS_PATH = ROOT / "config" / "spiritual_events_2026_2027.json"
THEMES_PATH = ROOT / "config" / "devotional_themes.json"
CATALOG_PATH = ROOT / "docs" / "data" / "catalog.json"
IST = pytz.timezone("Asia/Kolkata")


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def get_ist_now() -> dt.datetime:
    return dt.datetime.now(IST)


def get_upcoming_events(today: dt.date, max_days: int = 30) -> list[dict[str, Any]]:
    events = load_json(EVENTS_PATH, [])
    upcoming = []
    for ev in events:
        try:
            ev_date = dt.date.fromisoformat(ev["date"])
        except Exception:
            continue
        delta = (ev_date - today).days
        if 0 <= delta <= max_days:
            item = dict(ev)
            item["days_away"] = delta
            upcoming.append(item)
    upcoming.sort(key=lambda x: x["days_away"])
    return upcoming


def find_active_event(today: dt.date, used_ids: set[str]) -> dict[str, Any] | None:
    events = load_json(EVENTS_PATH, [])
    candidates = []
    for ev in events:
        try:
            ev_date = dt.date.fromisoformat(ev["date"])
        except Exception:
            continue
        delta = (ev_date - today).days
        lead_days = int(ev.get("lead_days", 3))
        if 0 <= delta <= lead_days and ev["id"] not in used_ids:
            item = dict(ev)
            item["days_away"] = delta
            candidates.append(item)
    candidates.sort(key=lambda x: x["days_away"])
    return candidates[0] if candidates else None


def pick_devotional_theme(today: dt.date, slot: int, used_theme_ids: list[str]) -> dict[str, Any]:
    themes = load_json(THEMES_PATH, [])
    if not themes:
        raise RuntimeError("No devotional themes configured.")
    recent = set(used_theme_ids[-4:])
    fresh = [t for t in themes if t["id"] not in recent]
    pool = fresh if fresh else themes
    seed = int(hashlib.sha256(f"{today.isoformat()}-{slot}".encode()).hexdigest()[:8], 16)
    return dict(pool[seed % len(pool)])


def call_gemini_json(prompt: str) -> dict[str, Any] | None:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    model = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash").strip() or "gemini-2.0-flash"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.75,
            "responseMimeType": "application/json",
        },
    }
    try:
        resp = requests.post(url, json=payload, timeout=35)
        resp.raise_for_status()
        data = resp.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`").replace("json\n", "", 1).strip()
        return json.loads(cleaned)
    except Exception as exc:
        print(f"[content] Gemini fallback used ({exc})")
        return None


def enrich_event_with_gemini(event: dict[str, Any]) -> dict[str, Any] | None:
    prompt = f"""
You are the creative writer for "SanatanVerse", a premium Hindi+English devotional & mythological Instagram/Facebook Reels page.
Create JSON content for an UPCOMING HINDU SPIRITUAL EVENT explainer reel (>= 32 seconds spoken Hindi narration, warm, reverent, engaging, non-preachy, factual).

Event: {event['name_en']} ({event['name_hi']})
Date: {event['date']} (days away: {event.get('days_away', 0)})
Deity: {event['deity']}

Return strictly valid JSON with keys:
- "title": catchy short title (English + Hindi)
- "headline_hi": short punchy Devanagari headline (<= 7 words)
- "subtitle_hi": crisp Devanagari subtitle (<= 12 words)
- "three_points_hi": array of EXACTLY 3 concise auspicious deeds/facts in Devanagari Hindi (each <= 10 words)
- "closing_cta_hi": warm devotional comment CTA in Hindi (<= 7 words)
- "voice_script_hi": natural warm conversational Hindi narration (90-115 words, ~34-42 seconds when spoken calmly, NO markdown, NO stage directions, NO asterisks, sound like a real warm storyteller)
- "caption": bilingual Facebook/Instagram caption (Hindi + English + CTA + blank line)
- "hashtags": array of 10-12 relevant hashtags starting with #
- "recommended_song": one real popular calm devotional background track name to pair softly under narration
"""
    return call_gemini_json(prompt)


def enrich_devotional_with_gemini(theme: dict[str, Any]) -> dict[str, Any] | None:
    prompt = f"""
You are the creative director for "SanatanVerse", a cinematic AI Hindu devotional & mythological Reels page (inspired by dark-obsidian & gold Shiva Tandav / cosmic Sri Yantra / devotional reels).
Create JSON metadata for a SILENT/MUSIC-DRIVEN cinematic devotional reel (NO voiceover — viewer attaches trending devotional song on Instagram/Facebook).

Theme: {theme['title_en']} ({theme['title_hi']})
Deity: {theme['deity']}
Mood: {theme['song_mood']}

Return strictly valid JSON with keys:
- "title": evocative short title (English)
- "hook_hi": powerful short Devanagari title (2-4 words, e.g. हर हर महादेव)
- "sublines_hi": array of 3 poetic devotional lines in Devanagari (each <= 7 words)
- "caption": cinematic bilingual Hindi + English caption with emotional reverence and a comment CTA
- "hashtags": array of 10-12 relevant hashtags starting with #
- "recommended_song": exact well-known devotional song/track ideal for Instagram/Facebook Reels audio
- "song_start_hint": 1 short tip on which part of the song to sync with the video
"""
    return call_gemini_json(prompt)


def build_reel_spec(slot: int, today: dt.date | None = None, force_mode: str = "auto") -> dict[str, Any]:
    now = get_ist_now()
    target_date = today or now.date()

    catalog = load_json(CATALOG_PATH, {"reels": []})
    existing_reels = catalog.get("reels", [])
    used_event_ids = {
        r.get("event_id")
        for r in existing_reels
        if r.get("event_id") and r.get("date") == target_date.isoformat()
    }
    used_theme_ids = [r.get("theme_id") for r in existing_reels if r.get("theme_id")]

    event = None
    if force_mode in ("auto", "event"):
        # Only slot 1 auto-picks an upcoming event on the same day so slot 2 stays cinematic devotional
        # (unless force_mode == "event" explicitly requests it)
        if slot == 1 or force_mode == "event":
            event = find_active_event(target_date, used_event_ids)
        if force_mode == "event" and event is None:
            upcoming = get_upcoming_events(target_date, max_days=365)
            event = upcoming[0] if upcoming else None

    reel_id = f"{target_date.isoformat()}-slot{slot}-{hashlib.sha256(f'{now.timestamp()}-{slot}'.encode()).hexdigest()[:6]}"

    if event is not None:
        ai = enrich_event_with_gemini(event)
        headline_hi = (ai or {}).get("headline_hi") or event["headline_hi"]
        subtitle_hi = (ai or {}).get("subtitle_hi") or event["subtitle_hi"]
        three_points = (ai or {}).get("three_points_hi") or event["three_points_hi"]
        closing_cta = (ai or {}).get("closing_cta_hi") or event["closing_cta_hi"]
        voice_script = (ai or {}).get("voice_script_hi") or event["voice_script_hi"]
        title = (ai or {}).get("title") or f"{event['name_en']} ({event['name_hi']})"
        recommended_song = (ai or {}).get("recommended_song") or event["recommended_song"]

        default_tags = [
            f"#{event['name_en'].split()[0].lower()}",
            "#sanatanverse",
            "#hindufestival",
            "#sanatandharma",
            "#bhakti",
            "#spirituality",
            "#mythology",
            "#devotional",
            "#vedicwisdom",
            "#reelsindia",
        ]
        hashtags = (ai or {}).get("hashtags") or default_tags
        hashtags = [h if str(h).startswith("#") else f"#{h}" for h in hashtags][:14]

        default_caption = (
            f"✨ {event['name_hi']} ({event['date']}) ✨\n\n"
            f"{subtitle_hi}\n\n"
            + "\n".join(f"{i+1}. {p}" for i, p in enumerate(three_points[:3]))
            + f"\n\n{closing_cta}\n\n"
            f"Follow @SanatanVerse for daily Bhakti, Mythology & Sacred Wisdom 🙏"
        )
        caption = (ai or {}).get("caption") or default_caption

        return {
            "id": reel_id,
            "date": target_date.isoformat(),
            "slot": slot,
            "created_at_ist": now.strftime("%Y-%m-%d %H:%M IST"),
            "type": "event_explainer",
            "needs_voice": True,
            "event_id": event["id"],
            "event_date": event["date"],
            "event_name": event["name_en"],
            "theme_id": None,
            "deity": event["deity"],
            "palette": event.get("palette", "warm_temple"),
            "emblem": event.get("emblem", "vishnu"),
            "title": title,
            "headline_hi": headline_hi,
            "subtitle_hi": subtitle_hi,
            "points_hi": three_points[:3],
            "closing_cta_hi": closing_cta,
            "voice_script_hi": voice_script,
            "recommended_song": recommended_song,
            "song_mood": "Soft flute / gentle temple ambience under Hindi voiceover",
            "song_start_hint": "Keep music volume at 12–18% so the Hindi voice stays crystal clear",
            "caption": caption,
            "hashtags": hashtags,
            "tags_text": " ".join(hashtags),
            "full_description": f"{caption}\n\n{' '.join(hashtags)}",
            "min_duration_sec": 32,
            "ai_enhanced_text": bool(ai),
            "ai_image_prompt": (
                f"Serene glowing devotional spiritual temple background honoring {event['deity']} for {event['name_en']}, "
                "warm golden diyas, floating lotus petals, cosmic sacred light rays, dark obsidian-gold atmosphere, "
                "vertical 9:16 composition, no text, no watermark"
            ),
        }

    # Normal cinematic devotional visual reel (inspired by reference links #2 & #3)
    theme = pick_devotional_theme(target_date, slot, used_theme_ids)
    ai = enrich_devotional_with_gemini(theme)

    hook_hi = (ai or {}).get("hook_hi") or theme["hook_hi"]
    sublines_hi = (ai or {}).get("sublines_hi") or theme["sublines_hi"]
    title = (ai or {}).get("title") or theme["title_en"]
    recommended_song = (ai or {}).get("recommended_song") or theme["recommended_song"]
    song_start_hint = (ai or {}).get("song_start_hint") or theme["song_start_hint"]
    hashtags = (ai or {}).get("hashtags") or theme["tags"]
    hashtags = [h if str(h).startswith("#") else f"#{h}" for h in hashtags][:14]

    default_caption = (
        f"{theme['caption_line_hi']}\n\n"
        f"{theme['caption_line_en']}\n\n"
        f"Comment: {theme['cta_comment']}\n"
        f"Follow @SanatanVerse for daily devotional visuals & Sanatan stories ✨"
    )
    caption = (ai or {}).get("caption") or default_caption

    return {
        "id": reel_id,
        "date": target_date.isoformat(),
        "slot": slot,
        "created_at_ist": now.strftime("%Y-%m-%d %H:%M IST"),
        "type": "devotional_visual",
        "needs_voice": False,
        "event_id": None,
        "event_date": None,
        "event_name": None,
        "theme_id": theme["id"],
        "deity": theme["deity"],
        "palette": theme.get("palette", "shiva_emerald"),
        "emblem": theme.get("emblem", "shiva"),
        "title": title,
        "headline_hi": hook_hi,
        "subtitle_hi": theme["title_hi"],
        "points_hi": sublines_hi[:3],
        "closing_cta_hi": f"कमेंट करें — {theme['cta_comment']}",
        "voice_script_hi": "",
        "recommended_song": recommended_song,
        "song_mood": theme["song_mood"],
        "song_start_hint": song_start_hint,
        "caption": caption,
        "hashtags": hashtags,
        "tags_text": " ".join(hashtags),
        "full_description": f"{caption}\n\n{' '.join(hashtags)}",
        "min_duration_sec": 32,
        "ai_enhanced_text": bool(ai),
        "ai_image_prompt": (
            f"Cinematic mystical Hindu devotional art depicting cosmic aura of {theme['deity']}, "
            "golden Sri Yantra mandala glowing in swirling emerald and dark crimson smoke, divine light beams, "
            "floating golden embers, reverent spiritual luxury aesthetic, vertical 9:16, no text, no watermark"
        ),
    }


if __name__ == "__main__":
    sample = build_reel_spec(slot=1)
    print(json.dumps(sample, ensure_ascii=False, indent=2))
