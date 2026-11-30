"""Content header: section heading, risk filters, favourites and sorting."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .. import i18n, icons
from ..theme import Palette
from .common import TextIconButton, font_with_size

_RISK_KEYS = ("High", "Medium", "Low")
_SORT_KEYS = ("default", "name", "risk", "recent")


class FilterBar(QWidget):
    """Heading + filter controls above the card grid."""

    filters_changed = pyqtSignal()
    sort_changed = pyqtSignal(str)

    def __init__(self, palette: Palette, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._palette = palette
        self._sort = "default"
        self._risks: set[str] = set()
        self._favorites_only = False
        self._shown = 0
        self._total = 0
        self._build()

    # ── construction ──────────────────────────────────────────────
    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 10)
        layout.setSpacing(11)

        top = QHBoxLayout()
        top.setSpacing(12)

        headings = QVBoxLayout()
        headings.setContentsMargins(0, 0, 0, 0)
        headings.setSpacing(2)
        self._title = QLabel(self)
        self._title.setFont(font_with_size(self.font(), 19, self._title.font().weight()))
        self._title.setStyleSheet(f"color: {self._palette.text}; font-weight: bold;")
        self._subtitle = QLabel(self)
        self._subtitle.setStyleSheet(f"color: {self._palette.text_muted}; font-size: 12px;")
        headings.addWidget(self._title)
        headings.addWidget(self._subtitle)
        top.addLayout(headings)
        top.addStretch(1)

        self._reset_btn = TextIconButton(
            i18n.t("filter.clear"),
            "rotate-ccw",
            self._palette,
            variant="ghost",
            color_token="text_muted",
            icon_size=13,
        )
        self._reset_btn.setFixedHeight(30)
        self._reset_btn.clicked.connect(self.reset_filters)
        self._reset_btn.hide()
        top.addWidget(self._reset_btn)

        self._sort_btn = TextIconButton(
            i18n.t("sort.default"),
            "sort",
            self._palette,
            variant="subtle",
            color_token="text_muted",
            icon_size=14,
        )
        self._sort_btn.setFixedHeight(30)
        self._sort_btn.setToolTip(i18n.t("filter.sort"))
        self._sort_btn.setMenu(self._build_sort_menu())
        top.addWidget(self._sort_btn)
        layout.addLayout(top)

        chips = QHBoxLayout()
        chips.setSpacing(7)

        self._risk_label = QLabel(i18n.t("filter.risk"), self)
        self._risk_label.setStyleSheet(
            f"color: {self._palette.text_dim}; font-size: 11px; font-weight: bold;"
        )
        chips.addWidget(self._risk_label)

        self._all_chip = self._make_chip(i18n.t("risk.all"), checked=True)
        self._all_chip.clicked.connect(self._on_all_clicked)
        chips.addWidget(self._all_chip)

        self._risk_chips: dict[str, QPushButton] = {}
        for risk in _RISK_KEYS:
            chip = self._make_chip(i18n.t(f"risk.{risk.lower()}"))
            chip.clicked.connect(lambda _checked, r=risk: self._on_risk_clicked(r))
            self._risk_chips[risk] = chip
            chips.addWidget(chip)

        chips.addSpacing(6)
        self._favorites_chip = self._make_chip("", icon_name="star")
        self._favorites_chip.setToolTip(i18n.t("filter.favorites"))
        self._favorites_chip.toggled.connect(self._on_favorites_toggled)
        chips.addWidget(self._favorites_chip)

        chips.addStretch(1)

        self._count_label = QLabel(self)
        self._count_label.setStyleSheet(f"color: {self._palette.text_dim}; font-size: 11px;")
        self._count_label.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        chips.addWidget(self._count_label)

        layout.addLayout(chips)
        self._sync_controls()
        self._sync_favorites_icon()

    def _make_chip(self, text: str, *, icon_name: Optional[str] = None, checked: bool = False) -> QPushButton:
        chip = QPushButton(text, self)
        chip.setProperty("variant", "chip")
        chip.setCheckable(True)
        chip.setChecked(checked)
        chip.setCursor(Qt.CursorShape.PointingHandCursor)
        chip.setFixedHeight(27)
        chip.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        if icon_name:
            chip.setIcon(icons.icon(icon_name, self._palette.text_muted, 13))
            chip.setIconSize(QSize(13, 13))
        return chip

    def _build_sort_menu(self) -> QMenu:
        menu = QMenu(self)
        for key in _SORT_KEYS:
            action = menu.addAction(i18n.t(f"sort.{key}"))
            action.setCheckable(True)
            action.setData(key)
            action.triggered.connect(lambda _checked=False, k=key: self._on_sort_selected(k))
            if key == self._sort:
                action.setChecked(True)
        self._sort_menu = menu
        return menu

    # ── state ─────────────────────────────────────────────────────
    def risks(self) -> set[str]:
        return set(self._risks)

    def favorites_only(self) -> bool:
        return self._favorites_only

    def sort_key(self) -> str:
        return self._sort

    def set_heading(self, title: str, subtitle: str) -> None:
        self._title.setText(title)
        self._subtitle.setText(subtitle)

    def set_counts(self, shown: int, total: int) -> None:
        self._shown, self._total = shown, total
        self._count_label.setText(i18n.t("count.showing", n=shown, total=total))

    def set_state(self, *, risks: set[str], favorites_only: bool, sort: str) -> None:
        self._risks = set(risks)
        self._favorites_only = favorites_only
        self._sort = sort if sort in _SORT_KEYS else "default"
        self._sync_controls()
        self._sync_favorites_icon()
        self._sync_sort_menu()

    def reset_filters(self) -> None:
        if not self._risks and not self._favorites_only:
            return
        self._risks.clear()
        self._favorites_only = False
        self._sync_controls()
        self._sync_favorites_icon()
        self.filters_changed.emit()

    def _sync_controls(self) -> None:
        for risk, chip in self._risk_chips.items():
            chip.setChecked(risk in self._risks)
        self._all_chip.setChecked(not self._risks)
        self._reset_btn.setVisible(bool(self._risks) or self._favorites_only)

    def _sync_favorites_icon(self) -> None:
        color = self._palette.warning if self._favorites_only else self._palette.text_muted
        self._favorites_chip.setIcon(
            icons.icon("star-filled" if self._favorites_only else "star", color, 13)
        )

    def _sync_sort_menu(self) -> None:
        for action in self._sort_menu.actions():
            action.setChecked(action.data() == self._sort)
        self._sort_btn.setText(i18n.t(f"sort.{self._sort}"))

    # ── handlers ──────────────────────────────────────────────────
    def _on_all_clicked(self) -> None:
        self._risks.clear()
        self._sync_controls()
        self.filters_changed.emit()

    def _on_risk_clicked(self, risk: str) -> None:
        if risk in self._risks:
            self._risks.discard(risk)
        else:
            self._risks.add(risk)
        self._sync_controls()
        self.filters_changed.emit()

    def _on_favorites_toggled(self, checked: bool) -> None:
        self._favorites_only = checked
        self._sync_controls()
        self._sync_favorites_icon()
        self.filters_changed.emit()

    def _on_sort_selected(self, key: str) -> None:
        if key == self._sort:
            return
        self._sort = key
        self._sync_sort_menu()
        self.sort_changed.emit(key)

    # ── theme / language ──────────────────────────────────────────
    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self._title.setStyleSheet(f"color: {palette.text}; font-weight: bold;")
        self._subtitle.setStyleSheet(f"color: {palette.text_muted}; font-size: 12px;")
        self._risk_label.setStyleSheet(
            f"color: {palette.text_dim}; font-size: 11px; font-weight: bold;"
        )
        self._count_label.setStyleSheet(f"color: {palette.text_dim}; font-size: 11px;")
        self._sort_btn.set_palette(palette)
        self._reset_btn.set_palette(palette)
        self._sync_favorites_icon()

    def retranslate(self) -> None:
        self._risk_label.setText(i18n.t("filter.risk"))
        self._all_chip.setText(i18n.t("risk.all"))
        for risk, chip in self._risk_chips.items():
            chip.setText(i18n.t(f"risk.{risk.lower()}"))
        self._favorites_chip.setToolTip(i18n.t("filter.favorites"))
        self._reset_btn.setText(i18n.t("filter.clear"))
        self._sort_btn.setToolTip(i18n.t("filter.sort"))
        self._sync_sort_menu()
        self._count_label.setText(i18n.t("count.showing", n=self._shown, total=self._total))

    def _sync_counts_text(self) -> None:
        self._count_label.setText(i18n.t("count.showing", n=self._shown, total=self._total))
