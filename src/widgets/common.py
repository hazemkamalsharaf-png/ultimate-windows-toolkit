"""Small reusable widgets that give the app a consistent visual language."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter
from PyQt6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QWidget,
)

from .. import icons
from ..theme import Palette


def repolish(widget: QWidget) -> None:
    """Re-apply the stylesheet after a dynamic property changed."""
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)
    widget.update()


def set_prop(widget: QWidget, name: str, value) -> None:
    if widget.property(name) != value:
        widget.setProperty(name, value)
        repolish(widget)


def font_with_size(base: QFont, pixels: int, weight: Optional[QFont.Weight] = None) -> QFont:
    font = QFont(base)
    font.setPixelSize(pixels)
    if weight is not None:
        font.setWeight(weight)
    return font


class IconButton(QPushButton):
    """Square icon-only button."""

    def __init__(
        self,
        icon_name: str,
        palette: Palette,
        *,
        color_token: str = "text_muted",
        size: int = 18,
        button_size: int = 32,
        tooltip: str = "",
        checkable: bool = False,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._icon_name = icon_name
        self._color_token = color_token
        self._size = size
        self._palette = palette
        self.setFixedSize(button_size, button_size)
        self.setIconSize(QSize(size, size))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCheckable(checkable)
        self.setProperty("variant", "tool")
        if tooltip:
            self.setToolTip(tooltip)
        self._render()

    def _render(self) -> None:
        color = getattr(self._palette, self._color_token, self._palette.text_muted)
        self.setIcon(icons.icon(self._icon_name, color, self._size))

    def set_icon_name(self, name: str) -> None:
        self._icon_name = name
        self._render()

    def set_color_token(self, token: str) -> None:
        self._color_token = token
        self._render()

    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self._render()


class TextIconButton(QPushButton):
    """Button with a leading tinted icon and (optional) text."""

    def __init__(
        self,
        text: str,
        icon_name: Optional[str],
        palette: Palette,
        *,
        variant: str = "subtle",
        color_token: str = "text_muted",
        icon_size: int = 16,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(text, parent)
        self._icon_name = icon_name
        self._color_token = color_token
        self._icon_size = icon_size
        self._palette = palette
        self.setProperty("variant", variant)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setIconSize(QSize(icon_size, icon_size))
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._render()

    def _render(self) -> None:
        if not self._icon_name:
            return
        color = getattr(self._palette, self._color_token, self._palette.text_muted)
        self.setIcon(icons.icon(self._icon_name, color, self._icon_size))

    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self._render()


class RiskPill(QLabel):
    """Tinted capsule showing Low / Medium / High."""

    def __init__(self, palette: Palette, risk: str = "Medium", parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._palette = palette
        self._risk = risk
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.set_risk(risk)

    def set_risk(self, risk: str) -> None:
        from .. import i18n

        self._risk = risk
        self.setText(i18n.risk_label(risk))
        self._restyle()

    def retranslate(self) -> None:
        self.set_risk(self._risk)

    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self._restyle()

    def _risk_color(self) -> QColor:
        return {
            "High": QColor(self._palette.danger),
            "Medium": QColor(self._palette.warning),
            "Low": QColor(self._palette.success),
        }.get(self._risk, QColor(self._palette.warning))

    def _restyle(self) -> None:
        color = self._risk_color()
        self.setStyleSheet(
            "QLabel {"
            f"  color: {color.name()};"
            f"  background: rgba({color.red()}, {color.green()}, {color.blue()}, 0.14);"
            f"  border: 1px solid rgba({color.red()}, {color.green()}, {color.blue()}, 0.38);"
            "  border-radius: 9px;"
            "  padding: 2px 9px;"
            "  font-size: 11px;"
            "  font-weight: bold;"
            "}"
        )


class TagChip(QLabel):
    """Neutral pill used for tags."""

    def __init__(self, text: str, palette: Palette, parent: Optional[QWidget] = None):
        super().__init__(text, parent)
        self._palette = palette
        self.set_palette(palette)

    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self.setStyleSheet(
            "QLabel {"
            f"  color: {palette.text_muted};"
            f"  background: {palette.surface_2};"
            f"  border: 1px solid {palette.border};"
            "  border-radius: 8px;"
            "  padding: 2px 8px;"
            "  font-size: 11px;"
            "}"
        )


class Divider(QFrame):
    def __init__(self, palette: Palette, *, horizontal: bool = True, parent=None):
        super().__init__(parent)
        self.setProperty("role", "hairline")
        if horizontal:
            self.setFixedHeight(1)
            self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        else:
            self.setFixedWidth(1)
            self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        self.setStyleSheet(f"background: {palette.border}; border: none;")

    def set_palette(self, palette: Palette) -> None:
        self.setStyleSheet(f"background: {palette.border}; border: none;")


class SearchField(QWidget):
    """Rounded search box with a leading icon and a clear button."""

    textChanged = pyqtSignal(str)
    submitted = pyqtSignal()

    def __init__(self, palette: Palette, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._palette = palette
        self.setObjectName("SearchBox")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedHeight(38)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setProperty("focused", "false")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(11, 0, 6, 0)
        layout.setSpacing(7)

        self._icon = QLabel(self)
        self._icon.setFixedSize(16, 16)
        self._icon.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(self._icon)

        self._edit = QLineEdit(self)
        self._edit.setFrame(False)
        self._edit.setClearButtonEnabled(False)
        self._edit.textChanged.connect(self._on_text_changed)
        self._edit.installEventFilter(self)
        layout.addWidget(self._edit, 1)

        self._clear = IconButton(
            "x", palette, color_token="text_dim", size=14, button_size=26, tooltip=""
        )
        self._clear.clicked.connect(self.clear)
        self._clear.hide()
        layout.addWidget(self._clear)

        self.retranslate()
        self._render_icons()

    # ── API ───────────────────────────────────────────────────────
    def text(self) -> str:
        return self._edit.text()

    def set_text(self, value: str) -> None:
        self._edit.setText(value)

    def clear(self) -> None:
        self._edit.clear()
        self._edit.setFocus(Qt.FocusReason.OtherFocusReason)

    def focus(self) -> None:
        self._edit.setFocus(Qt.FocusReason.ShortcutFocusReason)
        self._edit.selectAll()

    # ── internals ─────────────────────────────────────────────────
    def _on_text_changed(self, text: str) -> None:
        self._clear.setVisible(bool(text))
        self.textChanged.emit(text)

    def eventFilter(self, obj, event):  # noqa: N802 (Qt naming)
        if obj is self._edit:
            if event.type() == event.Type.FocusIn:
                set_prop(self, "focused", "true")
            elif event.type() == event.Type.FocusOut:
                set_prop(self, "focused", "false")
            elif event.type() == event.Type.KeyPress:
                if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                    self.submitted.emit()
                elif event.key() == Qt.Key.Key_Escape and self._edit.text():
                    self.clear()
                    return True
        return super().eventFilter(obj, event)

    def _render_icons(self) -> None:
        self._icon.setPixmap(icons.pixmap("search", self._palette.text_dim, 16))

    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self._clear.set_palette(palette)
        self._render_icons()

    def retranslate(self) -> None:
        from .. import i18n

        self._edit.setPlaceholderText(i18n.t("search.placeholder"))
        self._clear.setToolTip(i18n.t("search.clear"))
        self._icon.setToolTip(i18n.t("shortcut.search"))


class SegmentedControl(QWidget):
    """Two-or-more segment switch (used for Overview / Code)."""

    changed = pyqtSignal(int)

    def __init__(
        self,
        labels: list[str],
        palette: Palette,
        icon_names: Optional[list[str]] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._palette = palette
        self._icon_names = icon_names or []
        self.setObjectName("Segmented")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(3, 3, 3, 3)
        layout.setSpacing(2)

        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons: list[QPushButton] = []
        for index, label in enumerate(labels):
            button = QPushButton(label, self)
            button.setCheckable(True)
            button.setProperty("variant", "segment")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            if index < len(self._icon_names) and self._icon_names[index]:
                button.setIconSize(QSize(14, 14))
            self._group.addButton(button, index)
            layout.addWidget(button)
            self._buttons.append(button)

        self._buttons[0].setChecked(True)
        self._group.idClicked.connect(self.changed.emit)

    def set_current(self, index: int) -> None:
        if 0 <= index < len(self._buttons):
            self._buttons[index].setChecked(True)

    def set_labels(self, labels: list[str]) -> None:
        for button, label in zip(self._buttons, labels):
            button.setText(label)

    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self._render_icons()

    def _render_icons(self) -> None:
        tokens = ("text_muted", "text_muted")
        for index, button in enumerate(self._buttons):
            if index < len(self._icon_names) and self._icon_names[index]:
                color = getattr(self._palette, tokens[index % len(tokens)], self._palette.text)
                button.setIcon(icons.icon(self._icon_names[index], color, 14))


class IconLabel(QLabel):
    """A QLabel that renders one of the SVG icons."""

    def __init__(
        self,
        icon_name: str,
        palette: Palette,
        *,
        color_token: str = "text_muted",
        size: int = 16,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._icon_name = icon_name
        self._color_token = color_token
        self._size = size
        self._palette = palette
        self.setFixedSize(size, size)
        self._render()

    def _render(self) -> None:
        color = getattr(self._palette, self._color_token, self._palette.text_muted)
        self.setPixmap(icons.pixmap(self._icon_name, color, self._size))

    def set_icon_name(self, name: str) -> None:
        self._icon_name = name
        self._render()

    def set_color_token(self, token: str) -> None:
        self._color_token = token
        self._render()

    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self._render()


class AvatarTile(QWidget):
    """Rounded tinted square with a centred icon (used on cards / headers)."""

    def __init__(
        self,
        palette: Palette,
        icon_name: str = "file-text",
        *,
        size: int = 34,
        radius: int = 9,
        color_token: str = "accent",
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._palette = palette
        self._icon_name = icon_name
        self._color_token = color_token
        self._radius = radius
        self.setFixedSize(size, size)

    def _color(self) -> QColor:
        return QColor(getattr(self._palette, self._color_token, self._palette.accent))

    def set_icon_name(self, name: str) -> None:
        self._icon_name = name
        self.update()

    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        color = self._color()
        tinted = QColor(color)
        tinted.setAlpha(28)
        painter.setBrush(tinted)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), self._radius, self._radius)

        icon_pm = icons.pixmap(self._icon_name, color.name(), self.width() - 16)
        target_x = (self.width() - icon_pm.width() / icon_pm.devicePixelRatio()) / 2
        target_y = (self.height() - icon_pm.height() / icon_pm.devicePixelRatio()) / 2
        painter.drawPixmap(int(target_x), int(target_y), icon_pm)
        painter.end()


class WrappedElidedLabel(QWidget):
    """Word-wrapped text limited to N lines, with an ellipsis on the last one.

    QLabel cannot do this: it either grows or clips mid-glyph.  This widget
    wraps deterministically so every card keeps the same height.
    """

    def __init__(
        self,
        text: str,
        palette: Palette,
        *,
        max_lines: int = 2,
        pixel_size: int = 12,
        color_token: str = "text_muted",
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._text = text
        self._palette = palette
        self._max_lines = max_lines
        self._color_token = color_token
        self._lines: list[str] = []
        self._lines_for_width = -1
        font = QFont(self.font())
        font.setPixelSize(pixel_size)
        self.setFont(font)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(self.fontMetrics().lineSpacing() * max_lines + 2)

    def setText(self, text: str) -> None:  # noqa: N802 (Qt naming)
        if text != self._text:
            self._text = text
            self._lines_for_width = -1
            self.update()

    def text(self) -> str:
        return self._text

    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self.update()

    def _wrap(self, width: int) -> list[str]:
        metrics = self.fontMetrics()
        words = self._text.split()
        if not words:
            return []
        lines: list[str] = []
        current = ""
        index = 0
        while index < len(words):
            word = words[index]
            candidate = f"{current} {word}".strip() if current else word
            if metrics.horizontalAdvance(candidate) <= width:
                current = candidate
                index += 1
                continue
            if current:
                lines.append(current)
                current = ""
                if len(lines) == self._max_lines:
                    break
                continue
            # single word wider than the line: hard-cut it
            lines.append(metrics.elidedText(word, Qt.TextElideMode.ElideRight, width))
            index += 1
            if len(lines) == self._max_lines:
                break
        if len(lines) < self._max_lines and current:
            lines.append(current)
            index = len(words)
        if index < len(words) and lines:
            last = lines[-1]
            lines[-1] = metrics.elidedText(f"{last} …", Qt.TextElideMode.ElideRight, width)
        return lines[: self._max_lines]

    def paintEvent(self, event) -> None:  # noqa: N802
        from .. import i18n

        width = self.width()
        if width != self._lines_for_width:
            self._lines = self._wrap(width)
            self._lines_for_width = width

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        painter.setPen(QColor(getattr(self._palette, self._color_token)))
        painter.setFont(self.font())
        metrics = self.fontMetrics()
        align = (
            Qt.AlignmentFlag.AlignRight
            if i18n.is_rtl()
            else Qt.AlignmentFlag.AlignLeft
        )
        y = metrics.ascent()
        for line in self._lines:
            painter.drawText(
                0,
                y,
                width,
                metrics.height(),
                int(align | Qt.AlignmentFlag.AlignVCenter),
                line,
            )
            y += metrics.lineSpacing()
        painter.end()


class Toast(QWidget):
    """Transient, self-dismissing notification anchored inside the window."""

    def __init__(
        self,
        parent: QWidget,
        text: str,
        palette: Palette,
        kind: str = "info",
        timeout: int = 2600,
        on_close=None,
    ):
        super().__init__(parent)
        self._palette = palette
        self._timeout = timeout
        self._on_close = on_close
        icon_name = {"info": "info", "success": "check-circle", "error": "alert-triangle"}.get(
            kind, "info"
        )
        color_token = {"success": "success", "error": "danger"}.get(kind, "accent")

        self.setObjectName("Toast")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 9, 14, 9)
        layout.setSpacing(9)

        self._icon = IconLabel(icon_name, palette, color_token=color_token, size=16)
        layout.addWidget(self._icon)

        self._label = QLabel(text, self)
        self._label.setWordWrap(False)
        layout.addWidget(self._label, 1)

        metrics = QFontMetrics(self._label.font())
        width = min(
            max(metrics.horizontalAdvance(text) + 60, 230),
            max(parent.width() - 80, 230),
        )
        self.setFixedWidth(width)
        self.adjustSize()
        self.setFixedHeight(max(self.sizeHint().height(), 38))

    def popup(self) -> None:
        self.show()
        self.raise_()
        from PyQt6.QtCore import QTimer

        QTimer.singleShot(self._timeout, self._dismiss)

    def _dismiss(self) -> None:
        callback = self._on_close
        if callback is not None:
            callback(self)
        self.hide()
        self.deleteLater()

    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self._icon.set_palette(palette)


class Callout(QFrame):
    """Tinted warning box used for risk notes."""

    def __init__(self, palette: Palette, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("Callout")
        self._palette = palette
        layout = QHBoxLayout(self)
        layout.setContentsMargins(11, 9, 12, 9)
        layout.setSpacing(9)
        self._icon = IconLabel("alert-triangle", palette, color_token="warning", size=16)
        layout.addWidget(self._icon, 0, Qt.AlignmentFlag.AlignTop)
        self._label = QLabel(self)
        self._label.setWordWrap(True)
        self._label.setStyleSheet(f"color: {palette.text}; font-size: 12px;")
        layout.addWidget(self._label, 1)

    def set_text(self, text: str) -> None:
        self._label.setText(text)

    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self._icon.set_palette(palette)
        self._label.setStyleSheet(f"color: {palette.text}; font-size: 12px;")

    def retranslate(self) -> None:
        pass


def make_vline(palette: Palette) -> QFrame:
    line = QFrame()
    line.setFixedWidth(1)
    line.setStyleSheet(f"background: {palette.border}; border: none;")
    return line


def make_hline(palette: Palette) -> QFrame:
    line = QFrame()
    line.setFixedHeight(1)
    line.setStyleSheet(f"background: {palette.border}; border: none;")
    return line
