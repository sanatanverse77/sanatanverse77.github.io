"""Select upcoming spiritual event or devotional theme and generate metadata, script & 4 scene prompts."""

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
IG_HANDLE = "@sanatanverse23"
RETENTION_HOURS = 48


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


def default_event_scene_prompts(event: dict[str, Any]) -> list[str]:
    """Generate 4 story-matched visual prompts for any Hindu festival/event."""
    ev_id = event.get("id", "")
    deity = event.get("deity", "Lord Vishnu")
    name_en = event.get("name_en", "Hindu Festival")

    if "mokshada" in ev_id or "geeta" in ev_id:
        return [
            "Epic cinematic Indian devotional art of Lord Shri Krishna giving divine Bhagavad Gita teachings (updesh) to warrior Arjuna on ornate golden chariot at Kurukshetra, radiant golden sunbeams, vertical 9:16, no text, no watermark",
            "Glowing ancient open Bhagavad Gita sacred scripture resting on ornate wooden stand inside serene carved temple illuminated by golden light rays and warm brass diyas, ultra detailed, vertical 9:16, no text, no watermark",
            "Traditional Indian devotee hands lighting a glowing pure ghee brass diya lamp beside sacred green Tulsi plant in temple courtyard at twilight, warm golden glow and petals, vertical 9:16, no text, no watermark",
            "Majestic blue-skinned Lord Vishnu seated peacefully in radiant celestial Vaikuntha temple surrounded by blooming golden lotus flowers and divine cosmic light, vertical 9:16, no text, no watermark",
        ]
    if "shivratri" in ev_id:
        return [
            "Majestic Lord Shiva meditating in serene golden aura on Mount Kailash under starry night sky and crescent moon, glowing Trishul beside him, cinematic devotional art, vertical 9:16, no text, no watermark",
            "Close-up of sacred ancient Shivling being offered pure water, milk, and green belpatra leaves bathed in warm golden temple sunlight and incense smoke, vertical 9:16, no text, no watermark",
            "Epic cosmic Shiva Tandav dance amid swirling emerald and crimson smoke with glowing golden Sri Yantra halo behind, dramatic devotional digital art, vertical 9:16, no text, no watermark",
            "Glowing brass temple diyas illuminated around sacred Shiva shrine at midnight during Maha Shivratri celebration, reverent mystical atmosphere, vertical 9:16, no text, no watermark",
        ]
    if "sankranti" in ev_id:
        return [
            "Radiant golden Hindu Sun God Surya Dev riding celestial seven-horse chariot across glowing sunrise sky, epic devotional Indian painting, vertical 9:16, no text, no watermark",
            "Devotee offering water arghya from gleaming copper kalash pot facing rising golden morning sun over sacred river Ganga, sparkling sunbeams, vertical 9:16, no text, no watermark",
            "Traditional brass platter with sacred sesame seeds (til), jaggery (gur), marigold flowers, and glowing earthen diya for Makar Sankranti puja, warm golden tones, vertical 9:16, no text, no watermark",
            "Peaceful glowing Indian temple ghats at golden sunrise with flying sky lanterns and warm morning rays reflecting on calm sacred river, vertical 9:16, no text, no watermark",
        ]
    if "holi" in ev_id:
        return [
            "Divine Radha and Shri Krishna celebrating joyful Holi with vibrant organic gulal colors floating in warm golden sunlight in Vrindavan courtyard, cinematic devotional painting, vertical 9:16, no text, no watermark",
            "Young devotee Prahlad meditating serenely with folded hands amidst glowing protective golden divine aura honoring Lord Narasimha devotion, warm epic painting, vertical 9:16, no text, no watermark",
            "Close-up of colorful natural saffron, crimson, and marigold flower petals arranged around sacred brass diya for Holi puja, glowing festive art, vertical 9:16, no text, no watermark",
            "Grand illuminated Vrindavan temple bathed in gentle sunset rays and swirling golden flower petals, joyful spiritual harmony, vertical 9:16, no text, no watermark",
        ]
    if "ram-navami" in ev_id or "vijaya" in ev_id:
        return [
            "Majestic glowing Lord Shri Ram standing serenely in grand golden Ayodhya temple holding sacred bow and arrow, warm radiant divine light, epic Indian devotional art, vertical 9:16, no text, no watermark",
            "Devoted Lord Hanuman bowing humbly before radiant Lord Shri Ram, Maa Sita, and Lakshman inside glowing golden royal palace, deeply reverent painting, vertical 9:16, no text, no watermark",
            "Open sacred Ramcharitmanas scripture beside glowing brass diya, red tilak, and fresh marigold flowers on temple altar, warm golden lighting, vertical 9:16, no text, no watermark",
            "Grand glowing illuminated Ayodhya Ram Mandir skyline at twilight lit with thousands of golden earthen lamps reflecting on Sarayu river, vertical 9:16, no text, no watermark",
        ]
    # Universal devotional festival 4-scene arc
    return [
        f"Majestic glowing cinematic Indian devotional painting of {deity} honoring {name_en}, radiant golden aura inside ornate carved ancient temple, vertical 9:16, no text, no watermark",
        f"Close-up of traditional Hindu puja offerings — glowing brass ghee diya, yellow marigold flowers, sacred Tulsi leaves, and golden incense smoke, warm devotional light, vertical 9:16, no text, no watermark",
        f"Serene glowing ancient temple courtyard filled with golden sunlight rays, floating lotus petals, and warm spiritual atmosphere celebrating {name_en}, vertical 9:16, no text, no watermark",
        f"Divine radiant cosmic mandala halo behind graceful silhouette of {deity} surrounded by golden embers and peaceful twilight sky, vertical 9:16, no text, no watermark",
    ]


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
You are the creative writer and visual director for "SanatanVerse" (Instagram: {IG_HANDLE}), a premium Hindi+English devotional & mythological Reels page.
Create JSON content for an UPCOMING HINDU SPIRITUAL EVENT explainer reel (>= 32 seconds spoken Hindi narration).

