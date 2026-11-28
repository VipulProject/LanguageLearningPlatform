"""Build original local lesson media with Windows speech and, when present, FFmpeg."""

from __future__ import annotations

import os
import shutil
import subprocess
import wave
from pathlib import Path

from app.seed.catalog import iter_lessons

LEADING_SECONDS = 0.35
GAP_SECONDS = 0.6
TRAILING_SECONDS = 0.45


class MediaGenerationError(RuntimeError):
    pass


def _ps_quote(path: Path) -> str:
    return str(path).replace("'", "''")


def _synthesize(text: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    text_file = dest.with_suffix(".txt")
    script = dest.with_suffix(".ps1")
    text_file.write_text(text.strip(), encoding="utf-8-sig")
    script.write_text(
        "\n".join(
            [
                "Add-Type -AssemblyName System.Speech",
                "$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer",
                "try { $synth.SelectVoice('Microsoft Zira Desktop') } catch {}",
                "$synth.Rate = -1",
                f"$synth.SetOutputToWaveFile('{_ps_quote(dest)}')",
                f"$spoken = Get-Content -Raw -Encoding UTF8 '{_ps_quote(text_file)}'",
                "$synth.Speak($spoken)",
                "$synth.Dispose()",
            ]
        ),
        encoding="utf-8-sig",
    )
    completed = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-File", str(script)],
        capture_output=True,
        text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    script.unlink(missing_ok=True)
    text_file.unlink(missing_ok=True)
    if completed.returncode != 0 or not dest.exists() or dest.stat().st_size < 44:
        detail = (completed.stderr or completed.stdout or "Windows speech did not write a wav file.").strip()
        raise MediaGenerationError(detail[:600])


def _silence(params: wave._wave_params, seconds: float) -> bytes:
    frames = int(params.framerate * seconds)
    return b"\x00" * frames * params.sampwidth * params.nchannels


def _join_clips(clip_paths: list[Path], dest: Path) -> tuple[list[dict], float]:
    with wave.open(str(clip_paths[0]), "rb") as first:
        params = first.getparams()
    pieces = [_silence(params, LEADING_SECONDS)]
    cursor = LEADING_SECONDS
    markers = []
    gap = _silence(params, GAP_SECONDS)
    for index, path in enumerate(clip_paths):
        with wave.open(str(path), "rb") as clip:
            if clip.getparams()[:3] != params[:3]:
                raise MediaGenerationError(f"Speech format changed for {path.name}")
            frames = clip.readframes(clip.getnframes())
            duration = clip.getnframes() / clip.getframerate()
        start = cursor
        pieces.append(frames)
        cursor += duration
        markers.append({"start": round(start, 3), "end": round(cursor, 3)})
        if index != len(clip_paths) - 1:
            pieces.append(gap)
            cursor += GAP_SECONDS
    pieces.append(_silence(params, TRAILING_SECONDS))
    cursor += TRAILING_SECONDS
    dest.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(dest), "wb") as output:
        output.setnchannels(params.nchannels)
        output.setsampwidth(params.sampwidth)
        output.setframerate(params.framerate)
        output.writeframes(b"".join(pieces))
    return markers, round(cursor, 3)


def _vtt_time(seconds: float) -> str:
    total_ms = int(round(seconds * 1000))
    hours, total_ms = divmod(total_ms, 3_600_000)
    minutes, total_ms = divmod(total_ms, 60_000)
    secs, millis = divmod(total_ms, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"


def _write_vtt(path: Path, cues: list[dict]) -> None:
    lines = ["WEBVTT", ""]
    for cue in cues:
        lines.append(f"{_vtt_time(cue['start'])} --> {_vtt_time(cue['end'])}")
        lines.append(f"{cue['phrase']} — {cue['gloss']}")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def find_ffmpeg() -> str | None:
    found = shutil.which("ffmpeg")
    if found:
        return found
    roots = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages",
        Path("C:/ffmpeg/bin"),
        Path("C:/Program Files/ffmpeg/bin"),
    ]
    for root in roots:
        if root.exists():
            matches = list(root.rglob("ffmpeg.exe"))
            if matches:
                return str(matches[0])
    return None


