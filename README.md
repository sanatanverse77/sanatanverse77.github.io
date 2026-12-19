# SanatanVerse Studio 🔱✨

Automated daily **Facebook & Instagram Reels** studio for **SanatanVerse** — powered by **GitHub Actions** (free `ubuntu-latest`), **FFmpeg**, **Playwright (Devanagari Hindi rendering)**, **studio-enhanced Hindi voiceover (`edge-tts` / optional ElevenLabs)**, and **Meta Graph API** draft staging.

## What It Does Daily
- Generates **2 vertical 1080×1920 Reels/day** (each **≥ 32 seconds**) at **09:00 AM IST** (`03:30 UTC`).
- **Priority 1 (Upcoming Spiritual Events):** Automatically checks `config/spiritual_events_2026_2027.json` (Ekadashi, Geeta Jayanti, Makar Sankranti, Maha Shivratri, Holi, Ram Navami, etc.) and creates an explainer Reel with **enhanced warm Hindi narration + studio EQ/compression/reverb + gentle tanpura drone**.
- **Priority 2 (Normal Devotional Visuals):** When no event is active, generates cinematic dark-obsidian & gold devotional Reels (Shiva Tandav, Sri Yantra, Krishna Bansuri, Maa Shakti, Hanuman, Ganga Aarti) with a **recommended trending Instagram/Facebook background song** to attach.
- Generates **Title, Bilingual Hindi + English Description/Caption, Hashtags, and Song Suggestion**.
- Uploads directly to **Facebook Page Drafts** (`published=false` → *Meta Business Suite → Content → Drafts*) when secrets are configured.
- Updates the live **SanatanVerse Studio Web Dashboard** (deployed free via GitHub Pages) with preview player, upcoming events calendar, and **one-click Copy buttons**.

## Setup GitHub Secrets
Go to **Settings → Secrets and variables → Actions** and add:

| Secret | Required? | Purpose |
|---|---|---|
| `FB_PAGE_ID` | For FB Drafts | Your Facebook Page ID |
| `FB_PAGE_ACCESS_TOKEN` | For FB Drafts | Long-lived Page Access Token (`pages_manage_posts`, `pages_read_engagement`) |
| `GEMINI_API_KEY` | Optional (free) | Generates fresh unique daily Hindi/English scripts & hashtags |
| `ELEVENLABS_API_KEY` | Optional | Upgrades Hindi voice from enhanced `edge-tts` to ElevenLabs Multilingual v2 |
| `ELEVENLABS_VOICE_ID` | Optional | Custom ElevenLabs voice ID |
| `POLLINATIONS_TOKEN` | Optional | Higher-limit AI backdrop image generation |

> **Important Note on Instagram Drafts:** Instagram's public Graph API does **not** expose a native UI Drafts endpoint inside Meta Business Suite, nor can it attach trending copyrighted Instagram songs automatically. Because of this, every Reel is staged cleanly on the **SanatanVerse Studio Web Dashboard** with preview video, recommended song name, and 1-click Copy buttons for Title, Description, Tags, and Song!

## GitHub Pages Web Dashboard
Enable **Settings → Pages → Source: GitHub Actions** (already configured in `.github/workflows/pages.yml`).
Your dashboard will be live at: `https://sanatanverse77.github.io/`

## Manual Run
Open **Actions → SanatanVerse Daily Reels Pipeline → Run workflow** to generate 1 or 2 Reels anytime (`auto`, `event`, or `devotional`).
