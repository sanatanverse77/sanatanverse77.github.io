"""Assemble 4 layered story-matched scenes with cinematic multi-direction camera animation (>=30s MP4)."""

from __future__ import annotations

import subprocess
from pathlib import Path


def _scene_durations(total_duration: float, n_scenes: int = 4, xfade: float = 1.0) -> list[float]:
    raw_total = total_duration + (n_scenes - 1) * xfade
    per_scene = raw_total / n_scenes
    return [per_scene] * n_scenes


def render_reel_mp4(
    scene_paths: list[Path],
    audio_path: Path,
    audio_duration: float,
    output_mp4: Path,
    thumbnail_jpg: Path,
) -> float:
    """
    Create dynamic animated vertical 1080x1920 MP4 Reel:
    - 4 distinct camera motions (zoom-in, slow tilt-up, zoom-out reveal, gentle lateral pan)
    - Smooth cinematic crossfades (fade / dissolve)
    - Always produces duration >= 32 seconds (meets >= 30s requirement).
    """
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    thumbnail_jpg.parent.mkdir(parents=True, exist_ok=True)

    target_dur = max(32.0, audio_duration)
    n = len(scene_paths)
    xfade = 1.0
    durs = _scene_durations(target_dur, n_scenes=n, xfade=xfade)
    fps = 30

    inputs: list[str] = []
    filter_parts: list[str] = []

    for i, sp in enumerate(scene_paths):
        inputs += ["-loop", "1", "-t", f"{durs[i]:.2f}", "-i", str(sp)]
        frames = max(30, int(round(durs[i] * fps)))
        mode = i % 4
        if mode == 0:
            # Slow dramatic push-in toward deity / focal point
            z_expr = "min(zoom+0.00075,1.15)"
            x_expr = "iw/2-(iw/zoom/2)"
            y_expr = "ih*0.44-(ih/zoom*0.44)"
        elif mode == 1:
            # Smooth vertical tilt-up reveal
            z_expr = "1.12"
            x_expr = "iw/2-(iw/zoom/2)"
            y_expr = f"(ih-ih/zoom)*(1-on/{frames})"
        elif mode == 2:
            # Majestic pull-back zoom-out reveal
            z_expr = "if(lte(zoom,1.0),1.14,max(1.0,zoom-0.00068))"
            x_expr = "iw/2-(iw/zoom/2)"
            y_expr = "ih/2-(ih/zoom/2)"
        else:
            # Gentle cinematic horizontal drift
            z_expr = "1.11"
            x_expr = f"(iw-iw/zoom)*(on/{frames})"
            y_expr = "ih/2-(ih/zoom/2)"

        filter_parts.append(
            f"[{i}:v]scale=1240:2204:force_original_aspect_ratio=increase,"
            f"crop=1240:2204,"
            f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s=1080x1920:fps={fps},"
            f"format=yuv420p,setsar=1[v{i}]"
        )

    transitions = ["fade", "dissolve", "smoothleft"]
    current = "[v0]"
    offset = durs[0] - xfade
    for i in range(1, n):
        nxt = f"[xf{i}]"
        tr = transitions[(i - 1) % len(transitions)]
        filter_parts.append(
            f"{current}[v{i}]xfade=transition={tr}:duration={xfade:.2f}:offset={offset:.2f}{nxt}"
        )
        current = nxt
        offset += durs[i] - xfade

    # Opening fade-in, serene fade-out, delicate golden progress bar along bottom edge
    filter_parts.append(
        f"{current}fade=t=in:st=0:d=0.6,"
        f"fade=t=out:st={max(1.0, target_dur - 1.0):.2f}:d=1.0,"
        f"drawbox=x=0:y=1910:w='min(1080,1080*t/{target_dur:.2f})':h=10:color=#f4ce73@0.88:t=fill"
        f"[vout]"
    )

    inputs += ["-i", str(audio_path)]
    audio_idx = n

    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        *inputs,
        "-filter_complex", ";".join(filter_parts),
        "-map", "[vout]",
        "-map", f"{audio_idx}:a",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        "-t", f"{target_dur:.2f}",
        str(output_mp4),
    ]
    subprocess.run(cmd, check=True)

    thumb_cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-ss", "1.2", "-i", str(output_mp4),
        "-vframes", "1", "-q:v", "3",
        "-vf", "scale=540:960",
        str(thumbnail_jpg),
    ]
    subprocess.run(thumb_cmd, check=True)

    size_mb = output_mp4.stat().st_size / (1024 * 1024)
    print(f"[render] Rendered {output_mp4.name} ({target_dur:.1f}s, {size_mb:.2f} MB)")
    return target_dur
