"""Tutor and MCP stay present as extension points and stay inactive."""

from __future__ import annotations

from app.errors import AppError


class FutureScopeService:
    def tutor_status(self) -> dict:
        return {
            "active": False,
            "extension": "tutor",
            "message": "AI Tutor and Human Tutor stay off in this release. The tables are ready for a later phase.",
        }

    def mcp_status(self) -> dict:
        return {
            "active": False,
            "extension": "mcp",
            "message": "MCP workflows stay off in this release. The conversation tables are ready for a later phase.",
        }

    def refuse(self, extension: str) -> None:
        label = "Tutor" if extension == "tutor" else "MCP"
        raise AppError(
            f"{label} is not active in this release.",
            status=501,
            code="inactive",
        )
