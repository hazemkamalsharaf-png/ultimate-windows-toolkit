"""Main window: wires the header, sidebar, card grid and detail drawer together."""

from __future__ import annotations

import os
import sys
from typing import Optional

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QGuiApplication, QIcon, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from . import actions, i18n
from .data import Library, Script
from .dialogs import RunDialog
from .settings import Settings
from .theme import (
    DETAIL_WIDTH,
    FOOTER_HEIGHT,
    SIDEBAR_WIDTH,
    build_stylesheet,
    get_palette,
)
from .widgets.card_grid import CardGrid
from .widgets.common import Toast
from .widgets.detail_panel import DetailPanel
from .widgets.header import HeaderBar
from .widgets.sidebar import ALL_KEY, FAVORITES_KEY, Sidebar
from .widgets.toolbar import FilterBar

APP_VERSION = "2.1"


class MainWindow(QMainWindow):
    """The application shell."""

    def __init__(self, library: Library, settings: Settings):
        super().__init__()
        self.library = library
        self.settings = settings
        i18n.set_language(settings.language)

        self.palette_tokens = get_palette(settings.theme)
        self._toasts: list[Toast] = []
        self._query = ""
        self._shown = 0
        self._section: Optional[str] = settings.section
        if self._section not in library.sections:
            self._section = None
        self._favorites: set[str] = {
            path for path in settings.favorites if library.find(path) is not None
        }
        self._selected: Optional[str] = None
        self._detail_width = float(DETAIL_WIDTH)

        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(110)
        self._search_timer.timeout.connect(self._refresh)

        self._build_ui()
        self._wire_signals()
        self._install_shortcuts()
        self._apply_theme()
        self._apply_language()
        self._restore_window_state()

        self._sidebar.set_active(self._active_key())
        self._filter_bar.set_state(
            risks=set(settings.risks),
            favorites_only=settings.favorites_only,
            sort=settings.sort,
        )
        self._refresh(reset_scroll=True)

    # ─────────────────────────────────────────────────────────────
    #  Construction
    # ─────────────────────────────────────────────────────────────
    def _build_ui(self) -> None:
        self.setWindowTitle(i18n.t("app.title"))
        self.setMinimumSize(1080, 700)
        self.resize(1400, 880)
        icon_path = os.path.join(actions.project_root(), "assets", "icon.png")
        if os.path.isfile(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        central = QWidget(self)
        central.setObjectName("Root")
        central.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._header = HeaderBar(self.palette_tokens, self)
        root.addWidget(self._header)

        body = QWidget(central)
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        self._sidebar = Sidebar(self.palette_tokens, body)
        self._sidebar.setFixedWidth(SIDEBAR_WIDTH)
        body_layout.addWidget(self._sidebar)

        self._splitter = QSplitter(Qt.Orientation.Horizontal, body)
        self._splitter.setChildrenCollapsible(False)
        self._splitter.setHandleWidth(1)

        content = QWidget(self._splitter)
        content.setObjectName("ContentArea")
        content.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        self._filter_bar = FilterBar(self.palette_tokens, content)
        self._grid = CardGrid(self.palette_tokens, content)
        content_layout.addWidget(self._filter_bar)
        content_layout.addWidget(self._grid, 1)
        self._splitter.addWidget(content)

        self._detail = DetailPanel(self.palette_tokens, self._splitter)
        self._detail.hide()
        self._splitter.addWidget(self._detail)
        self._splitter.setStretchFactor(0, 1)
        self._splitter.setStretchFactor(1, 0)
        body_layout.addWidget(self._splitter, 1)

        root.addWidget(body, 1)

        footer = QWidget(central)
        footer.setObjectName("FooterBar")
        footer.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        footer.setFixedHeight(FOOTER_HEIGHT)
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(14, 0, 14, 0)
        footer_layout.setSpacing(12)

        self._footer_source = QLabel(footer)
        self._footer_source.setProperty("role", "dim")
        self._footer_source.setStyleSheet(
            f"color: {self.palette_tokens.text_dim}; font-size: 11px;"
        )
        footer_layout.addWidget(self._footer_source, 1)

        self._footer_hint = QLabel(footer)
        self._footer_hint.setStyleSheet(f"color: {self.palette_tokens.text_dim}; font-size: 11px;")
        footer_layout.addWidget(self._footer_hint, 0)

        self._footer_version = QLabel(footer)
        self._footer_version.setStyleSheet(
            f"color: {self.palette_tokens.text_dim}; font-size: 11px;"
        )
        footer_layout.addWidget(self._footer_version, 0)
        root.addWidget(footer)

    def _wire_signals(self) -> None:
        self._header.search_changed.connect(self._on_search_text)
        self._header.theme_toggled.connect(self._toggle_theme)
        self._header.language_toggled.connect(self._toggle_language)
        self._header.sidebar_toggled.connect(self._toggle_sidebar)

        self._sidebar.navigate.connect(self._on_navigate)

        self._filter_bar.filters_changed.connect(self._on_filters_changed)
        self._filter_bar.sort_changed.connect(self._on_sort_changed)

        self._grid.script_clicked.connect(self._open_script)
        self._grid.favorite_toggled.connect(self._on_favorite_toggled)
        self._grid.clear_requested.connect(self._clear_filters)

        self._detail.closed.connect(self._close_detail)
        self._detail.run_requested.connect(self._run_script)
        self._detail.copy_requested.connect(self._copy_script)
        self._detail.save_requested.connect(self._save_script)
        self._detail.folder_requested.connect(self._reveal_script)

    def _install_shortcuts(self) -> None:
        def bind(sequence: str, slot) -> QShortcut:
            shortcut = QShortcut(QKeySequence(sequence), self)
            shortcut.setContext(Qt.ShortcutContext.WindowShortcut)
            shortcut.activated.connect(slot)
            return shortcut

        bind("Ctrl+F", self._header.focus_search)
        bind("Ctrl+B", self._toggle_sidebar)
        bind("Escape", self._on_escape)
        bind("Ctrl+Shift+F", self._focus_favorites)
        for index, section in enumerate(i18n.SECTION_ORDER):
            bind(f"Ctrl+{index + 1}", lambda key=section: self._on_navigate(key))

    # ─────────────────────────────────────────────────────────────
    #  Theme & language
    # ─────────────────────────────────────────────────────────────
    def _apply_theme(self) -> None:
        palette = self.palette_tokens
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(build_stylesheet(palette))

        self._header.set_palette(palette)
        self._sidebar.set_palette(palette)
        self._filter_bar.set_palette(palette)
        self._grid.set_palette(palette)
        self._detail.set_palette(palette)
        self._header.set_theme(palette.is_dark)

        for label in (self._footer_source, self._footer_hint, self._footer_version):
            label.setStyleSheet(f"color: {palette.text_dim}; font-size: 11px;")
        for toast in self._toasts:
            toast.set_palette(palette)

        self._apply_titlebar()
        self.update()

    def _apply_language(self) -> None:
        i18n.set_language(self.settings.language)
        app = QApplication.instance()
        if app is not None:
            app.setLayoutDirection(
                Qt.LayoutDirection.RightToLeft if i18n.is_rtl() else Qt.LayoutDirection.LeftToRight
            )
        self.setWindowTitle(i18n.t("app.title"))
        self._header.retranslate()
        self._sidebar.retranslate()
        self._filter_bar.retranslate()
        self._grid.retranslate()
        self._detail.retranslate()
        self._update_heading()
        self._update_footer()

    def _toggle_theme(self) -> None:
        self.palette_tokens = get_palette("light" if self.palette_tokens.is_dark else "dark")
        self.settings.theme = self.palette_tokens.name
        self._apply_theme()

    def _toggle_language(self) -> None:
        self.settings.language = "en" if i18n.current_language() == "ar" else "ar"
        self._apply_language()
        self._layout_toasts()

    def _toggle_sidebar(self) -> None:
        visible = not self._sidebar.isVisible()
        self._sidebar.setVisible(visible)
        self.settings.sidebar_visible = visible

    # ─────────────────────────────────────────────────────────────
    #  Filtering
    # ─────────────────────────────────────────────────────────────
    def _active_key(self) -> str:
        if self._filter_bar.favorites_only() and self._section is None:
            return FAVORITES_KEY
        if self._section:
            return self._section
        return ALL_KEY

    def _refresh(self, *, reset_scroll: bool = True) -> None:
        scripts = self.library.query(
            self._query,
            section=self._section,
            risks=self._filter_bar.risks(),
            favorites_only=self._filter_bar.favorites_only(),
            favorites=self._favorites,
            sort=self._filter_bar.sort_key(),
        )
        self._shown = len(scripts)
        self._grid.set_scripts(scripts, reset_scroll=reset_scroll)
        self._grid.set_favorites(self._favorites)

        if self._selected and not any(s.rel_path == self._selected for s in scripts):
            self._selected = None
        self._grid.set_selected(self._selected)

        self._filter_bar.set_counts(len(scripts), self.library.total)
        self._sidebar.set_section_counts(
            {section: self.library.section_count(section) for section in self.library.sections}
        )
        self._sidebar.set_total_count(self.library.total)
        self._sidebar.set_favorites_count(len(self._favorites))
        self._sidebar.set_active(self._active_key())
        self._update_heading()
        self._update_footer()

    def _on_search_text(self, text: str) -> None:
        self._query = text.strip()
        self._search_timer.start()

    def _on_filters_changed(self) -> None:
        self.settings.risks = sorted(self._filter_bar.risks())
        self.settings.favorites_only = self._filter_bar.favorites_only()
        self._refresh(reset_scroll=True)

    def _on_sort_changed(self, key: str) -> None:
        self.settings.sort = key
        self._refresh(reset_scroll=True)

    def _on_navigate(self, key: str) -> None:
        if key == FAVORITES_KEY:
            self._section = None
            self.settings.section = None
            self._filter_bar.set_state(
                risks=self._filter_bar.risks(),
                favorites_only=True,
                sort=self._filter_bar.sort_key(),
            )
            self.settings.favorites_only = True
        elif key == ALL_KEY:
            if self._filter_bar.favorites_only():
                self._filter_bar.set_state(
                    risks=self._filter_bar.risks(),
                    favorites_only=False,
                    sort=self._filter_bar.sort_key(),
                )
                self.settings.favorites_only = False
            self._section = None
            self.settings.section = None
        else:
            self._section = key
            self.settings.section = key
            if self._filter_bar.favorites_only():
                self._filter_bar.set_state(
                    risks=self._filter_bar.risks(),
                    favorites_only=False,
                    sort=self._filter_bar.sort_key(),
                )
                self.settings.favorites_only = False
        self._sidebar.set_active(key)
        self._refresh(reset_scroll=True)

    def _clear_filters(self) -> None:
        self._section = None
        self.settings.section = None
        self._query = ""
        self._header.search.set_text("")
        self._filter_bar.set_state(
            risks=set(), favorites_only=False, sort=self._filter_bar.sort_key()
        )
        self.settings.risks = []
        self.settings.favorites_only = False
        self._sidebar.set_active(ALL_KEY)
        self._refresh(reset_scroll=True)

    def _focus_favorites(self) -> None:
        self._on_navigate(FAVORITES_KEY)

    def _update_heading(self) -> None:
        if self._query:
            title = i18n.t("search.results", n=self._shown)
            subtitle = f"“{self._query}”"
        elif self._section:
            title = i18n.section_label(self._section)
            subtitle = i18n.section_description(self._section)
        elif self._filter_bar.favorites_only():
            title = i18n.t("nav.favorites")
            subtitle = i18n.t("count.scripts", n=len(self._favorites))
        else:
            title = i18n.t("nav.all")
            subtitle = i18n.t("app.subtitle_counts", scripts=self.library.total, sections=len(self.library.sections))
        self._filter_bar.set_heading(title, subtitle)

    def _update_footer(self) -> None:
        source = self.library.data_dir
        display = source if len(source) <= 54 else "…" + source[-52:]
        self._footer_source.setText(i18n.t("footer.source", dir=display))
        self._footer_source.setToolTip(source)
        shown = f"{self._shown}/{self.library.total}"
        self._footer_hint.setText(f"{shown}  ·  {i18n.t('footer.shortcuts')}")
        self._footer_version.setText(i18n.t("footer.version", v=APP_VERSION))
        self._sidebar.set_footer(i18n.t("footer.version", v=APP_VERSION))

    # ─────────────────────────────────────────────────────────────
    #  Selection & detail drawer
    # ─────────────────────────────────────────────────────────────
    def _open_script(self, script: Script) -> None:
        self._selected = script.rel_path
        self._grid.set_selected(self._selected)
        self._detail.show_script(script)
        if not self._detail.isVisible():
            self._detail.show()
            total = self._splitter.width()
            detail_width = int(self._detail_width)
            self._splitter.setSizes([max(total - detail_width, 480), detail_width])
        self._detail.setFocus()
        self._update_footer()

    def _close_detail(self) -> None:
        if self._detail.isVisible():
            sizes = self._splitter.sizes()
            if len(sizes) > 1 and sizes[1] > 0:
                self._detail_width = float(sizes[1])
        self._selected = None
        self._grid.set_selected(None)
        self._detail.reset_view()
        self._detail.hide()
        self._update_footer()

    def _on_escape(self) -> None:
        if self._detail.isVisible():
            self._close_detail()
        elif self._header.search.text():
            self._header.search.clear()

    # ─────────────────────────────────────────────────────────────
    #  Script actions
    # ─────────────────────────────────────────────────────────────
    def _run_script(self, script: Script) -> None:
        dialog = RunDialog(script, self.palette_tokens, self)
        dialog.review_requested.connect(lambda: self._show_code(script))
        if dialog.exec() == QDialog.DialogCode.Accepted:
            ok, error = actions.launch_script(script, dialog.restore_point)
            if ok:
                self._toast(i18n.t("toast.run"), "success")
            else:
                self._toast(f"{i18n.t('toast.run_failed')}: {error}", "error", 4200)

    def _show_code(self, script: Script) -> None:
        self._open_script(script)
        self._detail.focus_code()

    def _copy_script(self, script: Script) -> None:
        clipboard = QApplication.clipboard()
        if clipboard is None:
            self._toast(i18n.t("toast.copy_failed"), "error")
            return
        clipboard.setText(script.code)
        self._toast(i18n.t("toast.copied"), "success", 1800)

    def _save_script(self, script: Script) -> None:
        destination, _selected_filter = QFileDialog.getSaveFileName(
            self,
            i18n.t("dialog.save.title"),
            actions.default_save_path(script),
            i18n.t("dialog.save.filter"),
        )
        if not destination:
            return
        ok, result = actions.save_copy(script, destination)
        if ok:
            self._toast(i18n.t("toast.saved", path=os.path.basename(result)), "success")
        else:
            self._toast(result, "error", 4200)

    def _reveal_script(self, script: Script) -> None:
        ok, error = actions.reveal_in_explorer(script.abs_path)
        if not ok:
            self._toast(f"{i18n.t('toast.open_failed')}: {error}", "error", 4200)

    def _on_favorite_toggled(self, rel_path: str, favorite: bool) -> None:
        if favorite:
            self._favorites.add(rel_path)
            self._toast(i18n.t("toast.favorite.added"), "success", 1600)
        else:
            self._favorites.discard(rel_path)
            self._toast(i18n.t("toast.favorite.removed"), "info", 1600)
        self.settings.favorites = sorted(self._favorites)
        self._sidebar.set_favorites_count(len(self._favorites))
        self._grid.set_favorites(self._favorites)
        if self._filter_bar.favorites_only():
            self._refresh(reset_scroll=False)
        else:
            self._update_heading()

    # ─────────────────────────────────────────────────────────────
    #  Toasts
    # ─────────────────────────────────────────────────────────────
    def _toast(self, text: str, kind: str = "info", timeout: int = 2600) -> None:
        toast = Toast(self, text, self.palette_tokens, kind, timeout, on_close=self._remove_toast)
        self._toasts.append(toast)
        toast.popup()
        self._layout_toasts()

    def _remove_toast(self, toast: Toast) -> None:
        if toast in self._toasts:
            self._toasts.remove(toast)
        self._layout_toasts()

    def _layout_toasts(self) -> None:
        visible = [toast for toast in self._toasts if toast.isVisible()]
        y = self.height() - FOOTER_HEIGHT - 14
        for toast in reversed(visible):
            y -= toast.height()
            x = 16 if i18n.is_rtl() else self.width() - toast.width() - 16
            toast.move(x, y)
            y -= 8

    # ─────────────────────────────────────────────────────────────
    #  Window state & native chrome
    # ─────────────────────────────────────────────────────────────
    def _restore_window_state(self) -> None:
        geometry = self.settings.geometry
        restored = bool(geometry) and self.restoreGeometry(geometry)
        if restored:
            frame = self.frameGeometry()
            if not any(
                screen.availableGeometry().intersects(frame)
                for screen in QGuiApplication.screens()
            ):
                restored = False
        if not restored:
            screen = QGuiApplication.primaryScreen()
            if screen is not None:
                available = screen.availableGeometry()
                width = min(1400, int(available.width() * 0.86))
                height = min(880, int(available.height() * 0.86))
                self.resize(width, height)
                self.move(
                    available.center().x() - width // 2,
                    available.center().y() - height // 2,
                )

        splitter_state = self.settings.splitter_state
        if splitter_state:
            self._splitter.restoreState(splitter_state)
        self._sidebar.setVisible(self.settings.sidebar_visible)

    def _save_window_state(self) -> None:
        self.settings.geometry = self.saveGeometry()
        self.settings.splitter_state = self._splitter.saveState()
        self.settings.sidebar_visible = self._sidebar.isVisible()
        self.settings.theme = self.palette_tokens.name
        self.settings.language = i18n.current_language()
        self.settings.section = self._section
        self.settings.favorites_only = self._filter_bar.favorites_only()
        self.settings.risks = sorted(self._filter_bar.risks())
        self.settings.sort = self._filter_bar.sort_key()
        self.settings.favorites = sorted(self._favorites)
        self.settings.sync()

    def _apply_titlebar(self) -> None:
        if sys.platform != "win32":
            return
        try:
            import ctypes

            hwnd = int(self.winId())
            dark = 1 if self.palette_tokens.is_dark else 0
            for attribute in (20, 19):
                value = ctypes.c_int(dark)
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)
                )
        except (OSError, AttributeError, ValueError):
            pass

    # ─────────────────────────────────────────────────────────────
    #  Qt events
    # ─────────────────────────────────────────────────────────────
    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self._apply_titlebar()
        self._layout_toasts()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._layout_toasts()

    def closeEvent(self, event) -> None:  # noqa: N802
        self._save_window_state()
        super().closeEvent(event)