Event: {event['name_en']} ({event['name_hi']})
Date: {event['date']} (days away: {event.get('days_away', 0)})
Deity: {event['deity']}

Return strictly valid JSON with keys:
- "title": catchy short title (English + Hindi)
- "headline_hi": short punchy Devanagari headline (<= 7 words)
- "subtitle_hi": crisp Devanagari subtitle (<= 12 words)
- "three_points_hi": array of EXACTLY 3 concise auspicious deeds/facts in Devanagari Hindi (each <= 10 words)
- "closing_cta_hi": warm devotional comment CTA in Hindi (<= 7 words)
- "voice_script_hi": natural warm conversational Hindi narration (90-115 words, ~34-42s spoken calmly, NO markdown, NO asterisks)
- "scene_prompts": array of EXACTLY 4 highly specific English image generation prompts matching EXACTLY what the narration says in each part (e.g. if mentioning Krishna-Arjuna Gita updesh, depict Krishna teaching Arjuna on golden chariot at Kurukshetra; if mentioning Tulsi diya, depict lighting diya by Tulsi; always end each prompt with "cinematic Hindu devotional art, vertical 9:16, no text, no watermark")
- "caption": bilingual Facebook/Instagram caption mentioning Follow {IG_HANDLE}
- "hashtags": array of 10-12 relevant hashtags starting with # (include #sanatanverse23)
- "recommended_song": one real popular calm devotional background track name
"""
    return call_gemini_json(prompt)


def enrich_devotional_with_gemini(theme: dict[str, Any]) -> dict[str, Any] | None:
    prompt = f"""
You are the creative director for "SanatanVerse" (Instagram: {IG_HANDLE}), a cinematic AI Hindu devotional & mythological Reels page.
Create JSON metadata for a visual/music-driven cinematic devotional reel (NO voiceover — viewer attaches trending devotional song on Instagram/Facebook).

Theme: {theme['title_en']} ({theme['title_hi']})
Deity: {theme['deity']}
Mood: {theme['song_mood']}

