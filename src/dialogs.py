"""Modal dialogs (run confirmation and unexpected-error reporter)."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from . import i18n
from .data import Script
from .theme import Palette
from .widgets.common import Callout, TextIconButton, font_with_size


class RunDialog(QDialog):
    """Asks for confirmation before launching a script, with a risk gate."""

    review_requested = pyqtSignal()

    def __init__(self, script: Script, palette: Palette, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._script = script
        self._palette = palette
        self.setWindowTitle(i18n.t("dialog.run.title"))
        self.setModal(True)
        self.setMinimumWidth(470)
        self.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)
        self._build()

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(12)

        title = QLabel(self._script.title, self)
        title.setFont(font_with_size(self.font(), 16, title.font().weight()))
        title.setStyleSheet(f"color: {self._palette.text}; font-weight: bold;")
        layout.addWidget(title)

        body = QLabel(i18n.t("dialog.run.body", title=self._script.title), self)
        body.setWordWrap(True)
        body.setStyleSheet(f"color: {self._palette.text_muted}; font-size: 12px;")
        layout.addWidget(body)

        path = QLabel(self._script.abs_path, self)
        path.setWordWrap(True)
        path.setStyleSheet(
            f"color: {self._palette.text_dim}; font-size: 11px; "
            f"background: {self._palette.surface_2}; border-radius: 6px; padding: 7px 9px;"
        )
        layout.addWidget(path)

        if self._script.flags.get("downloads"):
            download = Callout(self._palette, self)
            download.set_text(i18n.t("dialog.run.downloads"))
            layout.addWidget(download)

        self._ack: Optional[QCheckBox] = None
        self._restore: Optional[QCheckBox] = None
        if self._script.risk == "High":
            warning = Callout(self._palette, self)
            warning.set_text(i18n.t("dialog.run.high"))
            layout.addWidget(warning)

            self._restore = QCheckBox(i18n.t("dialog.run.restore"), self)
            self._restore.setChecked(True)
            layout.addWidget(self._restore)

            self._ack = QCheckBox(i18n.t("dialog.run.ack"), self)
            self._ack.setChecked(False)
            self._ack.toggled.connect(self._on_ack_toggled)
            layout.addWidget(self._ack)

        buttons = QHBoxLayout()
        buttons.setSpacing(8)

        self._review_btn = TextIconButton(
            i18n.t("dialog.run.review"),
            "code",
            self._palette,
            variant="ghost",
            color_token="text_muted",
            icon_size=14,
        )
        self._review_btn.clicked.connect(self._on_review)
        buttons.addWidget(self._review_btn)
        buttons.addStretch(1)

        self._cancel_btn = QPushButton(i18n.t("dialog.run.cancel"), self)
        self._cancel_btn.setProperty("variant", "subtle")
        self._cancel_btn.clicked.connect(self.reject)
        buttons.addWidget(self._cancel_btn)

        self._run_btn = QPushButton(i18n.t("dialog.run.confirm"), self)
        self._run_btn.setProperty("variant", "primary")
        self._run_btn.setDefault(True)
        self._run_btn.setEnabled(self._ack is None or self._ack.isChecked())
        self._run_btn.clicked.connect(self.accept)
        buttons.addWidget(self._run_btn)

        layout.addLayout(buttons)

    @property
    def restore_point(self) -> bool:
        """Whether a restore point must be created before the script runs."""
        return self._restore is not None and self._restore.isChecked()

    def _on_ack_toggled(self, checked: bool) -> None:
        self._run_btn.setEnabled(checked)

    def _on_review(self) -> None:
        self.review_requested.emit()
        self.reject()


class ErrorDialog(QDialog):
    """Shows an unhandled exception with a copyable traceback."""

    def __init__(self, summary: str, details: str, palette: Palette, parent=None):
        super().__init__(parent)
        self._palette = palette
        self.setWindowTitle(i18n.t("dialog.error.title"))
        self.setMinimumWidth(560)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(11)

        title = QLabel(i18n.t("dialog.error.title"), self)
        title.setFont(font_with_size(self.font(), 16, title.font().weight()))
        title.setStyleSheet(f"color: {palette.text}; font-weight: bold;")
        layout.addWidget(title)

        body = QLabel(f"{i18n.t('dialog.error.body')}\n\n{summary}", self)
        body.setWordWrap(True)
        body.setStyleSheet(f"color: {palette.text_muted}; font-size: 12px;")
        layout.addWidget(body)

        view = QPlainTextEdit(details, self)
        view.setReadOnly(True)
        view.setFixedHeight(220)
        view.setStyleSheet(
            f"QPlainTextEdit {{ background: {palette.code_bg}; color: {palette.code_text};"
            f" border: 1px solid {palette.border}; border-radius: 8px; font-size: 11px; }}"
        )
        layout.addWidget(view)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        copy_btn = QPushButton(i18n.t("dialog.error.copy"), self)
        copy_btn.setProperty("variant", "subtle")
        copy_btn.clicked.connect(lambda: self._copy(details))
        buttons.addWidget(copy_btn)
        ok_btn = QPushButton(i18n.t("dialog.ok"), self)
        ok_btn.setProperty("variant", "primary")
        ok_btn.clicked.connect(self.accept)
        buttons.addWidget(ok_btn)
        layout.addLayout(buttons)

    @staticmethod
    def _copy(text: str) -> None:
        from PyQt6.QtWidgets import QApplication

        QApplication.clipboard().setText(text)
