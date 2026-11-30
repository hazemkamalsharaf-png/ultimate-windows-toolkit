"""Ultimate — Windows Scripts Toolkit.

Application entry point: sets up logging, high-DPI, the crash reporter and the
main window.
"""

from __future__ import annotations

import argparse
import ctypes
import logging
import logging.handlers
import os
import sys
import traceback
from typing import Optional

from PyQt6.QtCore import Qt, qInstallMessageHandler
from PyQt6.QtGui import QFont, QFontDatabase, QIcon
from PyQt6.QtWidgets import QApplication, QMessageBox

from src import actions, i18n
from src.data import Library
from src.dialogs import ErrorDialog
from src.main_window import MainWindow
from src.settings import Settings
from src.theme import DARK, build_stylesheet, get_palette

APP_ID = "UltimateToolkit.UltimateScripts"
LOG_MAX_BYTES = 1_000_000
LOG_BACKUPS = 3


# ─────────────────────────────────────────────────────────────────────
#  Logging
# ─────────────────────────────────────────────────────────────────────

def log_path() -> str:
    directory = os.path.join(actions.writable_root(), "logs")
    os.makedirs(directory, exist_ok=True)
    return os.path.join(directory, "app.log")


def configure_logging(level: int = logging.INFO) -> str:
    path = log_path()
    handler = logging.handlers.RotatingFileHandler(
        path, maxBytes=LOG_MAX_BYTES, backupCount=LOG_BACKUPS, encoding="utf-8"
    )
    handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    )
    root = logging.getLogger()
    root.setLevel(level)
    root.addHandler(handler)
    return path


def install_qt_message_handler() -> None:
    """Route Qt warnings (including stylesheet errors) into the log file."""

    def handler(mode, context, message):
        level = logging.WARNING
        if mode.name in ("QtDebugMsg", "QtInfoMsg"):
            level = logging.INFO
        logging.getLogger("qt").log(level, "%s", message.strip())
        print(f"[qt] {message.strip()}", file=sys.stderr)

    qInstallMessageHandler(handler)


def _fatal_dialog(title: str, message: str) -> None:
    box = QMessageBox()
    box.setIcon(QMessageBox.Icon.Critical)
    box.setWindowTitle(title)
    box.setText(message)
    box.exec()


# ─────────────────────────────────────────────────────────────────────
#  Bootstrap
# ─────────────────────────────────────────────────────────────────────

def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="Ultimate",
        description="Ultimate — Windows Scripts Toolkit",
        add_help=True,
    )
    parser.add_argument("--data-dir", help="Folder containing the numbered script sections")
    parser.add_argument("--lang", choices=("ar", "en"), help="UI language")
    parser.add_argument("--theme", choices=("dark", "light"), help="UI theme")
    parser.add_argument(
        "--reset-settings", action="store_true", help="Forget saved window/filter state"
    )
    parser.add_argument("--debug", action="store_true", help="Verbose logging")
    return parser.parse_args(argv)


def pick_ui_font(app: QApplication) -> None:
    families = set(QFontDatabase.families())
    for candidate in ("Segoe UI Variable Text", "Segoe UI", "Tahoma", "DejaVu Sans"):
        if candidate in families:
            font = QFont(candidate)
            font.setPixelSize(13)
            app.setFont(font)
            return


def set_windows_app_id() -> None:
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except (AttributeError, OSError):
        pass


def run(argv: Optional[list[str]] = None) -> int:
    args = parse_args(list(argv if argv is not None else sys.argv[1:]))

    log_file = configure_logging(logging.DEBUG if args.debug else logging.INFO)
    install_qt_message_handler()
    logger = logging.getLogger("main")
    logger.info("Starting Ultimate %s", "GUI")

    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Ultimate Scripts")
    app.setApplicationDisplayName("Ultimate Scripts")
    app.setOrganizationName("UltimateToolkit")
    app.setStyle("Fusion")
    pick_ui_font(app)
    set_windows_app_id()

    icon_path = os.path.join(actions.project_root(), "assets", "icon.png")
    if os.path.isfile(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    settings = Settings()
    if args.reset_settings:
        settings.clear()
    if args.lang:
        settings.language = args.lang
    if args.theme:
        settings.theme = args.theme
    i18n.set_language(settings.language)

    app.setStyleSheet(build_stylesheet(get_palette(settings.theme)))

    # ── locate scripts ────────────────────────────────────────────
    try:
        data_dir = args.data_dir or actions.find_data_dir()
        library = Library(data_dir)
    except FileNotFoundError as exc:
        logger.error("Scripts folder not found: %s", exc)
        _fatal_dialog("Ultimate", str(exc))
        return 1
    except Exception as exc:  # noqa: BLE001 - fail gracefully on corrupt data
        logger.exception("Failed to load the script library")
        _fatal_dialog(
            i18n.t("dialog.error.title"),
            f"{i18n.t('dialog.error.body')}\n\n{exc}\n\n{i18n.t('dialog.error.log')}: {log_file}",
        )
        return 1

    logger.info("Library loaded: %d scripts in %d sections from %s",
                library.total, len(library.sections), data_dir)
    for warning in library.metadata_warnings:
        logger.warning("metadata: %s", warning)

    window = MainWindow(library, settings)

    # ── crash reporter ────────────────────────────────────────────
    def excepthook(exc_type, exc_value, exc_tb):
        text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        logger.error("Unhandled exception:\n%s", text)
        try:
            dialog = ErrorDialog(
                f"{exc_type.__name__}: {exc_value}",
                f"{text}\n\n{i18n.t('dialog.error.log')}: {log_file}",
                getattr(window, "palette_tokens", DARK),
                window,
            )
            dialog.exec()
        except Exception:  # noqa: BLE001 - never crash the crash handler
            print(text, file=sys.stderr)

    sys.excepthook = excepthook

    window.show()
    exit_code = app.exec()
    logger.info("Exiting with code %s", exit_code)
    return exit_code


def main() -> None:
    sys.exit(run())


if __name__ == "__main__":
    main()
