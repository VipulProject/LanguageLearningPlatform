"""Local media rules: allowed formats, the 20 MB ceiling, and safe paths."""

from __future__ import annotations

from pathlib import Path


class MediaError(Exception):
    pass


class MediaService:
    ALLOWED = {".mp4": "video", ".webm": "video", ".mp3": "audio", ".wav": "audio"}
    MAX_BYTES = 20 * 1024 * 1024

    def __init__(self, static_root: Path):
        self.static_root = static_root

    def path_for(self, media_url: str) -> Path:
        if not isinstance(media_url, str) or not media_url.startswith("/static/media/"):
            raise MediaError("Media must live under /static/media/.")
        if "\\" in media_url or ".." in media_url.split("/"):
            raise MediaError("Media path is not allowed.")
        relative = media_url[len("/static/") :]
        root = self.static_root.resolve()
        path = (root / relative).resolve()
        if path != root and root not in path.parents:
            raise MediaError("Media path is not allowed.")
        return path

    def validate_file(self, media_url: str, media_type: str | None = None) -> str:
        path = self.path_for(media_url)
        if not path.is_file():
            raise MediaError(f"Missing media file for {media_url}")
        implied = self.ALLOWED.get(path.suffix.lower())
        if implied is None:
            raise MediaError(f"Unsupported media file for {media_url}")
        if media_type is not None and implied != media_type:
            raise MediaError(f"Media type does not match the file for {media_url}")
        size = path.stat().st_size
        if size <= 0 or size > self.MAX_BYTES:
            raise MediaError(f"Media file must be between 1 byte and 20 MB: {media_url}")
        return implied
