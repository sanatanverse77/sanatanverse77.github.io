"""Render 4 layered 1080x1920 vertical devotional scenes with flawless Devanagari Hindi typography."""

from __future__ import annotations

import base64
import html
import os
import urllib.parse
from pathlib import Path
from typing import Any

import requests
from playwright.sync_api import sync_playwright

PALETTES: dict[str, dict[str, str]] = {
    "shiva_emerald": {
        "bg1": "#040807",
        "bg2": "#08201b",
        "bg3": "#12342a",
        "gold": "#e8c46a",
        "gold_deep": "#a67c2e",
        "accent": "#3dd6b5",
        "glow": "rgba(232,196,106,0.34)",
        "glow2": "rgba(45,190,150,0.20)",
    },
    "crimson_cosmic": {
        "bg1": "#070407",
        "bg2": "#250b0e",
        "bg3": "#471417",
        "gold": "#f0c869",
        "gold_deep": "#b07d2c",
        "accent": "#ff6a4d",
        "glow": "rgba(240,200,105,0.35)",
        "glow2": "rgba(210,55,40,0.25)",
    },
    "warm_temple": {
        "bg1": "#0b0704",
        "bg2": "#24160a",
        "bg3": "#3d2310",
        "gold": "#f4ce73",
        "gold_deep": "#b88228",
        "accent": "#ffaa44",
        "glow": "rgba(244,206,115,0.38)",
        "glow2": "rgba(255,150,40,0.22)",
    },
    "solar_gold": {
        "bg1": "#090603",
        "bg2": "#261808",
        "bg3": "#4b2c0a",
        "gold": "#ffd977",
        "gold_deep": "#bc831c",
        "accent": "#ff9e2c",
        "glow": "rgba(255,217,119,0.40)",
        "glow2": "rgba(255,158,44,0.24)",
    },
    "royal_indigo": {
        "bg1": "#04060f",
        "bg2": "#0d1633",
        "bg3": "#1a2857",
        "gold": "#f0ca72",
        "gold_deep": "#a87e2d",
        "accent": "#6aa8ff",
        "glow": "rgba(240,202,114,0.34)",
        "glow2": "rgba(106,168,255,0.22)",
    },
}


def _try_fetch_ai_backdrop(prompt: str, out_path: Path) -> str | None:
    """
    Optionally fetch a vertical 9:16 mystical devotional backdrop via free Pollinations endpoint.
    Disabled cleanly if DISABLE_AI_IMAGES=true or network/rate-limit fails; falls back to SVG art.
    """
    if os.environ.get("DISABLE_AI_IMAGES", "false").lower() == "true":
        return None
    if os.environ.get("ENABLE_FREE_AI_IMAGES", "true").lower() != "true":
        return None
    try:
        encoded = urllib.parse.quote(prompt)
        url = f"https://image.pollinations.ai/prompt/{encoded}?width=768&height=1344&nologo=true&enhance=true"
        headers = {"User-Agent": "SanatanVerse-Studio/1.0"}
        token = os.environ.get("POLLINATIONS_TOKEN", "").strip()
        if token:
            headers["Authorization"] = f"Bearer {token}"
        resp = requests.get(url, headers=headers, timeout=28)
        if resp.status_code == 200 and resp.headers.get("Content-Type", "").startswith("image/") and len(resp.content) > 25000:
            out_path.write_bytes(resp.content)
            b64 = base64.b64encode(resp.content).decode("ascii")
            mime = resp.headers.get("Content-Type", "image/jpeg").split(";")[0]
            print(f"[visuals] Fetched AI backdrop ({len(resp.content)//1024} KB).")
            return f"data:{mime};base64,{b64}"
    except Exception as exc:
        print(f"[visuals] AI backdrop unavailable, using luxury sacred-geometry art ({exc}).")
    return None


