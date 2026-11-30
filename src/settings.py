"""Persistent user preferences backed by QSettings."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import QByteArray, QSettings

ORG_NAME = "UltimateToolkit"
APP_NAME = "UltimateScripts"

_ORGANIZATION = ORG_NAME
_APPLICATION = APP_NAME


class Settings:
    """Thin typed wrapper around QSettings."""

    def __init__(self, path: Optional[str] = None):
        if path:
            self._settings = QSettings(path, QSettings.Format.IniFormat)
        else:
            self._settings = QSettings(_ORGANIZATION, _APPLICATION)

    # ── primitives ────────────────────────────────────────────────
    def get(self, key: str, default=None):
        return self._settings.value(key, default)

    def set(self, key: str, value) -> None:
        self._settings.setValue(key, value)

    def sync(self) -> None:
        self._settings.sync()

    def clear(self) -> None:
        self._settings.clear()

    # ── appearance ────────────────────────────────────────────────
    @property
    def theme(self) -> str:
        value = str(self.get("ui/theme", "dark"))
        return value if value in ("dark", "light") else "dark"

    @theme.setter
    def theme(self, value: str) -> None:
        self.set("ui/theme", value if value in ("dark", "light") else "dark")

    @property
    def language(self) -> str:
        value = str(self.get("ui/language", "ar"))
        return value if value in ("ar", "en") else "ar"

    @language.setter
    def language(self, value: str) -> None:
        self.set("ui/language", value if value in ("ar", "en") else "ar")

    # ── browsing state ────────────────────────────────────────────
    @property
    def section(self) -> Optional[str]:
        value = self.get("ui/section", "")
        return str(value) or None

    @section.setter
    def section(self, value: Optional[str]) -> None:
        self.set("ui/section", value or "")

    @property
    def sort(self) -> str:
        value = str(self.get("ui/sort", "default"))
        return value if value in ("default", "name", "risk", "recent") else "default"

    @sort.setter
    def sort(self, value: str) -> None:
        self.set("ui/sort", value)

    @property
    def risks(self) -> list[str]:
        value = self.get("ui/risks", [])
        if isinstance(value, str):
            value = [value] if value else []
        return [item for item in value if item in ("High", "Medium", "Low")]

    @risks.setter
    def risks(self, values) -> None:
        self.set("ui/risks", list(values))

    @property
    def favorites_only(self) -> bool:
        return self._as_bool(self.get("ui/favorites_only", False))

    @favorites_only.setter
    def favorites_only(self, value: bool) -> None:
        self.set("ui/favorites_only", bool(value))

    @property
    def sidebar_visible(self) -> bool:
        return self._as_bool(self.get("ui/sidebar_visible", True))

    @sidebar_visible.setter
    def sidebar_visible(self, value: bool) -> None:
        self.set("ui/sidebar_visible", bool(value))

    # ── library ───────────────────────────────────────────────────
    @property
    def favorites(self) -> list[str]:
        value = self.get("library/favorites", [])
        if isinstance(value, str):
            value = [value] if value else []
        return [str(item) for item in value if str(item).strip()]

    @favorites.setter
    def favorites(self, values) -> None:
        self.set("library/favorites", list(values))

    # ── window geometry ───────────────────────────────────────────
    @property
    def geometry(self) -> Optional[QByteArray]:
        value = self.get("window/geometry")
        return value if isinstance(value, QByteArray) else None

    @geometry.setter
    def geometry(self, value: QByteArray) -> None:
        self.set("window/geometry", value)

    @property
    def splitter_state(self) -> Optional[QByteArray]:
        value = self.get("window/splitter")
        return value if isinstance(value, QByteArray) else None

    @splitter_state.setter
    def splitter_state(self, value: QByteArray) -> None:
        self.set("window/splitter", value)

    # ── helpers ───────────────────────────────────────────────────
    @staticmethod
    def _as_bool(value) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in ("1", "true", "yes", "on")
        if isinstance(value, (int, float)):
            return bool(value)
        return False
