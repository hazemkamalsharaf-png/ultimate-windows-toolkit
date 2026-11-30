"""A single script card used by the catalogue grid."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import QEasingCurve, QRectF, Qt, QVariantAnimation, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from .. import i18n
from ..data import Script
from ..theme import CARD_HEIGHT, CARD_MIN_WIDTH, RADIUS, Palette
from .common import AvatarTile, IconButton, IconLabel, RiskPill, WrappedElidedLabel, font_with_size


def blend(first: str, second: str, t: float) -> QColor:
    a, b = QColor(first), QColor(second)
    t = max(0.0, min(1.0, t))
    return QColor(
        round(a.red() + (b.red() - a.red()) * t),
        round(a.green() + (b.green() - a.green()) * t),
        round(a.blue() + (b.blue() - a.blue()) * t),
    )


class ScriptCard(QFrame):
    """Clickable summary card for one PowerShell script."""

    clicked = pyqtSignal(object)
    favorite_toggled = pyqtSignal(str, bool)

    def __init__(self, script: Script, palette: Palette, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._script = script
        self._palette = palette
        self._hover = 0.0
        self._selected = False
        self._favorite = False

        self.setFixedHeight(CARD_HEIGHT)
        self.setMinimumWidth(CARD_MIN_WIDTH)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setToolTip(f"{script.title}\n{script.description(i18n.current_language())}")

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(140)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim_value)

        self._build()

    # ── construction ──────────────────────────────────────────────
    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 13, 13, 12)
        layout.setSpacing(7)

        top = QHBoxLayout()
        top.setSpacing(10)
        self._avatar = AvatarTile(
            self._palette,
            i18n.section_icon(self._script.section),
            size=32,
            radius=9,
            color_token="accent",
        )
        top.addWidget(self._avatar, 0, Qt.AlignmentFlag.AlignTop)

        self._title = QLabel(self)
        self._title.setFont(font_with_size(self.font(), 14, QFont.Weight.DemiBold))
        self._title.setStyleSheet(f"color: {self._palette.text};")
        self._title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        top.addWidget(self._title, 1)

        self._star = IconButton(
            "star",
            self._palette,
            color_token="text_dim",
            size=15,
            button_size=26,
            tooltip=i18n.t("card.favorite.add"),
        )
        self._star.clicked.connect(self._on_star_clicked)
        top.addWidget(self._star, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(top)

        self._desc = WrappedElidedLabel(
            self._script.description(i18n.current_language()) or i18n.t("detail.no_description"),
            self._palette,
            max_lines=2,
            pixel_size=12,
        )
        layout.addWidget(self._desc)

        layout.addStretch(1)

        footer = QHBoxLayout()
        footer.setSpacing(7)
        self._risk = RiskPill(self._palette, self._script.risk)
        footer.addWidget(self._risk)

        self._badges: list[IconLabel] = []
        flags = self._script.flags
        badge_specs = []
        if flags.get("admin"):
            badge_specs.append(("admin", "shield", i18n.t("card.admin")))
        if flags.get("internet"):
            badge_specs.append(("internet", "globe", i18n.t("card.internet")))
        if self._script.restart or flags.get("restart"):
            badge_specs.append(("restart", "power", i18n.t("card.restart")))
        for _key, icon_name, tooltip in badge_specs:
            badge = IconLabel(icon_name, self._palette, color_token="text_dim", size=13)
            badge.setToolTip(tooltip)
            footer.addWidget(badge)
            self._badges.append(badge)

        footer.addStretch(1)

        self._arrow = IconLabel(
            "chevron-left" if i18n.is_rtl() else "chevron-right",
            self._palette,
            color_token="text_dim",
            size=15,
        )
        footer.addWidget(self._arrow)
        layout.addLayout(footer)

        self._refresh_content()

    # ── content ───────────────────────────────────────────────────
    def _refresh_content(self) -> None:
        self._title.setText(self._script.title)
        self._title.setToolTip(self._script.title)
        description = self._script.description(i18n.current_language())
        self._desc.setText(description or i18n.t("detail.no_description"))
        self._risk.set_risk(self._script.risk)
        self._elide_title()

    def _elide_title(self) -> None:
        available = max(self._title.width(), 60)
        metrics = self._title.fontMetrics()
        self._title.setText(
            metrics.elidedText(self._script.title, Qt.TextElideMode.ElideRight, available)
        )

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._elide_title()

    # ── state ─────────────────────────────────────────────────────
    def set_favorite(self, favorite: bool) -> None:
        self._favorite = favorite
        self._star.set_icon_name("star-filled" if favorite else "star")
        self._star.set_color_token("warning" if favorite else "text_dim")
        self._star.setToolTip(
            i18n.t("card.favorite.remove") if favorite else i18n.t("card.favorite.add")
        )

    def set_selected(self, selected: bool) -> None:
        if selected != self._selected:
            self._selected = selected
            self.update()

    @property
    def script(self) -> Script:
        return self._script

    # ── paint ─────────────────────────────────────────────────────
    def _on_anim_value(self, value) -> None:
        self._hover = float(value)
        self.update()

    def _animate_hover(self, target: float) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._hover)
        self._anim.setEndValue(target)
        self._anim.start()

    def enterEvent(self, event) -> None:  # noqa: N802
        self._animate_hover(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._animate_hover(0.0)
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        rect = QRectF(self.rect()).adjusted(0.75, 0.75, -0.75, -0.75)
        background = blend(self._palette.surface, self._palette.surface_2, self._hover * 0.75)
        if self._selected:
            background = blend(self._palette.surface, self._palette.accent, 0.10)

        if self._selected:
            border = QColor(self._palette.accent)
            width = 1.6
        else:
            border = blend(self._palette.border, self._palette.accent, self._hover * 0.5)
            width = 1.0

        painter.setBrush(background)
        painter.setPen(QPen(border, width))
        painter.drawRoundedRect(rect, RADIUS, RADIUS)

        if self.hasFocus():
            focus_pen = QPen(QColor(self._palette.accent), 1.2, Qt.PenStyle.DotLine)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(focus_pen)
            painter.drawRoundedRect(rect.adjusted(2.5, 2.5, -2.5, -2.5), RADIUS - 3, RADIUS - 3)
        painter.end()

    # ── interaction ───────────────────────────────────────────────
    def _on_star_clicked(self) -> None:
        self._favorite = not self._favorite
        self.set_favorite(self._favorite)
        self.favorite_toggled.emit(self._script.rel_path, self._favorite)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit(self._script)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit(self._script)
            event.accept()
            return
        super().keyPressEvent(event)

    # ── theme / language ──────────────────────────────────────────
    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self._title.setStyleSheet(f"color: {palette.text};")
        self._desc.set_palette(palette)
        self._avatar.set_palette(palette)
        self._star.set_palette(palette)
        self._arrow.set_palette(palette)
        self._risk.set_palette(palette)
        for badge in self._badges:
            badge.set_palette(palette)
        self.update()

    def retranslate(self) -> None:
        self._avatar.set_icon_name(i18n.section_icon(self._script.section))
        self._arrow.set_icon_name("chevron-left" if i18n.is_rtl() else "chevron-right")
        self._star.setToolTip(
            i18n.t("card.favorite.remove") if self._favorite else i18n.t("card.favorite.add")
        )
        self._risk.retranslate()
        self._refresh_content()
