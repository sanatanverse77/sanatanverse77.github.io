"""Render 4 unique scene-matched 1080x1920 vertical devotional artworks with Devanagari typography."""

from __future__ import annotations

import base64
import html
import os
import time
import urllib.parse
from pathlib import Path
from typing import Any

import requests
from playwright.sync_api import sync_playwright

PALETTES: dict[str, dict[str, str]] = {
    "shiva_emerald": {
        "bg1": "#040807", "bg2": "#08201b", "bg3": "#12342a",
        "gold": "#e8c46a", "gold_deep": "#a67c2e",
        "glow": "rgba(232,196,106,0.34)", "glow2": "rgba(45,190,150,0.20)",
    },
    "crimson_cosmic": {
        "bg1": "#070407", "bg2": "#250b0e", "bg3": "#471417",
        "gold": "#f0c869", "gold_deep": "#b07d2c",
        "glow": "rgba(240,200,105,0.35)", "glow2": "rgba(210,55,40,0.25)",
    },
    "warm_temple": {
        "bg1": "#0b0704", "bg2": "#24160a", "bg3": "#3d2310",
        "gold": "#f4ce73", "gold_deep": "#b88228",
        "glow": "rgba(244,206,115,0.38)", "glow2": "rgba(255,150,40,0.22)",
    },
    "solar_gold": {
        "bg1": "#090603", "bg2": "#261808", "bg3": "#4b2c0a",
        "gold": "#ffd977", "gold_deep": "#bc831c",
        "glow": "rgba(255,217,119,0.40)", "glow2": "rgba(255,158,44,0.24)",
    },
    "royal_indigo": {
        "bg1": "#04060f", "bg2": "#0d1633", "bg3": "#1a2857",
        "gold": "#f0ca72", "gold_deep": "#a87e2d",
        "glow": "rgba(240,202,114,0.34)", "glow2": "rgba(106,168,255,0.22)",
    },
}


def _to_data_uri(content: bytes, mime: str = "image/jpeg") -> str:
    b64 = base64.b64encode(content).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _fetch_cloudflare_flux(prompt: str, out_path: Path, seed: int = 42) -> str | None:
    acc_id = os.environ.get("CF_ACCOUNT_ID", "").strip()
    token = os.environ.get("CF_API_TOKEN", "").strip()
    if not acc_id or not token:
        return None
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    # Primary: FLUX.1-schnell (fast, ultra-sharp vertical 9:16)
    flux_url = f"https://api.cloudflare.com/client/v4/accounts/{acc_id}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    try:
        resp = requests.post(
            flux_url,
            headers=headers,
            json={"prompt": prompt, "steps": 4, "width": 768, "height": 1344, "seed": seed},
            timeout=55,
        )
        if resp.status_code == 200:
            ct = resp.headers.get("Content-Type", "")
            if ct.startswith("image/"):
                out_path.write_bytes(resp.content)
                print(f"[visuals] CF FLUX image OK ({len(resp.content)//1024} KB)")
                return _to_data_uri(resp.content, ct.split(";")[0])
            data = resp.json()
            img_b64 = data.get("result", {}).get("image")
            if img_b64:
                raw = base64.b64decode(img_b64)
                out_path.write_bytes(raw)
                print(f"[visuals] CF FLUX image OK ({len(raw)//1024} KB)")
                return f"data:image/jpeg;base64,{img_b64}"
            print(f"[visuals] CF FLUX 200 but missing image: {resp.text[:220]}")
        else:
            print(f"[visuals] CF FLUX HTTP {resp.status_code}: {resp.text[:240]}")
    except Exception as exc:
        print(f"[visuals] Cloudflare FLUX exception: {exc}")

    # Secondary fallback on same free Cloudflare account: SDXL
    sdxl_url = f"https://api.cloudflare.com/client/v4/accounts/{acc_id}/ai/run/@cf/stabilityai/stable-diffusion-xl-base-1.0"
    try:
        resp = requests.post(
            sdxl_url,
            headers=headers,
            json={"prompt": prompt, "width": 768, "height": 1344},
            timeout=60,
        )
        if resp.status_code == 200 and resp.headers.get("Content-Type", "").startswith("image/") and len(resp.content) > 20000:
            out_path.write_bytes(resp.content)
            mime = resp.headers.get("Content-Type", "image/png").split(";")[0]
            print(f"[visuals] CF SDXL image OK ({len(resp.content)//1024} KB)")
            return _to_data_uri(resp.content, mime)
        print(f"[visuals] CF SDXL HTTP {resp.status_code}: {resp.text[:200]}")
    except Exception as exc:
        print(f"[visuals] Cloudflare SDXL exception: {exc}")
    return None