Return strictly valid JSON with keys:
- "title": evocative short title (English)
- "hook_hi": powerful short Devanagari title (2-4 words)
- "sublines_hi": array of 3 poetic devotional lines in Devanagari (each <= 7 words)
- "scene_prompts": array of EXACTLY 4 distinct epic cinematic English image generation prompts illustrating {theme['deity']} and the exact story/mood (e.g. Shiva Tandav, Hanuman flying with Sanjeevani, Krishna playing flute, Krishna teaching Arjuna — end each with "ultra detailed Hindu devotional art, vertical 9:16, no text, no watermark")
- "caption": cinematic bilingual Hindi + English caption mentioning Follow {IG_HANDLE}
- "hashtags": array of 10-12 relevant hashtags starting with # (include #sanatanverse23)
- "recommended_song": exact well-known devotional song/track ideal for Instagram/Facebook Reels audio
- "song_start_hint": 1 short tip on which part of the song to sync with the video
"""
    return call_gemini_json(prompt)


def build_reel_spec(slot: int, today: dt.date | None = None, force_mode: str = "auto") -> dict[str, Any]:
    now_ist = get_ist_now()
    now_utc = dt.datetime.now(dt.timezone.utc)
    expires_utc = now_utc + dt.timedelta(hours=RETENTION_HOURS)
    target_date = today or now_ist.date()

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
        if slot == 1 or force_mode == "event":
            event = find_active_event(target_date, used_event_ids)
        if force_mode == "event" and event is None:
            upcoming = get_upcoming_events(target_date, max_days=365)
            event = upcoming[0] if upcoming else None

    reel_id = f"{target_date.isoformat()}-slot{slot}-{hashlib.sha256(f'{now_ist.timestamp()}-{slot}'.encode()).hexdigest()[:6]}"

    if event is not None:
        ai = enrich_event_with_gemini(event)
        headline_hi = (ai or {}).get("headline_hi") or event["headline_hi"]
        subtitle_hi = (ai or {}).get("subtitle_hi") or event["subtitle_hi"]
        three_points = (ai or {}).get("three_points_hi") or event["three_points_hi"]
        closing_cta = (ai or {}).get("closing_cta_hi") or event["closing_cta_hi"]
        voice_script = (ai or {}).get("voice_script_hi") or event["voice_script_hi"]
        title = (ai or {}).get("title") or f"{event['name_en']} ({event['name_hi']})"
        recommended_song = (ai or {}).get("recommended_song") or event["recommended_song"]

        ai_scenes = (ai or {}).get("scene_prompts")
        if isinstance(ai_scenes, list) and len(ai_scenes) == 4:
            scene_prompts = [str(s) for s in ai_scenes]
        else:
            scene_prompts = event.get("scene_prompts") or default_event_scene_prompts(event)

        default_tags = [
            f"#{event['name_en'].split()[0].lower()}",
            "#sanatanverse23",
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
            f"Follow {IG_HANDLE} for daily Bhakti, Mythology & Sacred Wisdom 🙏"
        )
        caption = (ai or {}).get("caption") or default_caption

        return {
            "id": reel_id,
            "date": target_date.isoformat(),
            "slot": slot,
            "created_at_ist": now_ist.strftime("%Y-%m-%d %H:%M IST"),
            "created_at_utc": now_utc.isoformat(),
            "expires_at_utc": expires_utc.isoformat(),
            "ig_handle": IG_HANDLE,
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
            "scene_prompts": scene_prompts,
        }

    # Normal cinematic devotional visual reel
    theme = pick_devotional_theme(target_date, slot, used_theme_ids)
    ai = enrich_devotional_with_gemini(theme)

    hook_hi = (ai or {}).get("hook_hi") or theme["hook_hi"]
    sublines_hi = (ai or {}).get("sublines_hi") or theme["sublines_hi"]
    title = (ai or {}).get("title") or theme["title_en"]
    recommended_song = (ai or {}).get("recommended_song") or theme["recommended_song"]
    song_start_hint = (ai or {}).get("song_start_hint") or theme["song_start_hint"]
    hashtags = (ai or {}).get("hashtags") or theme["tags"]
    hashtags = [h if str(h).startswith("#") else f"#{h}" for h in hashtags][:14]

    ai_scenes = (ai or {}).get("scene_prompts")
    if isinstance(ai_scenes, list) and len(ai_scenes) == 4:
        scene_prompts = [str(s) for s in ai_scenes]
    else:
        scene_prompts = theme.get("scene_prompts") or default_event_scene_prompts(
            {"deity": theme["deity"], "name_en": theme["title_en"]}
        )

    default_caption = (
        f"{theme['caption_line_hi']}\n\n"
        f"{theme['caption_line_en']}\n\n"
        f"Comment: {theme['cta_comment']}\n"
        f"Follow {IG_HANDLE} for daily devotional visuals & Sanatan stories ✨"
    )
    caption = (ai or {}).get("caption") or default_caption

    return {
        "id": reel_id,
        "date": target_date.isoformat(),
        "slot": slot,
        "created_at_ist": now_ist.strftime("%Y-%m-%d %H:%M IST"),
        "created_at_utc": now_utc.isoformat(),
        "expires_at_utc": expires_utc.isoformat(),
        "ig_handle": IG_HANDLE,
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
        "scene_prompts": scene_prompts,
    }


if __name__ == "__main__":
    sample = build_reel_spec(slot=1)
    print(json.dumps(sample, ensure_ascii=False, indent=2))