def _escape_drawtext(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace("%", "\\%")
        .replace(",", "\\,")
    )


def _render_video(ffmpeg: str, audio: Path, title: str, duration: float, dest: Path) -> bool:
    length = max(2, int(duration) + 1)
    color = f"color=c=0x123633:s=1280x720:r=30:d={length}"
    font = Path("C:/Windows/Fonts/segoeui.ttf")
    base = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        color,
        "-i",
        str(audio),
    ]
    tail = [
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-shortest",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-movflags",
        "+faststart",
        str(dest),
    ]
    attempts = []
    if font.exists():
        draw = (
            "drawtext="
            f"fontfile='C\\:/Windows/Fonts/segoeui.ttf':"
            f"text='{_escape_drawtext(title)}':"
            "fontsize=48:fontcolor=white:"
            "x=(w-text_w)/2:y=(h-text_h)/2"
        )
        attempts.append(base + ["-vf", draw, "-c:v", "libx264"] + tail)
    attempts.append(base + ["-c:v", "libx264"] + tail)
    attempts.append(base + ["-c:v", "mpeg4"] + tail)
    for command in attempts:
        completed = subprocess.run(command, capture_output=True, text=True)
        if completed.returncode == 0 and dest.exists() and dest.stat().st_size > 500:
            return True
        if dest.exists():
            dest.unlink()
    return False


def generate_catalog(root: Path) -> tuple[dict, list[str]]:
    notes = []
    ffmpeg = find_ffmpeg()
    if ffmpeg is None:
        notes.append("FFmpeg was not found. The video lesson will be saved as audio.")
    built = {}
    for language, course, _chapter, lesson in iter_lessons():
        code = language["code"]
        folder = root / code / course["level"].lower()
        folder.mkdir(parents=True, exist_ok=True)
        clip_paths = []
        for clip in lesson["clips"]:
            clip_path = folder / f".{lesson['key']}-{clip['id']}.wav"
            _synthesize(clip["speech"], clip_path)
            clip_paths.append(clip_path)
        wav_path = folder / f"{lesson['key']}.wav"
        markers, duration = _join_clips(clip_paths, wav_path)
        for clip_path in clip_paths:
            clip_path.unlink(missing_ok=True)
        cues = []
        clip_marks = {}
        for clip, marker in zip(lesson["clips"], markers):
            cue = {**marker, "phrase": clip["phrase"], "gloss": clip["gloss"]}
            cues.append(cue)
            clip_marks[clip["id"]] = {"start": marker["start"], "end": marker["end"]}
        vtt_name = f"{lesson['key']}.vtt"
        _write_vtt(folder / vtt_name, cues)
        media_type = "audio"
        file_name = wav_path.name
        if lesson["media_kind"] == "video" and ffmpeg:
            video_path = folder / f"{lesson['key']}.mp4"
            if _render_video(ffmpeg, wav_path, lesson["title"], duration, video_path):
                media_type = "video"
                file_name = video_path.name
                wav_path.unlink(missing_ok=True)
            else:
                notes.append(f"Video encoding failed for {lesson['title']}. That lesson was saved as audio.")
        relative = f"/static/media/{code}/{course['level'].lower()}/{file_name}"
        built[lesson["key"]] = {
            "media_type": media_type,
            "media_url": relative,
            "subtitles_url": f"/static/media/{code}/{course['level'].lower()}/{vtt_name}",
            "duration_seconds": max(1, int(round(duration))),
            "objective": lesson["objective"],
            "cues": cues,
            "clips": clip_marks,
        }
        print(f"Media ready: {lesson['title']} ({media_type}, {built[lesson['key']]['duration_seconds']}s)")
    return built, notes