def _svg_mandala(gold: str, glow: str) -> str:
    petals = []
    for i in range(16):
        ang = i * 22.5
        petals.append(
            f'<path d="M250,55 Q275,110 250,155 Q225,110 250,55 Z" '
            f'fill="none" stroke="{gold}" stroke-width="1.6" opacity="0.72" transform="rotate({ang} 250 250)"/>'
        )
    inner_petals = []
    for i in range(12):
        ang = i * 30
        inner_petals.append(
            f'<path d="M250,135 Q268,168 250,196 Q232,168 250,135 Z" '
            f'fill="{gold}" fill-opacity="0.10" stroke="{gold}" stroke-width="1.3" transform="rotate({ang} 250 250)"/>'
        )
    return f"""
    <svg viewBox="0 0 500 500" class="mandala" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <radialGradient id="mg" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stop-color="{gold}" stop-opacity="0.28"/>
          <stop offset="65%" stop-color="{gold}" stop-opacity="0.06"/>
          <stop offset="100%" stop-color="{gold}" stop-opacity="0"/>
        </radialGradient>
      </defs>
      <circle cx="250" cy="250" r="245" fill="url(#mg)"/>
      <circle cx="250" cy="250" r="228" fill="none" stroke="{gold}" stroke-width="1.8" opacity="0.6"/>
      <circle cx="250" cy="250" r="198" fill="none" stroke="{gold}" stroke-width="1" stroke-dasharray="6 8" opacity="0.55"/>
      {"".join(petals)}
      <circle cx="250" cy="250" r="150" fill="none" stroke="{gold}" stroke-width="1.5" opacity="0.65"/>
      {"".join(inner_petals)}
      <polygon points="250,115 367,318 133,318" fill="none" stroke="{gold}" stroke-width="2" opacity="0.8"/>
      <polygon points="250,385 367,182 133,182" fill="none" stroke="{gold}" stroke-width="2" opacity="0.8"/>
      <polygon points="250,145 342,302 158,302" fill="none" stroke="{gold}" stroke-width="1.3" opacity="0.65"/>
      <polygon points="250,355 342,198 158,198" fill="none" stroke="{gold}" stroke-width="1.3" opacity="0.65"/>
      <circle cx="250" cy="250" r="68" fill="none" stroke="{gold}" stroke-width="1.5" opacity="0.7"/>
      <circle cx="250" cy="250" r="8" fill="{gold}" opacity="0.95"/>
    </svg>
    """


def _svg_emblem(emblem: str, gold: str) -> str:
    if emblem in ("shiva", "trishul"):
        return f"""
        <svg viewBox="0 0 260 320" class="emblem" xmlns="http://www.w3.org/2000/svg">
          <defs>
            <linearGradient id="eg" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#fff2c2"/>
              <stop offset="50%" stop-color="{gold}"/>
              <stop offset="100%" stop-color="#9c6c1f"/>
            </linearGradient>
          </defs>
          <path d="M130 22 L140 62 L135 280 L125 280 L120 62 Z" fill="url(#eg)"/>
          <path d="M84 95 C64 135 84 176 130 176 C176 176 196 135 176 95 C172 132 154 156 130 156 C106 156 88 132 84 95 Z" fill="url(#eg)"/>
          <path d="M74 96 L84 62 L96 98 Z" fill="url(#eg)"/>
          <path d="M164 98 L176 62 L186 96 Z" fill="url(#eg)"/>
          <polygon points="106,192 154,192 130,218" fill="url(#eg)"/>
          <polygon points="106,244 154,244 130,218" fill="url(#eg)"/>
          <circle cx="130" cy="218" r="7" fill="#fff4d1"/>
          <path d="M76 285 Q130 265 184 285" fill="none" stroke="url(#eg)" stroke-width="5" stroke-linecap="round"/>
        </svg>
        """
    if emblem in ("krishna", "ram"):
        return f"""
        <svg viewBox="0 0 280 280" class="emblem" xmlns="http://www.w3.org/2000/svg">
          <defs>
            <linearGradient id="eg" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#fff1c1"/>
              <stop offset="100%" stop-color="{gold}"/>
            </linearGradient>
          </defs>
          <ellipse cx="140" cy="108" rx="48" ry="68" fill="none" stroke="url(#eg)" stroke-width="3.5" opacity="0.88"/>
          <ellipse cx="140" cy="108" rx="28" ry="42" fill="{gold}" fill-opacity="0.22" stroke="url(#eg)" stroke-width="2.5"/>
          <circle cx="140" cy="108" r="14" fill="url(#eg)"/>
          <rect x="44" y="198" width="192" height="14" rx="7" transform="rotate(-14 140 205)" fill="url(#eg)"/>
          <circle cx="105" cy="213" r="3" fill="#181208"/>
          <circle cx="128" cy="207" r="3" fill="#181208"/>
          <circle cx="151" cy="201" r="3" fill="#181208"/>
          <circle cx="174" cy="196" r="3" fill="#181208"/>
        </svg>
        """
    if emblem in ("surya",):
        rays = []
        for i in range(16):
            ang = i * 22.5
            rays.append(f'<polygon points="140,18 150,74 130,74" fill="{gold}" opacity="0.88" transform="rotate({ang} 140 140)"/>')
        return f"""
        <svg viewBox="0 0 280 280" class="emblem" xmlns="http://www.w3.org/2000/svg">
          {"".join(rays)}
          <circle cx="140" cy="140" r="64" fill="{gold}" fill-opacity="0.2" stroke="{gold}" stroke-width="4"/>
          <circle cx="140" cy="140" r="40" fill="{gold}"/>
        </svg>
        """
    # Default sacred Om + lotus glyph
    return f"""
    <div class="om-symbol">ॐ</div>
    """


