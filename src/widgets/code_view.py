"""Read-only code view with a line-number gutter and PowerShell highlighting."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import QRect, QSize, Qt
from PyQt6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QFontMetricsF,
    QPainter,
    QTextCharFormat,
    QTextCursor,
    QTextFormat,
)
from PyQt6.QtWidgets import QFrame, QPlainTextEdit, QTextEdit, QWidget

from ..highlighter import PowerShellHighlighter
from ..theme import Palette

_MONO_CANDIDATES = ("Cascadia Mono", "Cascadia Code", "JetBrains Mono", "Consolas", "Courier New")


def monospace_font(pixel_size: int = 13) -> QFont:
    families = set(QFontDatabase.families())
    family = next((name for name in _MONO_CANDIDATES if name in families), "Consolas")
    font = QFont(family)
    font.setStyleHint(QFont.StyleHint.Monospace)
    font.setFixedPitch(True)
    font.setPixelSize(pixel_size)
    return font


class _Gutter(QWidget):
    def __init__(self, editor: "CodeView"):
        super().__init__(editor)
        self._editor = editor

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(self._editor.gutter_width(), 0)

    def paintEvent(self, event) -> None:  # noqa: N802
        self._editor.paint_gutter(event)


class CodeView(QPlainTextEdit):
    """A compact, read-only editor used for the script preview."""

    def __init__(self, palette: Palette, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._palette = palette
        self._font_px = 13
        self.setReadOnly(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.setCursorWidth(1)
        self.document().setDocumentMargin(10)

        self._gutter = _Gutter(self)
        self._highlighter = PowerShellHighlighter(self.document(), palette)
        self._apply_font()

        self.blockCountChanged.connect(self._update_gutter_width)
        self.updateRequest.connect(self._on_update_request)
        self.cursorPositionChanged.connect(self._highlight_current_line)
        self._update_gutter_width()
        self._highlight_current_line()
        self.setStyleSheet(
            f"QPlainTextEdit {{ background: {palette.code_bg}; color: {palette.code_text}; border: none; }}"
        )

    # ── content ───────────────────────────────────────────────────
    def set_code(self, code: str) -> None:
        self.setPlainText(code)
        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        self.setTextCursor(cursor)
        self._highlight_current_line()

    def clear_code(self) -> None:
        self.clear()

    # ── theme / font ──────────────────────────────────────────────
    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self._highlighter.set_palette(palette)
        self.setStyleSheet(
            f"QPlainTextEdit {{ background: {palette.code_bg}; color: {palette.code_text}; border: none; }}"
        )
        self._highlight_current_line()
        self._gutter.update()

    def _apply_font(self) -> None:
        font = monospace_font(self._font_px)
        self.setFont(font)
        self.setTabStopDistance(QFontMetricsF(font).horizontalAdvance(" ") * 4)
        self._gutter.setFont(monospace_font(max(self._font_px - 2, 9)))

    def zoom(self, delta: int) -> None:
        new_size = max(10, min(self._font_px + delta, 22))
        if new_size != self._font_px:
            self._font_px = new_size
            self._apply_font()
            self._update_gutter_width()

    # ── gutter ────────────────────────────────────────────────────
    def gutter_width(self) -> int:
        digits = max(2, len(str(max(1, self.blockCount()))))
        return 18 + self.fontMetrics().horizontalAdvance("9") * digits

    def _update_gutter_width(self) -> None:
        self.setViewportMargins(self.gutter_width(), 0, 0, 0)

    def _on_update_request(self, rect: QRect, dy: int) -> None:
        if dy:
            self._gutter.scroll(0, dy)
        else:
            self._gutter.update(0, rect.y(), self._gutter.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self._update_gutter_width()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        contents = self.contentsRect()
        self._gutter.setGeometry(
            QRect(contents.left(), contents.top(), self.gutter_width(), contents.height())
        )

    def paint_gutter(self, event) -> None:
        painter = QPainter(self._gutter)
        painter.fillRect(event.rect(), QColor(self._palette.code_bg))
        painter.setPen(QColor(self._palette.border))
        painter.drawLine(self._gutter.width() - 1, event.rect().top(), self._gutter.width() - 1, event.rect().bottom())

        painter.setPen(QColor(self._palette.code_gutter_text))
        painter.setFont(monospace_font(max(self._font_px - 2, 9)))

        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        offset = self.contentOffset()
        top = int(self.blockBoundingGeometry(block).translated(offset).top())
        bottom = top + int(self.blockBoundingRect(block).height())
        gutter_width = self._gutter.width()
        line_height = self.fontMetrics().height()

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                painter.drawText(
                    0,
                    top,
                    gutter_width - 10,
                    line_height,
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                    str(block_number + 1),
                )
            block = block.next()
            top = bottom
            bottom = top + int(self.blockBoundingRect(block).height())
            block_number += 1
        painter.end()

    def _highlight_current_line(self) -> None:
        selection = QTextEdit.ExtraSelection()
        fmt = QTextCharFormat()
        fmt.setBackground(QColor(self._palette.code_current_line))
        fmt.setProperty(QTextFormat.Property.FullWidthSelection, True)
        selection.format = fmt
        selection.cursor = self.textCursor()
        selection.cursor.clearSelection()
        self.setExtraSelections([selection])

    # ── interaction ───────────────────────────────────────────────
    def wheelEvent(self, event) -> None:  # noqa: N802
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.zoom(1 if event.angleDelta().y() > 0 else -1)
            event.accept()
            return
        super().wheelEvent(event)
