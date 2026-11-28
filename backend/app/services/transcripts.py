"""Read the lesson transcript JSON stored on LessonMedia."""


def parse_transcript(raw) -> dict:
    if not isinstance(raw, dict):
        raw = {}
    cues = []
    for cue in raw.get("cues") or []:
        if not isinstance(cue, dict):
            continue
        try:
            start = float(cue["start"])
            end = float(cue["end"])
        except (KeyError, TypeError, ValueError):
            continue
        cues.append(
            {
                "start": start,
                "end": end,
                "phrase": str(cue.get("phrase") or ""),
                "gloss": str(cue.get("gloss") or ""),
            }
        )
    subtitles = raw.get("subtitlesUrl")
    objective = raw.get("objective")
    return {
        "objective": objective if isinstance(objective, str) and objective else None,
        "subtitlesUrl": subtitles if isinstance(subtitles, str) else None,
        "cues": cues,
    }