def _svg_diya(gold: str) -> str:
    return f"""
    <svg viewBox="0 0 120 120" class="diya" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <radialGradient id="fg" cx="50%" cy="60%" r="50%">
          <stop offset="0%" stop-color="#fff9db"/>
          <stop offset="45%" stop-color="#ffb838"/>
          <stop offset="100%" stop-color="#ff6a00" stop-opacity="0"/>
        </radialGradient>
      </defs>
      <circle cx="60" cy="44" r="34" fill="url(#fg)"/>
      <path d="M60 18 C73 40 76 56 60 66 C44 56 47 40 60 18 Z" fill="#ffd970"/>
      <path d="M60 32 C67 45 68 55 60 62 C52 55 53 45 60 32 Z" fill="#fff7d6"/>
      <path d="M22 68 Q60 98 98 68 Q84 102 60 104 Q36 102 22 68 Z" fill="{gold}"/>
      <ellipse cx="60" cy="68" rx="38" ry="8" fill="#804b12" stroke="{gold}" stroke-width="2"/>
    </svg>
    """


def _build_embers_html() -> str:
    # Deterministic golden stardust particles
    dots = []
    coords = [
        (110, 240, 4), (940, 310, 3), (200, 520, 5), (860, 620, 4), (150, 980, 3),
        (910, 1060, 5), (260, 1380, 4), (810, 1460, 3), (540, 210, 4), (720, 430, 3),
        (360, 400, 3), (180, 740, 4), (880, 840, 3), (440, 1520, 4), (660, 1600, 3),
        (300, 1660, 5), (770, 1710, 4), (520, 1280, 3), (95, 1240, 4), (970, 1350, 3),
    ]
    for x, y, r in coords:
        dots.append(f'<span class="ember" style="left:{x}px;top:{y}px;width:{r*2}px;height:{r*2}px;"></span>')
    return "".join(dots)


