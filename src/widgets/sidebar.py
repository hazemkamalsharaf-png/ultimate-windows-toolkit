"""Left navigation rail: library shortcuts and section list with live counts."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import QRectF, Qt, QVariantAnimation, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .. import i18n
from ..theme import Palette
from .common import IconLabel, font_with_size

ALL_KEY = "all"
FAVORITES_KEY = "favorites"


def _tint(color: str, alpha: int) -> QColor:
    value = QColor(color)
    value.setAlpha(alpha)
    return value


class NavRow(QWidget):
    """One clickable navigation row with an icon, label and count."""

    clicked = pyqtSignal(str)

    def __init__(
        self,
        key: str,
        label: str,
        icon_name: str,
        palette: Palette,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._key = key
        self._palette = palette
        self._active = False
        self._hover = 0.0
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setFixedHeight(36)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(11, 0, 11, 0)
        layout.setSpacing(10)

        self._icon = IconLabel(icon_name, palette, color_token="text_muted", size=16)
        layout.addWidget(self._icon)

        self._label = QLabel(label, self)
        self._label.setFont(font_with_size(self.font(), 13))
        layout.addWidget(self._label, 1)

        self._count = QLabel("", self)
        self._count.setFont(font_with_size(self.font(), 11))
        layout.addWidget(self._count, 0, Qt.AlignmentFlag.AlignVCenter)

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(120)
        self._anim.valueChanged.connect(self._on_anim)
        self._apply_style()

    # ── state ─────────────────────────────────────────────────────
    def key(self) -> str:
        return self._key

    def set_active(self, active: bool) -> None:
        if self._active == active:
            return
        self._active = active
        self._apply_style()
        self.update()

    def set_count(self, count: Optional[int]) -> None:
        self._count.setText("" if count is None else str(count))

    def set_label(self, text: str) -> None:
        self._label.setText(text)

    def set_icon_name(self, name: str) -> None:
        self._icon.set_icon_name(name)

    def _on_anim(self, value) -> None:
        self._hover = float(value)
        self.update()

    def _apply_style(self) -> None:
        if self._active:
            color = self._palette.accent
            weight = QFont.Weight.DemiBold
        elif self._hover > 0.5:
            color = self._palette.text
            weight = QFont.Weight.Normal
        else:
            color = self._palette.text_muted
            weight = QFont.Weight.Normal
        self._label.setStyleSheet(f"color: {color}; background: transparent;")
        font = self._label.font()
        font.setWeight(weight)
        self._label.setFont(font)
        self._count.setStyleSheet(f"color: {self._palette.text_dim}; background: transparent;")
        self._icon.set_color_token("accent" if self._active else "text_muted")

    def enterEvent(self, event) -> None:  # noqa: N802
        self._anim.stop()
        self._anim.setStartValue(self._hover)
        self._anim.setEndValue(1.0)
        self._anim.start()
        self._apply_style()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._anim.stop()
        self._anim.setStartValue(self._hover)
        self._anim.setEndValue(0.0)
        self._anim.start()
        self._apply_style()
        super().leaveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(
            event.position().toPoint()
        ):
            self.clicked.emit(self._key)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit(self._key)
            event.accept()
            return
        super().keyPressEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(8, 1, -8, -1)

        if self._active:
            painter.setBrush(_tint(self._palette.accent, 30))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(rect, 8, 8)

            bar_color = QColor(self._palette.accent)
            bar_width = 3.0
            bar_height = 18.0
            if i18n.is_rtl():
                bar_x = rect.right() - bar_width - 2
            else:
                bar_x = rect.left() + 2
            painter.setBrush(bar_color)
            painter.drawRoundedRect(
                QRectF(bar_x, rect.center().y() - bar_height / 2, bar_width, bar_height),
                bar_width / 2,
                bar_width / 2,
            )
        elif self._hover > 0.01:
            color = QColor(self._palette.surface_2)
            color.setAlphaF(self._hover)
            painter.setBrush(color)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(rect, 8, 8)

        if self.hasFocus():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(_tint(self._palette.accent, 150), 1, Qt.PenStyle.DotLine))
            painter.drawRoundedRect(rect.adjusted(1.5, 1.5, -1.5, -1.5), 7, 7)
        painter.end()

    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self._icon.set_palette(palette)
        self._apply_style()
        self.update()


class Sidebar(QWidget):
    """Navigation panel with library rows and one row per script section."""

    navigate = pyqtSignal(str)

    def __init__(self, palette: Palette, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._palette = palette
        self._rows: dict[str, NavRow] = {}
        self._active = ALL_KEY
        self.setObjectName("Sidebar")
        self.setFixedWidth(252)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._build()

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 14, 0, 10)
        layout.setSpacing(0)

        body = QWidget(self)
        body.setObjectName("SidebarBody")
        body.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(1)

        self._library_label = self._make_eyebrow(i18n.t("nav.library"))
        body_layout.addWidget(self._library_label)
        body_layout.addSpacing(2)

        self._add_row(body_layout, ALL_KEY, i18n.t("nav.all"), "layers", count=None)
        self._add_row(body_layout, FAVORITES_KEY, i18n.t("nav.favorites"), "star", count=0)
        body_layout.addSpacing(12)

        self._sections_label = self._make_eyebrow(i18n.t("nav.sections"))
        body_layout.addWidget(self._sections_label)
        body_layout.addSpacing(2)

        for key in i18n.SECTION_ORDER:
            self._add_row(body_layout, key, i18n.section_label(key), i18n.section_icon(key), count=0)

        body_layout.addStretch(1)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(body)
        layout.addWidget(scroll, 1)

        self._footer = QLabel(self)
        self._footer.setStyleSheet(
            f"color: {self._palette.text_dim}; font-size: 11px; padding: 8px 14px 0 14px;"
        )
        self._footer.setWordWrap(True)
        layout.addWidget(self._footer)

    def _make_eyebrow(self, text: str) -> QLabel:
        label = QLabel(text, self)
        label.setProperty("role", "sectionhead")
        label.setStyleSheet(
            f"color: {self._palette.text_dim}; font-size: 10px; font-weight: bold;"
            " padding: 9px 14px 4px 14px;"
        )
        return label

    def _add_row(
        self,
        layout: QVBoxLayout,
        key: str,
        label: str,
        icon_name: str,
        count: Optional[int],
    ) -> NavRow:
        row = NavRow(key, label, icon_name, self._palette, self)
        row.set_count(count)
        row.clicked.connect(self._on_row_clicked)
        layout.addWidget(row)
        self._rows[key] = row
        return row

    # ── API ───────────────────────────────────────────────────────
    def set_active(self, key: str) -> None:
        self._active = key
        for row_key, row in self._rows.items():
            row.set_active(row_key == key)

    def set_section_counts(self, counts: dict[str, int]) -> None:
        for key, count in counts.items():
            row = self._rows.get(key)
            if row is not None:
                row.set_count(count)

    def set_total_count(self, count: int) -> None:
        row = self._rows.get(ALL_KEY)
        if row is not None:
            row.set_count(count)

    def set_favorites_count(self, count: int) -> None:
        row = self._rows.get(FAVORITES_KEY)
        if row is not None:
            row.set_count(count)

    def set_footer(self, text: str) -> None:
        self._footer.setText(text)

    def _on_row_clicked(self, key: str) -> None:
        self.set_active(key)
        self.navigate.emit(key)

    # ── theme / language ──────────────────────────────────────────
    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        for row in self._rows.values():
            row.set_palette(palette)
        self._footer.setStyleSheet(
            f"color: {palette.text_dim}; font-size: 11px; padding: 8px 14px 0 14px;"
        )
        for label in (self._library_label, self._sections_label):
            label.setStyleSheet(
                f"color: {palette.text_dim}; font-size: 10px; font-weight: bold;"
                " padding: 9px 14px 4px 14px;"
            )

    def retranslate(self) -> None:
        self._library_label.setText(i18n.t("nav.library"))
        self._sections_label.setText(i18n.t("nav.sections"))
        self._rows[ALL_KEY].set_label(i18n.t("nav.all"))
        self._rows[FAVORITES_KEY].set_label(i18n.t("nav.favorites"))
        for key in i18n.SECTION_ORDER:
            row = self._rows.get(key)
            if row is not None:
                row.set_label(i18n.section_label(key))
                row.set_icon_name(i18n.section_icon(key))
