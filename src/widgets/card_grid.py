"""Responsive card grid with a pooled set of cards and an empty state."""

from __future__ import annotations

from typing import Optional, Sequence

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QStackedLayout,
    QVBoxLayout,
    QWidget,
)

from .. import i18n
from ..data import Script
from ..theme import CARD_MIN_WIDTH, GRID_GAP, Palette
from .card import ScriptCard
from .common import IconLabel, TextIconButton, font_with_size


class _EmptyState(QWidget):
    clear_requested = pyqtSignal()

    def __init__(self, palette: Palette, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._palette = palette
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 80)
        layout.setSpacing(10)
        layout.addStretch(1)

        self._icon = IconLabel("search", palette, color_token="text_dim", size=44)
        holder = QHBoxLayout()
        holder.addStretch(1)
        holder.addWidget(self._icon)
        holder.addStretch(1)
        layout.addLayout(holder)

        self._title = QLabel(self)
        self._title.setFont(font_with_size(self.font(), 17, self._title.font().weight()))
        self._title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._title)

        self._body = QLabel(self)
        self._body.setWordWrap(True)
        self._body.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._body.setStyleSheet(f"color: {palette.text_muted}; font-size: 13px;")
        layout.addWidget(self._body)

        self._button = TextIconButton(
            "", "rotate-ccw", palette, variant="subtle", color_token="text_muted", icon_size=14
        )
        self._button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._button.clicked.connect(self.clear_requested.emit)
        button_row = QHBoxLayout()
        button_row.addStretch(1)
        button_row.addWidget(self._button)
        button_row.addStretch(1)
        layout.addSpacing(6)
        layout.addLayout(button_row)
        layout.addStretch(2)

        self._favorites_mode = False
        self.retranslate()

    def set_mode(self, favorites_only: bool) -> None:
        self._favorites_mode = favorites_only
        self._icon.set_icon_name("star" if favorites_only else "search")
        self.retranslate()

    def retranslate(self) -> None:
        if self._favorites_mode:
            self._title.setText(i18n.t("empty.favorites.title"))
            self._body.setText(i18n.t("empty.favorites.body"))
        else:
            self._title.setText(i18n.t("empty.title"))
            self._body.setText(i18n.t("empty.body"))
        self._button.setText(i18n.t("filter.clear"))

    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self._icon.set_palette(palette)
        self._body.setStyleSheet(f"color: {palette.text_muted}; font-size: 13px;")
        self._title.setStyleSheet(f"color: {palette.text};")
        self._button.set_palette(palette)


class CardGrid(QWidget):
    """Shows script cards in as many columns as the width allows."""

    script_clicked = pyqtSignal(object)
    favorite_toggled = pyqtSignal(str, bool)
    clear_requested = pyqtSignal()

    def __init__(self, palette: Palette, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._palette = palette
        self._pool: dict[str, ScriptCard] = {}
        self._visible: list[Script] = []
        self._columns = 0
        self._favorites: set[str] = set()
        self._selected: Optional[str] = None
        self._favorites_only = False

        self._stack = QStackedLayout(self)
        self._stack.setContentsMargins(0, 0, 0, 0)

        self._scroll = QScrollArea(self)
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._scroll.setFrameShape(QScrollArea.Shape.NoFrame)

        self._host = QWidget()
        self._host.setObjectName("CardGridHost")
        self._host.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._grid = QGridLayout(self._host)
        self._grid.setContentsMargins(20, 16, 20, 24)
        self._grid.setHorizontalSpacing(GRID_GAP)
        self._grid.setVerticalSpacing(GRID_GAP)
        self._grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._scroll.setWidget(self._host)

        self._empty = _EmptyState(palette, self)
        self._empty.clear_requested.connect(self.clear_requested.emit)

        self._stack.addWidget(self._scroll)
        self._stack.addWidget(self._empty)

    # ── data ──────────────────────────────────────────────────────
    def set_scripts(self, scripts: Sequence[Script], *, reset_scroll: bool = True) -> None:
        self._visible = list(scripts)
        wanted = {script.rel_path for script in self._visible}

        for rel_path, card in self._pool.items():
            if rel_path not in wanted:
                self._grid.removeWidget(card)
                card.hide()

        for script in self._visible:
            card = self._pool.get(script.rel_path)
            if card is None:
                card = ScriptCard(script, self._palette, self._host)
                card.clicked.connect(self.script_clicked.emit)
                card.favorite_toggled.connect(self.favorite_toggled.emit)
                self._pool[script.rel_path] = card
            card.set_favorite(script.rel_path in self._favorites)
            card.set_selected(script.rel_path == self._selected)
            card.show()

        self._stack.setCurrentWidget(self._scroll if self._visible else self._empty)
        self._empty.set_mode(self._favorites_only)
        self._relayout(force=True)

        if reset_scroll:
            self._scroll.verticalScrollBar().setValue(0)

    def set_favorites(self, favorites: Sequence[str]) -> None:
        self._favorites = set(favorites)
        for rel_path, card in self._pool.items():
            card.set_favorite(rel_path in self._favorites)

    def set_selected(self, rel_path: Optional[str]) -> None:
        self._selected = rel_path
        for path, card in self._pool.items():
            card.set_selected(path == rel_path)

    def set_favorites_only(self, enabled: bool) -> None:
        self._favorites_only = enabled
        self._empty.set_mode(enabled)

    # ── layout ────────────────────────────────────────────────────
    def _compute_columns(self) -> int:
        available = self._scroll.viewport().width() - 40
        if available <= 0:
            return 1
        return max(1, int((available + GRID_GAP) // (CARD_MIN_WIDTH + GRID_GAP)))

    def _relayout(self, *, force: bool = False) -> None:
        columns = self._compute_columns()
        if not force and columns == self._columns:
            return
        self._columns = columns

        for index, script in enumerate(self._visible):
            card = self._pool.get(script.rel_path)
            if card is None:
                continue
            row, column = divmod(index, columns)
            self._grid.addWidget(card, row, column)

        for column in range(max(columns, 1)):
            self._grid.setColumnStretch(column, 1)
        for column in range(columns, self._grid.columnCount()):
            self._grid.setColumnStretch(column, 0)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._relayout()

    # ── theme / language ──────────────────────────────────────────
    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        for card in self._pool.values():
            card.set_palette(palette)
        self._empty.set_palette(palette)

    def retranslate(self) -> None:
        for card in self._pool.values():
            card.retranslate()
        self._empty.retranslate()

    def scroll_to_top(self) -> None:
        self._scroll.verticalScrollBar().setValue(0)
