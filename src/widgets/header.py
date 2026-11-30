"""Application header: brand, global search, theme and language switches."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import QRectF, Qt, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from .. import i18n, icons
from ..theme import HEADER_HEIGHT, Palette
from .common import IconButton, SearchField, TextIconButton, font_with_size


class LogoBadge(QWidget):
    """Solid accent tile with a bolt — the app mark."""

    def __init__(self, palette: Palette, size: int = 34, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._palette = palette
        self.setFixedSize(size, size)

    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        from PyQt6.QtGui import QColor, QPainter

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(self._palette.accent))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(0, 0, -0.5, -0.5), 9, 9)

        inner = self.width() - 16
        pixmap = icons.pixmap("zap", self._palette.accent_text, inner)
        x = (self.width() - pixmap.width() / pixmap.devicePixelRatio()) / 2
        y = (self.height() - pixmap.height() / pixmap.devicePixelRatio()) / 2
        painter.drawPixmap(int(x), int(y), pixmap)
        painter.end()


class HeaderBar(QWidget):
    """Top bar with search and global toggles."""

    search_changed = pyqtSignal(str)
    theme_toggled = pyqtSignal()
    language_toggled = pyqtSignal()
    sidebar_toggled = pyqtSignal()

    def __init__(self, palette: Palette, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._palette = palette
        self.setObjectName("HeaderBar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedHeight(HEADER_HEIGHT)
        self._build()

    def _build(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 14, 0)
        layout.setSpacing(12)

        self._sidebar_btn = IconButton(
            "sidebar",
            self._palette,
            color_token="text_muted",
            size=17,
            button_size=32,
            tooltip=i18n.t("nav.toggle"),
        )
        self._sidebar_btn.clicked.connect(self.sidebar_toggled.emit)
        layout.addWidget(self._sidebar_btn)

        self._logo = LogoBadge(self._palette, 34)
        layout.addWidget(self._logo)

        brand = QVBoxLayout()
        brand.setContentsMargins(0, 0, 0, 0)
        brand.setSpacing(1)
        self._name = QLabel(i18n.t("app.name"), self)
        self._name.setFont(font_with_size(self.font(), 15, self._name.font().weight()))
        self._name.setStyleSheet(f"color: {self._palette.text}; font-weight: bold;")
        self._tagline = QLabel(i18n.t("app.tagline"), self)
        self._tagline.setStyleSheet(f"color: {self._palette.text_dim}; font-size: 11px;")
        brand.addWidget(self._name)
        brand.addWidget(self._tagline)
        layout.addLayout(brand)

        layout.addSpacing(8)
        layout.addStretch(1)

        self._search = SearchField(self._palette, self)
        self._search.setMinimumWidth(240)
        self._search.setMaximumWidth(440)
        self._search.textChanged.connect(self.search_changed.emit)
        layout.addWidget(self._search, 2)

        layout.addStretch(1)

        self._theme_btn = IconButton(
            "sun",
            self._palette,
            color_token="text_muted",
            size=17,
            button_size=34,
            tooltip=i18n.t("theme.to_light"),
        )
        self._theme_btn.clicked.connect(self.theme_toggled.emit)
        layout.addWidget(self._theme_btn)

        self._lang_btn = TextIconButton(
            "EN",
            "globe",
            self._palette,
            variant="subtle",
            color_token="text_muted",
            icon_size=14,
        )
        self._lang_btn.setFixedHeight(34)
        self._lang_btn.setMinimumWidth(66)
        self._lang_btn.setToolTip(i18n.t("lang.tooltip"))
        self._lang_btn.clicked.connect(self.language_toggled.emit)
        layout.addWidget(self._lang_btn)

    # ── API ───────────────────────────────────────────────────────
    @property
    def search(self) -> SearchField:
        return self._search

    def focus_search(self) -> None:
        self._search.focus()

    def set_theme(self, is_dark: bool) -> None:
        self._theme_btn.set_icon_name("sun" if is_dark else "moon")
        self._theme_btn.setToolTip(
            i18n.t("theme.to_light") if is_dark else i18n.t("theme.to_dark")
        )

    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self._logo.set_palette(palette)
        self._sidebar_btn.set_palette(palette)
        self._theme_btn.set_palette(palette)
        self._lang_btn.set_palette(palette)
        self._search.set_palette(palette)
        self._name.setStyleSheet(f"color: {palette.text}; font-weight: bold;")
        self._tagline.setStyleSheet(f"color: {palette.text_dim}; font-size: 11px;")

    def retranslate(self) -> None:
        self._name.setText(i18n.t("app.name"))
        self._tagline.setText(i18n.t("app.tagline"))
        self._sidebar_btn.setToolTip(i18n.t("nav.toggle"))
        self._lang_btn.setText("EN" if i18n.current_language() == "ar" else "عربي")
        self._lang_btn.setToolTip(i18n.t("lang.tooltip"))
        self._search.retranslate()
