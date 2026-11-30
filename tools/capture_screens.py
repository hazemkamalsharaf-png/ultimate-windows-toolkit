"""Render the application in several states and save PNG previews.

Screenshots are written to ``screenshots/``.  The tool also reports simple
image statistics so a blank or font-less render is obvious.

Usage:
    python tools/capture_screens.py [--output DIR]
"""

from __future__ import annotations

import argparse
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "windows")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PyQt6.QtGui import QImage  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from src.data import Library  # noqa: E402
from src.main_window import MainWindow  # noqa: E402
from src.settings import Settings  # noqa: E402
from src.widgets.sidebar import FAVORITES_KEY  # noqa: E402


def image_stats(path: str) -> tuple[int, float, int]:
    """Return (unique colours, mean luminance, edge-ish transitions)."""
    image = QImage(path)
    if image.isNull():
        return 0, 0.0, 0
    image = image.convertToFormat(QImage.Format.Format_RGB32)
    width, height = image.width(), image.height()
    colors: set[int] = set()
    total = 0
    count = 0
    transitions = 0
    previous = None
    step_x = max(1, width // 220)
    step_y = max(1, height // 160)
    for y in range(0, height, step_y):
        previous = None
        for x in range(0, width, step_x):
            pixel = image.pixel(x, y)
            colors.add(pixel)
            r, g, b = (pixel >> 16) & 0xFF, (pixel >> 8) & 0xFF, pixel & 0xFF
            luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
            total += luminance
            count += 1
            if previous is not None and abs(luminance - previous) > 26:
                transitions += 1
            previous = luminance
    mean = total / count if count else 0.0
    return len(colors), mean, transitions


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=os.path.join(ROOT, "screenshots"))
    args = parser.parse_args()
    os.makedirs(args.output, exist_ok=True)

    app = QApplication(sys.argv[:1])
    app.setStyle("Fusion")

    library = Library(os.path.join(ROOT, "data"), os.path.join(ROOT, "metadata.json"))
    settings = Settings(os.path.join(args.output, "_capture.ini"))
    settings.clear()
    settings.theme = "dark"
    settings.language = "ar"

    window = MainWindow(library, settings)
    window.move(-6000, -6000)
    window.resize(1400, 880)
    window.show()
    app.processEvents()

    captured: list[tuple[str, str]] = []

    def shot(name: str, description: str) -> None:
        app.processEvents()
        window.repaint()
        app.processEvents()
        path = os.path.join(args.output, name)
        pixmap = window.grab()
        pixmap.save(path, "PNG")
        colors, mean, transitions = image_stats(path)
        captured.append((name, f"{description} | {pixmap.width()}x{pixmap.height()} "
                                f"colours={colors} mean={mean:.1f} edges={transitions}"))
        if colors < 40 or transitions < 300:
            print(f"WARNING: {name} looks blank (colours={colors}, edges={transitions})")

    shot("01-overview-dark-ar.png", "Dark theme, Arabic UI, full catalogue")

    high = next(script for script in library.scripts if script.risk == "High")
    window._open_script(high)
    app.processEvents()
    shot("02-detail-dark-ar.png", "Dark theme, detail drawer with risk warning")

    window._detail.focus_code()
    app.processEvents()
    shot("03-code-dark-ar.png", "Dark theme, code tab with syntax highlighting")
    window._close_detail()

    window._on_search_text("gpu")
    window._refresh()
    app.processEvents()
    shot("04-search-dark-ar.png", "Dark theme, live search results")
    window._clear_filters()

    window._toggle_language()
    app.processEvents()
    shot("05-overview-dark-en.png", "Dark theme, English UI")

    window._toggle_language()
    window._toggle_theme()
    app.processEvents()
    low = next(script for script in library.scripts if script.risk == "Low")
    window._open_script(low)
    app.processEvents()
    shot("06-detail-light-ar.png", "Light theme, detail overview")
    window._close_detail()

    window._on_navigate(FAVORITES_KEY)
    app.processEvents()
    shot("07-favorites-empty.png", "Favorites empty state")
    window._on_navigate("all")
    window._toggle_theme()
    window._toggle_theme()
    app.processEvents()

    window.close()
    os.remove(os.path.join(args.output, "_capture.ini"))

    print(f"\nSaved {len(captured)} screenshots to {args.output}:")
    for name, info in captured:
        print(f"  {name}: {info}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