def _fetch_huggingface_image(prompt: str, out_path: Path) -> str | None:
    hf_token = os.environ.get("HF_TOKEN", "").strip()
    if not hf_token:
        return None
    url = "https://api-inference.huggingface.co/models/black-forest-labs/FLUX.1-schnell"
    try:
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {hf_token}"},
            json={"inputs": prompt, "parameters": {"width": 720, "height": 1280}},
            timeout=50,
        )
        if resp.status_code == 200 and resp.headers.get("Content-Type", "").startswith("image/") and len(resp.content) > 20000:
            out_path.write_bytes(resp.content)
            mime = resp.headers.get("Content-Type", "image/jpeg").split(";")[0]
            print(f"[visuals] HF FLUX image OK ({len(resp.content)//1024} KB)")
            return _to_data_uri(resp.content, mime)
    except Exception as exc:
        print(f"[visuals] HuggingFace FLUX failed: {exc}")
    return None


def _fetch_pollinations_image(prompt: str, seed: int, out_path: Path) -> str | None:
    encoded = urllib.parse.quote(prompt)
    headers = {"User-Agent": "SanatanVerse-Studio/2.0"}
    token = os.environ.get("POLLINATIONS_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"

    urls = [
        f"https://image.pollinations.ai/prompt/{encoded}?width=768&height=1344&model=flux&nologo=true&seed={seed}&enhance=true",
        f"https://image.pollinations.ai/prompt/{encoded}?width=768&height=1344&nologo=true&seed={seed + 17}",
    ]
    for attempt, url in enumerate(urls, start=1):
        try:
            resp = requests.get(url, headers=headers, timeout=38)
            ct = resp.headers.get("Content-Type", "")
            if resp.status_code == 200 and ct.startswith("image/") and len(resp.content) > 22000:
                out_path.write_bytes(resp.content)
                mime = ct.split(";")[0]
                print(f"[visuals] Pollinations scene image OK (attempt {attempt}, {len(resp.content)//1024} KB)")
                return _to_data_uri(resp.content, mime)
            print(f"[visuals] Pollinations attempt {attempt}: status={resp.status_code}, ct={ct}, bytes={len(resp.content)}")
        except Exception as exc:
            print(f"[visuals] Pollinations attempt {attempt} failed: {exc}")
        time.sleep(1.5)
    return None


def _fetch_scene_artwork(prompt: str, seed: int, out_path: Path) -> str | None:
    if os.environ.get("DISABLE_AI_IMAGES", "false").lower() == "true":
        return None
    if os.environ.get("ENABLE_FREE_AI_IMAGES", "true").lower() != "true":
        return None
    # Try best free providers in order
    return (
        _fetch_cloudflare_flux(prompt, out_path, seed=seed)
        or _fetch_huggingface_image(prompt, out_path)
        or _fetch_pollinations_image(prompt, seed, out_path)
    )


def _svg_mandala(gold: str) -> str:
    petals = [
        f'<path d="M250,55 Q275,110 250,155 Q225,110 250,55 Z" fill="none" stroke="{gold}" stroke-width="1.6" opacity="0.72" transform="rotate({i*22.5} 250 250)"/>'
        for i in range(16)
    ]
    return f"""
    <svg viewBox="0 0 500 500" class="mandala" xmlns="http://www.w3.org/2000/svg">
      <circle cx="250" cy="250" r="228" fill="none" stroke="{gold}" stroke-width="1.8" opacity="0.6"/>
      {"".join(petals)}
      <polygon points="250,115 367,318 133,318" fill="none" stroke="{gold}" stroke-width="2" opacity="0.8"/>
      <polygon points="250,385 367,182 133,182" fill="none" stroke="{gold}" stroke-width="2" opacity="0.8"/>
      <circle cx="250" cy="250" r="68" fill="none" stroke="{gold}" stroke-width="1.5" opacity="0.7"/>
    </svg>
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


def _scene_html(spec: dict[str, Any], scene_idx: int, artwork_data_uri: str | None) -> str:
    pal = PALETTES.get(spec.get("palette", "warm_temple"), PALETTES["warm_temple"])
    gold = pal["gold"]
    is_event = spec.get("type") == "event_explainer"
    headline = html.escape(spec.get("headline_hi", "सनातन संस्कृति"))
    subtitle = html.escape(spec.get("subtitle_hi", ""))
    points = [html.escape(p) for p in spec.get("points_hi", [])]
    cta = html.escape(spec.get("closing_cta_hi", "कमेंट में लिखें — ॐ नमः शिवाय"))
    deity = html.escape(spec.get("deity", "SanatanVerse"))
    ig_handle = html.escape(spec.get("ig_handle", "@sanatanverse23")).lstrip("@")
    event_date = html.escape(spec.get("event_date") or "")
    badge_text = f"✨ {event_date} • विशेष ✨" if is_event and event_date else f"✦ {deity.upper()} ✦"

    has_art = bool(artwork_data_uri)
    diya = _svg_diya(gold)
    mandala = _svg_mandala(gold)

    # Full-bleed artwork layout keeps the divine subject (Krishna-Arjuna / Hanuman / Shiva)
    # 100% visible in the middle of the frame, with crisp bottom/top glass overlays!
    if has_art:
        if scene_idx == 0:
            overlay_html = f"""
              <div class="top-band"><div class="badge">{badge_text}</div></div>
              <div class="bottom-band">
                <h1 class="main-title">{headline}</h1>
                <p class="subtitle">{subtitle}</p>
              </div>
            """
        elif scene_idx in (1, 2):
            idx_pt = scene_idx - 1
            pt_text = points[idx_pt] if idx_pt < len(points) else (points[-1] if points else subtitle)
            num_hi = ["१", "२", "३"][idx_pt]
            if is_event:
                overlay_html = f"""
                  <div class="top-band"><div class="badge">✨ आज के ३ महापुण्य कार्य ✨</div></div>
                  <div class="bottom-band">
                    <div class="point-pill"><span class="num">{num_hi}</span><span>{pt_text}</span></div>
                  </div>
                """
            else:
                overlay_html = f"""
                  <div class="top-band"><div class="badge">{badge_text}</div></div>
                  <div class="bottom-band">
                    <h2 class="poetic-line">{pt_text}</h2>
                  </div>
                """
        else:
            p3 = points[2] if len(points) > 2 else ""
            overlay_html = f"""
              <div class="top-band">{f'<div class="badge">३. {p3}</div>' if (is_event and p3) else f'<div class="badge">{badge_text}</div>'}</div>
              <div class="bottom-band">
                <h2 class="main-title cta-title">{cta}</h2>
                <div class="follow-pill">Follow @{ig_handle}</div>
              </div>
            """
        bg_layer = f'<div class="art-full" style="background-image:url(\'{artwork_data_uri}\');"></div>'
        vignette_cls = "vignette-art"
    else:
        # Clean luxury sacred-geometry fallback when network AI image providers are unreachable
        bg_layer = ""
        vignette_cls = "vignette-fallback"
        if scene_idx == 0:
            body_inner = f"""
              <div class="badge">{badge_text}</div>
              <div class="hero-stage">{mandala}<div class="om-symbol">ॐ</div></div>
              <h1 class="main-title">{headline}</h1>
              <p class="subtitle">{subtitle}</p>
            """
        elif scene_idx in (1, 2):
            pt = points[scene_idx - 1] if (scene_idx - 1) < len(points) else subtitle
            num_hi = ["१", "२", "३"][scene_idx - 1]
            body_inner = f"""
              <div class="badge">{badge_text}</div>
              <div class="hero-stage hero-sm">{mandala}<div class="om-symbol sm">ॐ</div></div>
              <div class="point-pill"><span class="num">{num_hi}</span><span>{pt}</span></div>
            """
        else:
            body_inner = f"""
              <div class="hero-stage hero-sm">{mandala}<div class="om-symbol sm">ॐ</div></div>
              <h2 class="main-title cta-title">{cta}</h2>
              <div class="follow-pill">Follow @{ig_handle}</div>
            """
        overlay_html = f'<div class="fallback-center">{body_inner}</div>'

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
  .art-full {{
    position: absolute;
    inset: 0;
    background-size: cover;
    background-position: center;
    filter: contrast(1.06) saturate(1.12);
  }}
  .vignette-art {{
    position: absolute;
    inset: 0;
    background:
      linear-gradient(180deg, rgba(4,4,6,0.68) 0%, rgba(4,4,6,0.08) 22%, rgba(4,4,6,0.05) 56%, rgba(4,4,6,0.82) 82%, rgba(4,4,6,0.95) 100%),
      radial-gradient(circle at 50% 42%, transparent 48%, rgba(0,0,0,0.48) 100%);
  }}
  .vignette-fallback {{
    position: absolute;
    inset: 0;
    background: radial-gradient(circle at 50% 40%, {pal["glow"]} 0%, rgba(0,0,0,0.22) 48%, rgba(0,0,0,0.85) 100%);
  }}
  .frame {{
    position: absolute;
    inset: 34px;
    border: 2px solid rgba(244,206,115,0.48);
    border-radius: 34px;
    box-shadow: inset 0 0 40px rgba(244,206,115,0.08);
    z-index: 3;
    pointer-events: none;
  }}
  .top-band {{
    position: absolute;
    top: 96px;
    left: 64px;
    right: 64px;
    z-index: 5;
    display: flex;
    justify-content: center;
    text-align: center;
  }}
  .bottom-band {{
    position: absolute;
    bottom: 210px;
    left: 68px;
    right: 68px;
    z-index: 5;
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    gap: 20px;
  }}
  .fallback-center {{
    position: relative;
    z-index: 5;
    width: 100%;
    height: 100%;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 120px 80px 210px;
    text-align: center;
    gap: 28px;
  }}
  .badge {{
    display: inline-block;
    padding: 14px 36px;
    border-radius: 999px;
    border: 2px solid {gold};
    background: rgba(10, 7, 4, 0.72);
    backdrop-filter: blur(8px);
    color: {gold};
    font-size: 30px;
    font-weight: 700;
    box-shadow: 0 0 28px rgba(0,0,0,0.55);
  }}
  .hero-stage {{ position: relative; width: 520px; height: 520px; display: flex; align-items: center; justify-content: center; }}
  .hero-sm {{ width: 380px; height: 380px; }}
  .mandala {{ position: absolute; inset: 0; width: 100%; height: 100%; }}
  .om-symbol {{
    font-size: 165px;
    font-weight: 800;
    background: linear-gradient(180deg, #fff7d9 0%, {gold} 58%, {pal["gold_deep"]} 100%);
    -webkit-background-clip: text;
    color: transparent;
  }}
  .om-symbol.sm {{ font-size: 125px; }}
  .main-title {{
    font-size: 70px;
    line-height: 1.24;
    font-weight: 800;
    background: linear-gradient(180deg, #fff9e3 0%, {gold} 65%, {pal["gold_deep"]} 100%);
    -webkit-background-clip: text;
    color: transparent;
    filter: drop-shadow(0 5px 18px rgba(0,0,0,0.95));
  }}
  .cta-title {{ font-size: 62px; }}
  .poetic-line {{
    font-size: 62px;
    line-height: 1.28;
    font-weight: 800;
    color: #fff6d9;
    text-shadow: 0 6px 24px rgba(0,0,0,0.95), 0 0 22px {pal["glow"]};
  }}
  .subtitle {{
    font-size: 38px;
    line-height: 1.38;
    font-weight: 600;
    color: #f8ecd0;
    text-shadow: 0 4px 16px rgba(0,0,0,0.95);
    max-width: 880px;
  }}
  .point-pill {{
    display: flex;
    align-items: center;
    gap: 26px;
    text-align: left;
    width: 100%;
    padding: 30px 34px;
    border-radius: 26px;
    background: rgba(12, 8, 5, 0.80);
    backdrop-filter: blur(10px);
    border: 2px solid {gold};
    box-shadow: 0 14px 36px rgba(0,0,0,0.65);
    font-size: 40px;
    line-height: 1.35;
    font-weight: 700;
    color: #fff6df;
  }}
  .num {{
    flex: 0 0 74px;
    height: 74px;
    border-radius: 50%;
    background: linear-gradient(135deg, #fff1ba, {gold}, {pal["gold_deep"]});
    color: #1a1004;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 40px;
    font-weight: 800;
  }}
  .follow-pill {{
    padding: 18px 48px;
    border-radius: 999px;
    background: linear-gradient(135deg, #fff2bf 0%, {gold} 55%, {pal["gold_deep"]} 100%);
    color: #1a1004;
    font-family: 'Cinzel', sans-serif;
    font-size: 34px;
    font-weight: 700;
    box-shadow: 0 0 34px rgba(0,0,0,0.6);
  }}
  .diyas {{
    position: absolute;
    bottom: 102px;
    left: 88px;
    right: 88px;
    display: flex;
    justify-content: space-between;
    z-index: 4;
    opacity: 0.94;
  }}
  .diya {{ width: 96px; height: 96px; filter: drop-shadow(0 0 18px rgba(255,170,50,0.7)); }}
  .watermark {{
    position: absolute;
    bottom: 64px;
    left: 0;
    right: 0;
    text-align: center;
    z-index: 6;
    font-family: 'Cinzel', sans-serif;
    font-size: 26px;
    letter-spacing: 5px;
    color: rgba(248, 224, 152, 0.85);
    text-shadow: 0 2px 10px rgba(0,0,0,0.9);
    text-transform: uppercase;
  }}
</style>
</head>
<body>
  {bg_layer}
  <div class="{vignette_cls}"></div>
  <div class="frame"></div>
  {overlay_html}
  <div class="diyas">{diya}{diya}</div>
  <div class="watermark"><span style="font-family:sans-serif;letter-spacing:0;margin-right:3px;">@</span>{ig_handle}</div>
</body>
</html>
"""


def render_scene_images(spec: dict[str, Any], work_dir: Path) -> list[Path]:
    """Fetch 4 unique story-matched AI artworks and compose crisp 1080x1920 frames."""
    work_dir.mkdir(parents=True, exist_ok=True)
    prompts = spec.get("scene_prompts") or []
    if len(prompts) < 4:
        base_prompt = f"Cinematic Hindu devotional art of {spec.get('deity', 'Lord Shiva')}, golden cosmic light, vertical 9:16, no text, no watermark"
        prompts = (prompts + [base_prompt] * 4)[:4]

    base_seed = abs(hash(spec.get("id", "sv"))) % 100000
    artworks: list[str | None] = []
    for idx in range(4):
        art_path = work_dir / f"ai_scene_{idx}.jpg"
        print(f"[visuals] Generating scene {idx+1}/4 art: {prompts[idx][:72]}...")
        artworks.append(_fetch_scene_artwork(prompts[idx], base_seed + idx * 31, art_path))

    ai_ok = sum(1 for a in artworks if a)
    print(f"[visuals] Scene-matched AI artwork ready: {ai_ok}/4 scenes.")

    scene_paths: list[Path] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        for idx in range(4):
            html_content = _scene_html(spec, idx, artworks[idx])
            page.set_content(html_content, wait_until="networkidle")
            page.wait_for_timeout(350)
            out_png = work_dir / f"scene_{idx}.png"
            page.screenshot(path=str(out_png), full_page=False)
            scene_paths.append(out_png)
        browser.close()
    print(f"[visuals] Rendered {len(scene_paths)} layered 1080x1920 scenes.")
    return scene_paths
