"""Right-hand detail drawer: overview, metadata and the script source."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .. import i18n
from ..data import Script, human_mtime, human_size
from ..theme import Palette
from .code_view import CodeView
from .common import (
    Callout,
    Divider,
    IconButton,
    RiskPill,
    SegmentedControl,
    TagChip,
    TextIconButton,
    font_with_size,
)


def _clear_layout(layout) -> None:
    """Remove every item and destroy its widget immediately.

    ``deleteLater`` alone leaves the widget visible until the event loop runs,
    which made the previous script's tags and output lines paint over the new
    ones — so hide and unparent first.
    """
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.hide()
            widget.setParent(None)
            widget.deleteLater()


class DetailPanel(QWidget):
    """Full detail view for one script with an Overview / Code switch."""

    closed = pyqtSignal()
    run_requested = pyqtSignal(object)
    copy_requested = pyqtSignal(object)
    save_requested = pyqtSignal(object)
    folder_requested = pyqtSignal(object)

    def __init__(self, palette: Palette, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._palette = palette
        self._script: Optional[Script] = None
        self._detail_values: dict[str, QLabel] = {}
        self.setObjectName("DetailPanel")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setMinimumWidth(400)
        self._build()
        self.clear()

    # ── construction ──────────────────────────────────────────────
    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QWidget(self)
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(18, 13, 14, 11)
        header_layout.setSpacing(5)

        top = QHBoxLayout()
        top.setSpacing(8)
        self._eyebrow = QLabel(self)
        self._eyebrow.setStyleSheet(
            f"color: {self._palette.text_dim}; font-size: 10px; font-weight: bold;"
        )
        top.addWidget(self._eyebrow, 1)
        self._close_btn = IconButton(
            "x",
            self._palette,
            color_token="text_muted",
            size=15,
            button_size=28,
            tooltip=i18n.t("detail.close"),
        )
        self._close_btn.clicked.connect(self.closed.emit)
        top.addWidget(self._close_btn)
        header_layout.addLayout(top)

        self._title = QLabel(self)
        self._title.setWordWrap(True)
        self._title.setFont(font_with_size(self.font(), 18, self._title.font().weight()))
        self._title.setStyleSheet(f"color: {self._palette.text}; font-weight: bold;")
        self._title.setAlignment(Qt.AlignmentFlag.AlignLeading | Qt.AlignmentFlag.AlignTop)
        header_layout.addWidget(self._title)

        meta = QHBoxLayout()
        meta.setSpacing(8)
        self._risk = RiskPill(self._palette, "Medium")
        meta.addWidget(self._risk)
        self._meta_label = QLabel(self)
        self._meta_label.setStyleSheet(f"color: {self._palette.text_dim}; font-size: 11px;")
        meta.addWidget(self._meta_label, 1)
        header_layout.addLayout(meta)

        layout.addWidget(header)
        layout.addWidget(Divider(self._palette))

        actions = QWidget(self)
        actions_layout = QHBoxLayout(actions)
        actions_layout.setContentsMargins(18, 11, 18, 10)
        actions_layout.setSpacing(7)

        self._run_btn = TextIconButton(
            "",
            "play",
            self._palette,
            variant="primary",
            color_token="accent_text",
            icon_size=14,
        )
        self._run_btn.setFixedHeight(34)
        self._run_btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._run_btn.clicked.connect(self._emit_run)
        actions_layout.addWidget(self._run_btn, 1)

        self._copy_btn = TextIconButton(
            "", "copy", self._palette, variant="subtle", color_token="text_muted", icon_size=14
        )
        self._copy_btn.setFixedHeight(34)
        self._copy_btn.clicked.connect(self._emit_copy)
        actions_layout.addWidget(self._copy_btn)

        self._save_btn = TextIconButton(
            "", "download", self._palette, variant="subtle", color_token="text_muted", icon_size=14
        )
        self._save_btn.setFixedHeight(34)
        self._save_btn.clicked.connect(self._emit_save)
        actions_layout.addWidget(self._save_btn)

        self._folder_btn = IconButton(
            "folder",
            self._palette,
            color_token="text_muted",
            size=15,
            button_size=34,
            tooltip=i18n.t("detail.action.folder"),
        )
        self._folder_btn.setProperty("variant", "subtle")
        self._folder_btn.clicked.connect(self._emit_folder)
        actions_layout.addWidget(self._folder_btn)

        layout.addWidget(actions)

        tabs = QWidget(self)
        tabs_layout = QHBoxLayout(tabs)
        tabs_layout.setContentsMargins(18, 0, 18, 8)
        tabs_layout.setSpacing(10)
        self._segments = SegmentedControl(
            [i18n.t("detail.tab.overview"), i18n.t("detail.tab.code")],
            self._palette,
            icon_names=["book", "code"],
        )
        self._segments.changed.connect(self._on_tab_changed)
        tabs_layout.addWidget(self._segments)
        tabs_layout.addStretch(1)
        self._line_count = QLabel(self)
        self._line_count.setStyleSheet(f"color: {self._palette.text_dim}; font-size: 11px;")
        tabs_layout.addWidget(self._line_count)
        layout.addWidget(tabs)

        self._stack = QStackedWidget(self)
        self._stack.setObjectName("DetailStack")
        self._stack.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._stack.addWidget(self._build_overview())
        self._code = CodeView(self._palette, self)
        self._stack.addWidget(self._code)
        layout.addWidget(self._stack, 1)

    def _build_overview(self) -> QWidget:
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        content = QWidget()
        content.setObjectName("DetailScrollBody")
        content.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(18, 6, 18, 20)
        content_layout.setSpacing(13)

        self._desc = QLabel(content)
        self._desc.setWordWrap(True)
        self._desc.setFont(font_with_size(self.font(), 13))
        self._desc.setStyleSheet(f"color: {self._palette.text_muted};")
        self._desc.setAlignment(Qt.AlignmentFlag.AlignLeading | Qt.AlignmentFlag.AlignTop)
        self._desc.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        content_layout.addWidget(self._desc)

        self._callout = Callout(self._palette, content)
        self._callout.hide()
        content_layout.addWidget(self._callout)

        self._notes = QLabel(content)
        self._notes.setWordWrap(True)
        self._notes.setStyleSheet(f"color: {self._palette.text_dim}; font-size: 11px;")
        content_layout.addWidget(self._notes)

        self._tags_title = self._make_eyebrow(i18n.t("detail.tags"))
        content_layout.addWidget(self._tags_title)
        self._tags_row = QHBoxLayout()
        self._tags_row.setSpacing(6)
        self._tags_row.addStretch(1)
        content_layout.addLayout(self._tags_row)

        self._outputs_title = self._make_eyebrow(i18n.t("detail.outputs"))
        content_layout.addWidget(self._outputs_title)
        self._outputs_box = QVBoxLayout()
        self._outputs_box.setContentsMargins(0, 0, 0, 0)
        self._outputs_box.setSpacing(5)
        content_layout.addLayout(self._outputs_box)

        content_layout.addWidget(Divider(self._palette))

        details_title = self._make_eyebrow(i18n.t("detail.details"))
        content_layout.addWidget(details_title)

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(7)
        grid.setColumnStretch(1, 1)
        self._details_title = details_title
        for row, key in enumerate(("section", "file", "size", "lines", "modified", "restart")):
            key_label = QLabel(content)
            key_label.setStyleSheet(f"color: {self._palette.text_dim}; font-size: 12px;")
            key_label.setMinimumWidth(84)
            value_label = QLabel(content)
            value_label.setStyleSheet(f"color: {self._palette.text}; font-size: 12px;")
            value_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            grid.addWidget(key_label, row, 0, Qt.AlignmentFlag.AlignTop)
            grid.addWidget(value_label, row, 1)
            self._detail_values[key] = value_label
            self._key_labels = getattr(self, "_key_labels", {})
            self._key_labels[key] = key_label
        content_layout.addLayout(grid)
        content_layout.addStretch(1)

        scroll.setWidget(content)
        self._overview_scroll = scroll
        return scroll

    def _make_eyebrow(self, text: str) -> QLabel:
        label = QLabel(text, self)
        label.setStyleSheet(
            f"color: {self._palette.text_dim}; font-size: 10px; font-weight: bold;"
        )
        return label

    # ── public API ────────────────────────────────────────────────
    @property
    def script(self) -> Optional[Script]:
        return self._script

    def show_script(self, script: Script) -> None:
        first_time = self._script is None
        self._script = script
        if first_time:
            self._segments.set_current(0)
            self._stack.setCurrentIndex(0)
        self._populate(script)

    def clear(self) -> None:
        self._script = None
        self._title.setText(i18n.t("detail.empty"))
        self._eyebrow.setText("")
        self._meta_label.setText("")
        self._risk.hide()
        self._desc.setText("")
        self._callout.hide()
        self._notes.setText("")
        self._line_count.setText("")
        self._code.clear_code()
        for key, label in self._detail_values.items():
            label.setText("—")
        for label in self._key_labels.values():
            label.setText("")
        _clear_layout(self._tags_row)
        _clear_layout(self._outputs_box)
        self._set_actions_enabled(False)
        self._update_section_visibility()

    def focus_code(self) -> None:
        self._segments.set_current(1)
        self._on_tab_changed(1)

    def reset_view(self) -> None:
        """Return to the overview tab (called when the drawer is closed)."""
        self._segments.set_current(0)
        self._on_tab_changed(0)

    # ── population ────────────────────────────────────────────────
    def _populate(self, script: Script) -> None:
        language = i18n.current_language()
        self._title.setText(script.title)
        self._title.setToolTip(script.title)
        self._eyebrow.setText(
            f"{i18n.section_label(script.section).upper()}  ·  {script.section_dir}"
        )
        self._risk.set_risk(script.risk)
        self._risk.show()
        self._meta_label.setText(
            f"{script.filename}  ·  {human_size(script.size)}"
        )
        self._desc.setText(script.description(language) or i18n.t("detail.no_description"))

        if script.risk == "High":
            self._callout.set_text(i18n.t("detail.risk.high"))
            self._callout.show()
        elif script.risk == "Medium":
            self._callout.set_text(i18n.t("detail.risk.medium"))
            self._callout.show()
        else:
            self._callout.set_text(i18n.t("detail.risk.low"))
            self._callout.hide()

        flags = script.flags
        notes = []
        if flags.get("admin"):
            notes.append(i18n.t("detail.admin_note"))
        if flags.get("internet"):
            notes.append(i18n.t("card.internet"))
        self._notes.setText(" · ".join(notes))
        self._notes.setVisible(bool(notes))

        counts = i18n.t("detail.lines_count", n=script.line_count)
        self._line_count.setText(counts)

        self._detail_values["section"].setText(i18n.section_label(script.section))
        self._detail_values["file"].setText(script.filename)
        self._detail_values["file"].setToolTip(script.abs_path)
        self._detail_values["size"].setText(human_size(script.size))
        self._detail_values["lines"].setText(str(script.line_count))
        self._detail_values["modified"].setText(human_mtime(script.mtime))
        restart = script.restart or flags.get("restart")
        self._detail_values["restart"].setText(
            i18n.t("detail.yes") if restart else i18n.t("detail.no")
        )
        for key, label in self._key_labels.items():
            label.setText(i18n.t(f"detail.{key}"))

        _clear_layout(self._tags_row)
        for tag in script.tags:
            self._tags_row.addWidget(TagChip(f"#{tag}", self._palette))
        self._tags_row.addStretch(1)

        self._tags_title.setVisible(bool(script.tags))
        for tag_widget in self._tag_widgets():
            tag_widget.setVisible(bool(script.tags))

        _clear_layout(self._outputs_box)
        outputs = script.output_lines[:12]
        for line in outputs:
            row = QLabel(f"•  {line}", self)
            row.setWordWrap(True)
            row.setStyleSheet(f"color: {self._palette.text_muted}; font-size: 12px;")
            row.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            row.setAlignment(Qt.AlignmentFlag.AlignLeading | Qt.AlignmentFlag.AlignTop)
            self._outputs_box.addWidget(row)
        remaining = len(script.output_lines) - len(outputs)
        if remaining > 0:
            more = QLabel(i18n.t("detail.outputs.more", n=remaining), self)
            more.setStyleSheet(f"color: {self._palette.text_dim}; font-size: 11px;")
            self._outputs_box.addWidget(more)
        self._outputs_title.setVisible(bool(script.output_lines))

        self._code.set_code(script.code)
        self._set_actions_enabled(True)
        self._overview_scroll.verticalScrollBar().setValue(0)

    def _tag_widgets(self) -> list[QWidget]:
        widgets = []
        for index in range(self._tags_row.count()):
            widget = self._tags_row.itemAt(index).widget()
            if widget is not None:
                widgets.append(widget)
        return widgets

    def _update_section_visibility(self) -> None:
        has_tags = bool(self._script and self._script.tags)
        self._tags_title.setVisible(has_tags)
        self._outputs_title.setVisible(bool(self._script and self._script.output_lines))

    def _set_actions_enabled(self, enabled: bool) -> None:
        for button in (self._run_btn, self._copy_btn, self._save_btn, self._folder_btn):
            button.setEnabled(enabled)

    def _on_tab_changed(self, index: int) -> None:
        self._stack.setCurrentIndex(index)

    # ── action relays ─────────────────────────────────────────────
    def _emit_run(self) -> None:
        if self._script:
            self.run_requested.emit(self._script)

    def _emit_copy(self) -> None:
        if self._script:
            self.copy_requested.emit(self._script)

    def _emit_save(self) -> None:
        if self._script:
            self.save_requested.emit(self._script)

    def _emit_folder(self) -> None:
        if self._script:
            self.folder_requested.emit(self._script)

    # ── theme / language ──────────────────────────────────────────
    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self._eyebrow.setStyleSheet(
            f"color: {palette.text_dim}; font-size: 10px; font-weight: bold;"
        )
        self._title.setStyleSheet(f"color: {palette.text}; font-weight: bold;")
        self._meta_label.setStyleSheet(f"color: {palette.text_dim}; font-size: 11px;")
        self._desc.setStyleSheet(f"color: {palette.text_muted};")
        self._notes.setStyleSheet(f"color: {palette.text_dim}; font-size: 11px;")
        self._line_count.setStyleSheet(f"color: {palette.text_dim}; font-size: 11px;")
        for label in self._key_labels.values():
            label.setStyleSheet(f"color: {palette.text_dim}; font-size: 12px;")
        for label in self._detail_values.values():
            label.setStyleSheet(f"color: {palette.text}; font-size: 12px;")
        for label in (self._tags_title, self._outputs_title, self._details_title):
            label.setStyleSheet(f"color: {palette.text_dim}; font-size: 10px; font-weight: bold;")
        self._risk.set_palette(palette)
        self._callout.set_palette(palette)
        self._close_btn.set_palette(palette)
        self._folder_btn.set_palette(palette)
        self._segments.set_palette(palette)
        self._code.set_palette(palette)
        self._run_btn.set_palette(palette)
        self._copy_btn.set_palette(palette)
        self._save_btn.set_palette(palette)
        for chip in self._tag_widgets():
            if isinstance(chip, TagChip):
                chip.set_palette(palette)

    def retranslate(self) -> None:
        self._segments.set_labels([i18n.t("detail.tab.overview"), i18n.t("detail.tab.code")])
        self._run_btn.setText(i18n.t("detail.action.run"))
        self._copy_btn.setText(i18n.t("detail.action.copy"))
        self._save_btn.setText(i18n.t("detail.action.save"))
        self._close_btn.setToolTip(i18n.t("detail.close"))
        self._folder_btn.setToolTip(i18n.t("detail.action.folder"))
        self._risk.retranslate()
        if self._script is not None:
            self._populate(self._script)
        else:
            self.clear()