def _scene_html(
    spec: dict[str, Any],
    scene_idx: int,
    backdrop_data_uri: str | None,
) -> str:
    pal = PALETTES.get(spec.get("palette", "warm_temple"), PALETTES["warm_temple"])
    gold = pal["gold"]
    is_event = spec.get("type") == "event_explainer"
    headline = html.escape(spec.get("headline_hi", "सनातन संस्कृति"))
    subtitle = html.escape(spec.get("subtitle_hi", ""))
    points = [html.escape(p) for p in spec.get("points_hi", [])]
    cta = html.escape(spec.get("closing_cta_hi", "कमेंट में लिखें — ॐ नमः शिवाय"))
    deity = html.escape(spec.get("deity", "SanatanVerse"))
    event_date = html.escape(spec.get("event_date") or "")
    badge_text = f"✨ {event_date} • विशेष ✨" if is_event and event_date else f"✦ {deity.upper()} ✦"

    backdrop_layer = (
        f'<div class="ai-bg" style="background-image:url(\'{backdrop_data_uri}\');"></div>'
        if backdrop_data_uri
        else ""
    )

    mandala = _svg_mandala(gold, pal["glow"])
    emblem = _svg_emblem(spec.get("emblem", "om"), gold)
    diya = _svg_diya(gold)

    if scene_idx == 0:
        center_html = f"""
          <div class="badge">{badge_text}</div>
          <div class="hero-stage">
            {mandala}
            <div class="emblem-wrap">{emblem}</div>
          </div>
          <h1 class="main-title">{headline}</h1>
          <p class="subtitle">{subtitle}</p>
        """
    elif scene_idx == 1:
        p1 = points[0] if len(points) > 0 else subtitle
        p2 = points[1] if len(points) > 1 else ""
        if is_event:
            cards = f"""
              <div class="point-card"><span class="num">१</span><span>{p1}</span></div>
              {f'<div class="point-card"><span class="num">२</span><span>{p2}</span></div>' if p2 else ''}
            """
            center_html = f"""
              <div class="badge">✨ आज के ३ महापुण्य कार्य ✨</div>
              <div class="mini-mandala">{mandala}</div>
              <h2 class="section-title">{headline}</h2>
              <div class="cards">{cards}</div>
            """
        else:
            center_html = f"""
              <div class="hero-stage hero-large">
                {mandala}
                <div class="emblem-wrap">{emblem}</div>
              </div>
              <h2 class="poetic-line">{p1}</h2>
              <p class="subtitle">{p2}</p>
            """
    elif scene_idx == 2:
        if is_event:
            items = "".join(
                f'<div class="point-card active"><span class="num">{["१","२","३"][i]}</span><span>{p}</span></div>'
                for i, p in enumerate(points[:3])
            )
            center_html = f"""
              <div class="badge">🙏 श्रद्धा • सेवा • साधना 🙏</div>
              <h2 class="section-title">{subtitle}</h2>
              <div class="cards">{items}</div>
            """
        else:
            p3 = points[2] if len(points) > 2 else subtitle
            center_html = f"""
              <div class="hero-stage">
                {mandala}
                <div class="om-symbol glow-lg">ॐ</div>
              </div>
              <h2 class="poetic-line">{p3}</h2>
              <p class="subtitle">{headline}</p>
            """
    else:
        center_html = f"""
          <div class="hero-stage hero-compact">
            {mandala}
            <div class="emblem-wrap">{emblem}</div>
          </div>
          <h2 class="main-title cta-title">{cta}</h2>
          <p class="subtitle follow-line">Daily Bhakti • Mythology • Sacred Wisdom</p>
          <div class="follow-pill">Follow @SanatanVerse</div>
        """

    return f"""<!DOCTYPE html>
<html lang="hi">
<head>
<meta charset="utf-8"/>
<link rel="preconnect" href="https://fonts.googleapis.com"/>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>
<link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700&family=Noto+Sans+Devanagari:wght@500;700;800&display=swap" rel="stylesheet"/>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1080px;
    height: 1920px;
    overflow: hidden;
    background: radial-gradient(circle at 50% 42%, {pal["bg3"]} 0%, {pal["bg2"]} 44%, {pal["bg1"]} 100%);
    font-family: 'Noto Sans Devanagari', 'Cinzel', sans-serif;
    color: #fdf6e3;
    position: relative;
  }}
  .ai-bg {{
    position: absolute;
    inset: 0;
    background-size: cover;
    background-position: center;
    opacity: 0.42;
    filter: saturate(1.15) contrast(1.08);
  }}
  .vignette {{
    position: absolute;
    inset: 0;
    background:
      radial-gradient(circle at 50% 40%, rgba(0,0,0,0.08) 0%, rgba(0,0,0,0.62) 72%, rgba(0,0,0,0.88) 100%),
      linear-gradient(180deg, rgba(0,0,0,0.65) 0%, rgba(0,0,0,0.12) 28%, rgba(0,0,0,0.22) 72%, rgba(0,0,0,0.82) 100%);
  }}
  .glow-orb {{
    position: absolute;
    width: 780px;
    height: 780px;
    left: 150px;
    top: 360px;
    border-radius: 50%;
    background: radial-gradient(circle, {pal["glow"]} 0%, {pal["glow2"]} 42%, transparent 72%);
    filter: blur(20px);
  }}
  .frame {{
    position: absolute;
    inset: 42px;
    border: 2px solid rgba(232,196,106,0.38);
    border-radius: 36px;
    box-shadow: inset 0 0 60px rgba(232,196,106,0.08);
  }}
  .frame-inner {{
    position: absolute;
    inset: 58px;
    border: 1px solid rgba(232,196,106,0.18);
    border-radius: 26px;
  }}
  .ember {{
    position: absolute;
    border-radius: 50%;
    background: {gold};
    box-shadow: 0 0 18px 4px {pal["glow"]};
    opacity: 0.72;
  }}
  .content {{
    position: relative;
    z-index: 4;
    width: 100%;
    height: 100%;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 130px 92px 210px;
    text-align: center;
    gap: 30px;
  }}
  .badge {{
    display: inline-block;
    padding: 16px 40px;
    border-radius: 999px;
    border: 1.8px solid {gold};
    background: rgba(12, 9, 4, 0.72);
    color: {gold};
    font-size: 32px;
    font-weight: 700;
    letter-spacing: 1px;
    box-shadow: 0 0 32px {pal["glow"]};
  }}
  .hero-stage {{
    position: relative;
    width: 560px;
    height: 560px;
    display: flex;
    align-items: center;
    justify-content: center;
  }}
  .hero-large {{
    width: 650px;
    height: 650px;
  }}
  .hero-compact {{
    width: 460px;
    height: 460px;
  }}
  .mandala {{
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    filter: drop-shadow(0 0 24px {pal["glow"]});
  }}
  .mini-mandala {{
    width: 240px;
    height: 240px;
    position: relative;
  }}
  .mini-mandala .mandala {{
    width: 240px;
    height: 240px;
  }}
  .emblem-wrap {{
    position: relative;
    z-index: 2;
    width: 240px;
    height: 260px;
    display: flex;
    align-items: center;
    justify-content: center;
    filter: drop-shadow(0 0 26px {pal["glow"]});
  }}
  .emblem {{
    width: 100%;
    height: 100%;
  }}
  .om-symbol {{
    font-size: 180px;
    line-height: 1;
    font-weight: 800;
    background: linear-gradient(180deg, #fff6d1 0%, {gold} 55%, {pal["gold_deep"]} 100%);
    -webkit-background-clip: text;
    color: transparent;
    filter: drop-shadow(0 0 28px {pal["glow"]});
  }}
  .glow-lg {{ font-size: 210px; }}
  .main-title {{
    font-size: 74px;
    line-height: 1.24;
    font-weight: 800;
    background: linear-gradient(180deg, #fff7d9 0%, {gold} 62%, {pal["gold_deep"]} 100%);
    -webkit-background-clip: text;
    color: transparent;
    filter: drop-shadow(0 6px 24px rgba(0,0,0,0.85));
    max-width: 900px;
  }}
  .cta-title {{ font-size: 66px; }}
  .section-title {{
    font-size: 54px;
    line-height: 1.3;
    font-weight: 800;
    color: {gold};
    text-shadow: 0 4px 20px rgba(0,0,0,0.9);
    max-width: 880px;
  }}
  .poetic-line {{
    font-size: 68px;
    line-height: 1.28;
    font-weight: 800;
    color: #fff3cf;
    text-shadow: 0 0 28px {pal["glow"]}, 0 6px 20px rgba(0,0,0,0.9);
  }}
  .subtitle {{
    font-size: 40px;
    line-height: 1.42;
    font-weight: 600;
    color: #f3e6c2;
    text-shadow: 0 4px 16px rgba(0,0,0,0.95);
    max-width: 860px;
  }}
  .cards {{
    width: 100%;
    display: flex;
    flex-direction: column;
    gap: 28px;
    margin-top: 12px;
  }}
  .point-card {{
    display: flex;
    align-items: center;
    gap: 28px;
    text-align: left;
    padding: 34px 38px;
    border-radius: 26px;
    background: rgba(12, 9, 6, 0.78);
    border: 2px solid rgba(232,196,106,0.52);
    box-shadow: 0 12px 36px rgba(0,0,0,0.55), inset 0 0 24px rgba(232,196,106,0.08);
    font-size: 40px;
    line-height: 1.36;
    font-weight: 700;
    color: #fff5d8;
  }}
  .point-card.active {{
    border-color: {gold};
    background: rgba(20, 14, 7, 0.84);
  }}
  .num {{
    flex: 0 0 76px;
    height: 76px;
    border-radius: 50%;
    background: linear-gradient(135deg, #fff1ba, {gold}, {pal["gold_deep"]});
    color: #1a1004;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 42px;
    font-weight: 800;
  }}
  .follow-line {{
    font-family: 'Cinzel', sans-serif;
    letter-spacing: 3px;
    font-size: 28px;
    color: #e6d5ab;
    text-transform: uppercase;
  }}
  .follow-pill {{
    margin-top: 10px;
    padding: 20px 54px;
    border-radius: 999px;
    background: linear-gradient(135deg, #fff2bf 0%, {gold} 55%, {pal["gold_deep"]} 100%);
    color: #1a1004;
    font-family: 'Cinzel', sans-serif;
    font-size: 38px;
    font-weight: 700;
    box-shadow: 0 0 38px {pal["glow"]};
  }}
  .diyas {{
    position: absolute;
    bottom: 130px;
    left: 110px;
    right: 110px;
    display: flex;
    justify-content: space-between;
    z-index: 3;
    opacity: 0.92;
  }}
  .diya {{
    width: 116px;
    height: 116px;
    filter: drop-shadow(0 0 22px rgba(255,170,50,0.65));
  }}
  .watermark {{
    position: absolute;
    bottom: 76px;
    left: 0;
    right: 0;
    text-align: center;
    z-index: 5;
    font-family: 'Cinzel', sans-serif;
    font-size: 28px;
    letter-spacing: 6px;
    color: rgba(244, 214, 138, 0.72);
    text-transform: uppercase;
  }}
</style>
</head>
<body>
  {backdrop_layer}
  <div class="vignette"></div>
  <div class="glow-orb"></div>
  <div class="frame"></div>
  <div class="frame-inner"></div>
  {_build_embers_html()}
  <div class="content">
    {center_html}
  </div>
  <div class="diyas">{diya}{diya}</div>
  <div class="watermark"><span style="font-family:sans-serif;letter-spacing:0;margin-right:3px;">@</span>SanatanVerse</div>
</body>
</html>
"""


def render_scene_images(spec: dict[str, Any], work_dir: Path) -> list[Path]:
    """Render 4 crisp 1080x1920 PNG frames via Playwright Chromium."""
    work_dir.mkdir(parents=True, exist_ok=True)
    ai_bg_path = work_dir / "ai_backdrop.jpg"
    backdrop_data_uri = _try_fetch_ai_backdrop(spec.get("ai_image_prompt", ""), ai_bg_path)

    scene_paths: list[Path] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        for idx in range(4):
            html_content = _scene_html(spec, idx, backdrop_data_uri)
            page.set_content(html_content, wait_until="networkidle")
            page.wait_for_timeout(350)
            out_png = work_dir / f"scene_{idx}.png"
            page.screenshot(path=str(out_png), full_page=False)
            scene_paths.append(out_png)
        browser.close()
    print(f"[visuals] Rendered {len(scene_paths)} layered 1080x1920 scenes.")
    return scene_paths
