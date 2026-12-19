"""Generate warm studio-enhanced Hindi voiceover OR ambient tanpura pad for devotional reels."""

from __future__ import annotations

import asyncio
import os
import subprocess
from pathlib import Path

import requests


def _probe_duration(audio_path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return float(out)


def _generate_elevenlabs(text: str, out_mp3: Path) -> bool:
    api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not api_key:
        return False
    # Default warm multilingual voice; customizable via ELEVENLABS_VOICE_ID secret
    voice_id = os.environ.get("ELEVENLABS_VOICE_ID", "pNInz6obpgDQGcFmaJgB").strip()
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {
        "xi-api-key": api_key,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    payload = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {
            "stability": 0.58,
            "similarity_boost": 0.78,
            "style": 0.35,
            "use_speaker_boost": True,
        },
    }
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        out_mp3.write_bytes(resp.content)
        print("[voice] Generated natural Hindi voice via ElevenLabs.")
        return True
    except Exception as exc:
        print(f"[voice] ElevenLabs failed, falling back to enhanced edge-tts ({exc})")
        return False


async def _edge_tts_save(text: str, out_mp3: Path, voice: str, rate: str, pitch: str) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    await communicate.save(str(out_mp3))


def _create_ambient_drone(out_wav: Path, duration_sec: float, volume: float = 0.085) -> None:
    """Synthesize a warm copyright-free tanpura-like harmonic pad (Sa-Pa-Sa) using pure FFmpeg."""
    # Root note C# / D3-ish (~138.6 Hz Sa, 207.7 Hz Pa, 277.2 Hz upper Sa) for calm devotional warmth
    filter_expr = (
        f"aevalsrc=exprs='0.45*sin(2*PI*138.59*t)+0.28*sin(2*PI*207.65*t)"
        f"+0.18*sin(2*PI*277.18*t)+0.09*sin(2*PI*415.30*t)*(0.6+0.4*sin(2*PI*0.18*t))':s=44100:d={duration_sec:.2f},"
        "lowpass=f=900,highpass=f=65,"
        "tremolo=f=0.22:d=0.35,"
        "aecho=0.8:0.88:120:0.35,"
        f"afade=t=in:st=0:d=2.0,afade=t=out:st={max(0.5, duration_sec - 2.5):.2f}:d=2.5,"
        f"volume={volume}"
    )
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", filter_expr,
        "-ac", "2", "-ar", "44100",
        str(out_wav),
    ]
    subprocess.run(cmd, check=True)


def _master_hindi_voice(raw_mp3: Path, drone_wav: Path, final_m4a: Path, target_duration: float) -> float:
    """Apply studio mastering chain so edge-tts Hindi narration sounds warm, rich, and cinematic."""
    # 1. Clean low rumble, warm chest resonance (~180Hz), gentle presence clarity (~3.2kHz), tame harsh highs
    # 2. Smooth vocal compression + subtle temple room echo + gentle fade-in/out pad
    # 3. Mix softly with copyright-free tanpura drone bed underneath
    # 4. Loudness normalize to -14 LUFS (Reels/Shorts sweet spot)
    voice_filter = (
        "[0:a]"
        "aresample=44100,"
        "aformat=sample_fmts=fltp:channel_layouts=stereo,"
        "highpass=f=75,"
        "equalizer=f=185:t=q:w=1.2:g=3.2,"
        "equalizer=f=3200:t=q:w=1.5:g=2.4,"
        "equalizer=f=7200:t=q:w=2.0:g=-2.5,"
        "lowpass=f=12500,"
        "acompressor=threshold=-20dB:ratio=2.8:attack=12:release=140:makeup=2.5,"
        "aecho=0.8:0.85:55:0.14,"
        "adelay=900|900,"
        f"apad=whole_dur={target_duration:.2f}"
        "[vox];"
        f"[1:a]atrim=duration={target_duration:.2f},aresample=44100[bed];"
        "[vox][bed]amix=inputs=2:duration=longest:dropout_transition=2,"
        "loudnorm=I=-14:TP=-1.5:LRA=9"
        "[out]"
    )
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(raw_mp3),
        "-i", str(drone_wav),
        "-filter_complex", voice_filter,
        "-map", "[out]",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
        "-t", f"{target_duration:.2f}",
        str(final_m4a),
    ]
    subprocess.run(cmd, check=True)
    return _probe_duration(final_m4a)


def generate_audio_track(spec: dict, work_dir: Path) -> tuple[Path, float, str]:
    """
    Returns (audio_path, duration_seconds, voice_engine_used).
    Guarantees duration >= spec['min_duration_sec'] (default 32s).
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    min_dur = float(spec.get("min_duration_sec", 32))
    final_audio = work_dir / "master_audio.m4a"
    drone_wav = work_dir / "tanpura_drone.wav"

    if not spec.get("needs_voice") or not spec.get("voice_script_hi", "").strip():
        # Normal devotional visual reel: subtle ambient bed so video draft has sound;
        # user attaches recommended trending Instagram/FB song when publishing.
        target_dur = max(min_dur, 32.0)
        _create_ambient_drone(drone_wav, duration_sec=target_dur, volume=0.14)
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(drone_wav),
            "-af", "loudnorm=I=-19:TP=-2.0:LRA=7",
            "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
            "-t", f"{target_dur:.2f}",
            str(final_audio),
        ]
        subprocess.run(cmd, check=True)
        return final_audio, target_dur, "ambient_tanpura_pad (add recommended trending song)"

    script_text = spec["voice_script_hi"].strip()
    raw_mp3 = work_dir / "raw_voice.mp3"
    engine_used = "elevenlabs_multilingual_v2"

    if not _generate_elevenlabs(script_text, raw_mp3):
        # Warm natural Hindi storyteller voice (MadhurNeural male by default; SwaraNeural optional)
        voice_name = os.environ.get("HINDI_TTS_VOICE", "hi-IN-MadhurNeural").strip() or "hi-IN-MadhurNeural"
        # Slightly calmer, deeper storytelling tone removes robotic rush
        rate = os.environ.get("HINDI_TTS_RATE", "-7%").strip() or "-7%"
        pitch = os.environ.get("HINDI_TTS_PITCH", "-2Hz").strip() or "-2Hz"
        asyncio.run(_edge_tts_save(script_text, raw_mp3, voice_name, rate, pitch))
        engine_used = f"edge_tts_studio_enhanced ({voice_name})"
        print(f"[voice] Generated Hindi narration via {engine_used}.")

    voice_dur = _probe_duration(raw_mp3)
    target_dur = max(min_dur, voice_dur + 2.6)  # 0.9s intro breath + 1.7s serene outro tail
    _create_ambient_drone(drone_wav, duration_sec=target_dur, volume=0.075)
    final_dur = _master_hindi_voice(raw_mp3, drone_wav, final_audio, target_dur)
    return final_audio, final_dur, engine_used
