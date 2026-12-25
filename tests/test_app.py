"""Functional tests for the Ultimate GUI.

Run with:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import Qt, qInstallMessageHandler  # noqa: E402
from PyQt6.QtWidgets import QApplication, QWidget  # noqa: E402

from src import actions, i18n  # noqa: E402
from src.data import Library, normalize  # noqa: E402
from src.dialogs import RunDialog  # noqa: E402
from src.main_window import MainWindow  # noqa: E402
from src.settings import Settings  # noqa: E402
from src.theme import get_palette  # noqa: E402
from src.widgets.sidebar import ALL_KEY, FAVORITES_KEY  # noqa: E402

QT_MESSAGES: list[str] = []


def _qt_handler(mode, context, message: str) -> None:  # noqa: ANN001
    QT_MESSAGES.append(str(message))


class UltimateGuiTests(unittest.TestCase):
    """End-to-end checks against the real script library."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.temp_dir = tempfile.mkdtemp(prefix="ultimate-test-")
        cls.app = QApplication.instance() or QApplication([])
        qInstallMessageHandler(_qt_handler)

        cls.library = Library(
            os.path.join(ROOT, "data"),
            os.path.join(ROOT, "metadata.json"),
        )
        cls.settings = Settings(os.path.join(cls.temp_dir, "settings.ini"))
        cls.settings.clear()
        cls.window = MainWindow(cls.library, cls.settings)
        cls.window.show()
        # the offscreen platform reports a tiny virtual screen; force a
        # realistic desktop size so layout assertions are meaningful
        cls.window.resize(1400, 900)
        cls.app.processEvents()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.window.close()
        cls.app.processEvents()
        shutil.rmtree(cls.temp_dir, ignore_errors=True)

    def setUp(self) -> None:
        self.window._favorites.clear()
        self.window.settings.favorites = []
        self.window._header.search.set_text("")
        self.window._close_detail()
        self.window._on_navigate(ALL_KEY)
        self.window._query = ""
        self.window._refresh(reset_scroll=True)
        self.app.processEvents()

    # ── library ───────────────────────────────────────────────────
    def test_library_is_complete(self) -> None:
        self.assertEqual(self.library.total, 104)
        self.assertEqual(len(self.library.sections), 8)
        for script in self.library.scripts:
            with self.subTest(script=script.rel_path):
                self.assertTrue(script.title.strip())
                self.assertTrue(script.description_ar.strip())
                self.assertTrue(script.description_en.strip())
                self.assertIn(script.risk, ("Low", "Medium", "High"))
                self.assertTrue(script.tags)
                self.assertGreater(script.size, 0)
                self.assertTrue(script.code.strip())

    def test_natural_order_and_titles(self) -> None:
        first = self.library.scripts[0]
        self.assertEqual(first.title, "BIOS Check")
        self.assertEqual(first.section, "Check")

        windows = self.library.section_scripts("Windows")
        numbers = [script.number for script in windows]
        self.assertEqual(numbers, sorted(numbers))
        self.assertEqual(len(numbers), len(set(numbers)))

    def test_sections_match_folders(self) -> None:
        for section in self.library.sections:
            scripts = self.library.section_scripts(section)
            self.assertGreater(len(scripts), 0, section)
            for script in scripts:
                self.assertEqual(script.section, section)
                self.assertTrue(os.path.isfile(script.abs_path))

    # ── search & filters ──────────────────────────────────────────
    def test_search_english(self) -> None:
        results = self.library.query("gpu")
        self.assertGreater(len(results), 3)
        for script in results:
            self.assertIn("gpu", script.search_blob())

    def test_search_arabic(self) -> None:
        results = self.library.query("عطّل")
        self.assertGreater(len(results), 10)
        for script in results:
            self.assertIn(normalize("عطّل"), script.search_blob())

    def test_arabic_search_ignores_hamza_and_diacritics(self) -> None:
        plain = self.library.query("اعدادات")
        accented = self.library.query("إعدادات")
        self.assertGreater(len(plain), 0)
        self.assertEqual(
            [script.rel_path for script in plain],
            [script.rel_path for script in accented],
        )

    def test_search_is_tokenised(self) -> None:
        both = self.library.query("gpu driver")
        self.assertGreater(len(both), 0)
        for script in both:
            blob = script.search_blob()
            self.assertIn("gpu", blob)
            self.assertIn("driver", blob)

    def test_search_unknown_returns_nothing(self) -> None:
        self.assertEqual(self.library.query("zzzz-nothing"), [])

    def test_empty_query_returns_everything(self) -> None:
        self.assertEqual(len(self.library.query("")), self.library.total)

    def test_risk_filter(self) -> None:
        results = self.library.query("", risks={"High"})
        self.assertGreater(len(results), 0)
        self.assertTrue(all(script.risk == "High" for script in results))
        self.assertEqual(len(results), len([s for s in self.library.scripts if s.risk == "High"]))

    def test_section_filter(self) -> None:
        results = self.library.query("", section="Advanced")
        self.assertEqual(len(results), self.library.section_count("Advanced"))
        self.assertTrue(all(script.section == "Advanced" for script in results))

    def test_sorting(self) -> None:
        by_name = self.library.query("", sort="name")
        self.assertEqual(
            [normalize(s.title) for s in by_name],
            sorted(normalize(s.title) for s in by_name),
        )
        by_risk = self.library.query("", sort="risk")
        severities = [s.risk_severity for s in by_risk]
        self.assertEqual(severities, sorted(severities, reverse=True))
        by_recent = self.library.query("", sort="recent")
        times = [s.mtime for s in by_recent]
        self.assertEqual(times, sorted(times, reverse=True))

    def test_favorites_filter(self) -> None:
        target = self.library.scripts[3]
        results = self.library.query("", favorites_only=True, favorites=[target.rel_path])
        self.assertEqual([s.rel_path for s in results], [target.rel_path])

    # ── window behaviour ──────────────────────────────────────────
    def test_grid_shows_every_script(self) -> None:
        self.assertEqual(len(self.window._grid._visible), self.library.total)
        self.assertEqual(len(self.window._grid._pool), self.library.total)
        self.assertEqual(self.window._shown, self.library.total)

    def test_navigation_updates_grid(self) -> None:
        for section in self.library.sections:
            self.window._on_navigate(section)
            self.app.processEvents()
            self.assertEqual(self.window._shown, self.library.section_count(section), section)
        self.window._on_navigate(ALL_KEY)
        self.assertEqual(self.window._shown, self.library.total)

    def test_search_updates_grid(self) -> None:
        self.window._on_search_text("gpu")
        self.window._refresh()
        self.app.processEvents()
        self.assertGreater(self.window._shown, 0)
        self.assertLess(self.window._shown, self.library.total)

        self.window._on_search_text("zzzz-nothing")
        self.window._refresh()
        self.app.processEvents()
        self.assertEqual(self.window._shown, 0)
        self.assertIs(self.window._grid._stack.currentWidget(), self.window._grid._empty)

    def test_clear_filters_restores_everything(self) -> None:
        self.window._on_navigate("Graphics")
        self.window._on_search_text("gpu")
        self.window._refresh()
        self.window._clear_filters()
        self.app.processEvents()
        self.assertEqual(self.window._shown, self.library.total)
        self.assertEqual(self.window._query, "")

    def test_favorite_toggle_updates_counts(self) -> None:
        script = self.library.scripts[0]
        self.window._on_favorite_toggled(script.rel_path, True)
        self.assertIn(script.rel_path, self.window._favorites)
        self.app.processEvents()
        self.window._on_navigate(FAVORITES_KEY)
        self.assertEqual(self.window._shown, 1)

        self.window._on_favorite_toggled(script.rel_path, False)
        self.app.processEvents()
        self.assertEqual(self.window._shown, 0)

    def test_detail_panel_opens_for_every_script(self) -> None:
        for index, script in enumerate(self.library.scripts):
            self.window._open_script(script)
            if index % 20 == 0:
                self.app.processEvents()
            self.assertTrue(self.window._detail.isVisible())
            self.assertEqual(self.window._detail.script.rel_path, script.rel_path)
            self.assertEqual(self.window._detail._title.text(), script.title)
            self.assertEqual(len(self.window._detail._code.toPlainText()), len(script.code))
        self.app.processEvents()
        self.window._close_detail()
        self.assertFalse(self.window._detail.isVisible())
        self.assertIsNone(self.window._selected)

    def test_single_detail_panel(self) -> None:
        self.window._open_script(self.library.scripts[0])
        self.window._open_script(self.library.scripts[1])
        self.window._close_detail()
        self.window._open_script(self.library.scripts[2])
        self.app.processEvents()
        panels = [
            self.window._splitter.widget(i)
            for i in range(self.window._splitter.count())
            if self.window._splitter.widget(i) is self.window._detail
        ]
        self.assertEqual(len(panels), 1)
        self.assertTrue(self.window._detail.isVisible())

    def test_detail_code_tab(self) -> None:
        script = self.library.scripts[5]
        self.window._show_code(script)
        self.app.processEvents()
        self.assertEqual(self.window._detail._stack.currentIndex(), 1)
        self.assertGreater(len(self.window._detail._code.toPlainText()), 0)

    def test_highlighter_formats_code(self) -> None:
        script = self.library.scripts[0]
        self.window._open_script(script)
        self.app.processEvents()

        document = self.window._detail._code.document()
        colors: set[str] = set()
        block = document.firstBlock()
        while block.isValid():
            layout = block.layout()
            if layout is not None:
                for entry in layout.formats():
                    colors.add(entry.format.foreground().color().name())
            block = block.next()
        self.assertGreaterEqual(len(colors), 3, f"syntax highlighting colours: {colors}")

    def test_theme_and_language_roundtrip(self) -> None:
        self.assertIs(self.window.palette_tokens.is_dark, True)
        self.window._toggle_theme()
        self.assertIs(self.window.palette_tokens.is_dark, False)
        self.assertEqual(self.settings.theme, "light")
        self.window._toggle_theme()
        self.assertIs(self.window.palette_tokens.is_dark, True)

        self.assertEqual(i18n.current_language(), "ar")
        self.window._toggle_language()
        self.assertEqual(i18n.current_language(), "en")
        self.assertEqual(
            self.app.layoutDirection(), Qt.LayoutDirection.LeftToRight
        )
        self.window._toggle_language()
        self.assertEqual(i18n.current_language(), "ar")
        self.assertEqual(
            self.app.layoutDirection(), Qt.LayoutDirection.RightToLeft
        )

    def test_toast_lifecycle(self) -> None:
        self.window._toast("hello", "success")
        self.app.processEvents()
        self.assertEqual(len(self.window._toasts), 1)
        self.assertTrue(self.window._toasts[0].isVisible())
        toast = self.window._toasts[0]
        toast._dismiss()
        self.app.processEvents()
        self.assertEqual(len(self.window._toasts), 0)

    def test_settings_roundtrip(self) -> None:
        path = os.path.join(self.temp_dir, "roundtrip.ini")
        first = Settings(path)
        first.clear()
        first.theme = "light"
        first.language = "en"
        first.sort = "risk"
        first.risks = ["High", "Low"]
        first.favorites = ["1 Check/1 Bios Check.ps1"]
        first.favorites_only = True
        first.sidebar_visible = False
        first.sync()

        second = Settings(path)
        self.assertEqual(second.theme, "light")
        self.assertEqual(second.language, "en")
        self.assertEqual(second.sort, "risk")
        self.assertEqual(second.risks, ["High", "Low"])
        self.assertEqual(second.favorites, ["1 Check/1 Bios Check.ps1"])
        self.assertTrue(second.favorites_only)
        self.assertFalse(second.sidebar_visible)

    def test_invalid_settings_are_sanitised(self) -> None:
        path = os.path.join(self.temp_dir, "invalid.ini")
        settings = Settings(path)
        settings.clear()
        settings.set("ui/theme", "neon")
        settings.set("ui/language", "fr")
        settings.set("ui/sort", "bogus")
        settings.set("ui/risks", ["Critical"])
        self.assertEqual(settings.theme, "dark")
        self.assertEqual(settings.language, "ar")
        self.assertEqual(settings.sort, "default")
        self.assertEqual(settings.risks, [])

    def test_run_dialog_gate(self) -> None:
        high = next(s for s in self.library.scripts if s.risk == "High")
        dialog = RunDialog(high, get_palette("dark"))
        self.assertIsNotNone(dialog._ack)
        self.assertFalse(dialog._run_btn.isEnabled())
        dialog._ack.setChecked(True)
        self.assertTrue(dialog._run_btn.isEnabled())
        dialog.deleteLater()

        low = next(s for s in self.library.scripts if s.risk == "Low")
        dialog2 = RunDialog(low, get_palette("dark"))
        self.assertIsNone(dialog2._ack)
        self.assertTrue(dialog2._run_btn.isEnabled())
        dialog2.deleteLater()

    def test_palette_contrast(self) -> None:
        from src.theme import DARK, LIGHT

        def luminance(color: str) -> float:
            value = color.lstrip("#")
            channels = [int(value[i : i + 2], 16) / 255 for i in (0, 2, 4)]

            def linear(channel: float) -> float:
                return channel / 12.92 if channel <= 0.03928 else ((channel + 0.055) / 1.055) ** 2.4

            return 0.2126 * linear(channels[0]) + 0.7152 * linear(channels[1]) + 0.0722 * linear(channels[2])

        def ratio(first: str, second: str) -> float:
            a, b = luminance(first), luminance(second)
            high, low = max(a, b), min(a, b)
            return (high + 0.05) / (low + 0.05)

        for palette in (DARK, LIGHT):
            checks = {
                "text on background": (palette.text, palette.bg),
                "text on surface": (palette.text, palette.surface),
                "muted on surface": (palette.text_muted, palette.surface),
                "dim on surface": (palette.text_dim, palette.surface),
                "accent on surface": (palette.accent, palette.surface),
                "danger on surface": (palette.danger, palette.surface),
                "warning on surface": (palette.warning, palette.surface),
                "success on surface": (palette.success, palette.surface),
                "code on code background": (palette.code_text, palette.code_bg),
            }
            for label, (foreground, background) in checks.items():
                self.assertGreaterEqual(
                    ratio(foreground, background), 4.5, f"{palette.name}: {label}"
                )

    def test_stylesheet_has_no_qss_errors(self) -> None:
        self.window._apply_theme()
        self.app.processEvents()
        problems = [
            message
            for message in QT_MESSAGES
            if "Could not parse stylesheet" in message
            or "Unknown property" in message
        ]
        self.assertEqual(problems, [], f"QSS problems: {problems[:5]}")

    def test_card_grid_layout_is_consistent(self) -> None:
        import math

        from src.theme import CARD_HEIGHT, CARD_MIN_WIDTH

        self.app.processEvents()
        grid = self.window._grid
        cards = [card for card in grid._pool.values() if card.isVisible()]
        self.assertEqual(len(cards), self.library.total)

        for card in cards:
            self.assertGreaterEqual(card.width(), CARD_MIN_WIDTH - 2)
            self.assertEqual(card.height(), CARD_HEIGHT)
            self.assertLessEqual(
                card._desc.height(), card._desc.fontMetrics().lineSpacing() * 2 + 4
            )

        rects = [card.geometry() for card in cards]
        for index, first in enumerate(rects):
            for second in rects[index + 1 :]:
                self.assertFalse(
                    first.intersects(second),
                    f"cards overlap: {first} vs {second}",
                )

        first_card = cards[0]
        row_y = first_card.y()
        columns = sum(1 for card in cards if card.y() == row_y)
        self.assertGreaterEqual(columns, 1)
        rows = len({card.y() for card in cards})
        self.assertEqual(rows, math.ceil(len(cards) / columns))

        available = grid._scroll.viewport().width() - 40
        self.assertLessEqual(columns * CARD_MIN_WIDTH + (columns - 1) * 14, available)
        self.assertGreater((columns + 1) * CARD_MIN_WIDTH + columns * 14, available)

    def test_header_layout_does_not_overlap(self) -> None:
        self.app.processEvents()
        header = self.window._header
        children = [
            child
            for child in header.findChildren(
                QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly
            )
            if child.isVisible() and child.width() > 4 and child.height() > 4
        ]
        self.assertGreaterEqual(len(children), 4)
        for index, first in enumerate(children):
            for second in children[index + 1 :]:
                self.assertFalse(
                    first.geometry().intersects(second.geometry()),
                    f"header widgets overlap: {first} vs {second}",
                )
        self.assertGreaterEqual(header._search.width(), 240)
        self.assertGreater(header._search.height(), 30)

    def test_detail_repopulation_removes_stale_widgets(self) -> None:
        from src.widgets.common import TagChip

        tagged = [script for script in self.library.scripts if len(script.tags) >= 2]
        first, second = tagged[0], tagged[-1]

        self.window._open_script(first)
        self.app.processEvents()
        self.window._open_script(second)
        self.app.processEvents()

        chips = [chip for chip in self.window._detail.findChildren(TagChip) if chip.isVisible()]
        self.assertEqual(len(chips), len(second.tags))
        self.assertEqual({chip.text() for chip in chips}, {f"#{tag}" for tag in second.tags})

        # the background under the overview must come from the panel, not from
        # a leftover widget of the previous script
        image = self.window.grab().toImage()
        self.assertNotEqual(image.pixel(300, 620), 0)

    def test_detail_drawer_width(self) -> None:
        self.window._open_script(self.library.scripts[0])
        self.app.processEvents()
        sizes = self.window._splitter.sizes()
        self.assertEqual(len(sizes), 2)
        self.assertGreaterEqual(sizes[0], 400)
        self.assertTrue(430 <= sizes[1] <= 560, sizes)
        self.assertGreater(self.window._detail.width(), 400)

    def test_icons_render_for_every_name(self) -> None:
        from PyQt6.QtGui import QPixmap

        from src import icons

        for name in icons._STROKE:
            pixmap = icons.pixmap(name, "#ffffff", 16)
            self.assertIsInstance(pixmap, QPixmap)
            self.assertFalse(pixmap.isNull(), name)

    def test_metadata_matches_disk(self) -> None:
        import json

        with open(os.path.join(ROOT, "metadata.json"), encoding="utf-8") as handle:
            metadata = json.load(handle)
        on_disk = {script.rel_path for script in self.library.scripts}
        self.assertEqual(set(metadata), on_disk)
        for path, entry in metadata.items():
            self.assertIn(entry["risk"], ("Low", "Medium", "High"), path)
            self.assertIsInstance(entry["tags"], list, path)
            self.assertIsInstance(entry["restart"], bool, path)

    # ── safety ────────────────────────────────────────────────────
    def test_internet_flag_is_detected(self) -> None:
        flags = {s.rel_path: s.flags for s in self.library.scripts}
        self.assertTrue(flags["7 Hardware/4 Controller Overclock.ps1"]["internet"])
        self.assertTrue(flags["7 Hardware/4 Controller Overclock.ps1"]["downloads"])
        self.assertFalse(flags["6 Windows/31 UAC.ps1"]["internet"])
        self.assertGreaterEqual(sum(f["internet"] for f in flags.values()), 20)

    def test_scripts_that_weaken_protection_are_high_risk(self) -> None:
        import re

        weakens = re.compile(
            r"TamperProtection|DisableAntiSpyware|EnableLUA|Disable-BitLocker"
            r"|CacheIsPowerProtected|DisableSecuritySettingsCheck",
            re.IGNORECASE,
        )
        found = [s for s in self.library.scripts if weakens.search(s.code)]
        self.assertGreaterEqual(len(found), 5)
        for script in found:
            self.assertEqual(script.risk, "High", script.rel_path)

    def test_restore_point_is_offered_only_for_high_risk(self) -> None:
        high = next(s for s in self.library.scripts if s.risk == "High")
        low = next(s for s in self.library.scripts if s.risk == "Low")
        dialog = RunDialog(high, get_palette("dark"))
        self.assertTrue(dialog.restore_point)
        dialog._restore.setChecked(False)
        self.assertFalse(dialog.restore_point)
        dialog.deleteLater()
        dialog = RunDialog(low, get_palette("dark"))
        self.assertFalse(dialog.restore_point)
        dialog.deleteLater()

    def test_launch_command(self) -> None:
        import base64
        import re

        path = r"C:\It's here\1 A & B.ps1"
        self.assertEqual(actions.build_launch_command(path)[-2:], ["-File", path])
        outer = actions.build_launch_command(path, restore_point=True)[-1]
        encoded = re.search(r"-EncodedCommand (\S+?)'", outer).group(1)
        inner = base64.b64decode(encoded).decode("utf-16-le")
        self.assertIn(r"'C:\It''s here\1 A & B.ps1'", inner)
        self.assertLess(inner.index("Checkpoint-Computer"), inner.index("-File $script"))
        # Windows limits a command line to 32,767 characters.
        self.assertLess(len(outer), 30000)

    def test_frozen_build_writes_outside_program_files(self) -> None:
        from unittest import mock

        script = self.library.scripts[0]
        with mock.patch.object(sys, "frozen", True, create=True), mock.patch.dict(
            os.environ, {"LOCALAPPDATA": self.temp_dir}
        ):
            root = actions.writable_root()
            copy = actions._stable_path(script)
        self.assertEqual(root, os.path.join(self.temp_dir, "UltimateScripts"))
        self.assertTrue(copy.startswith(root))
        self.assertTrue(os.path.isfile(copy))

    def test_build_bundles_the_window_icon(self) -> None:
        with open(os.path.join(ROOT, "build.bat"), encoding="utf-8") as handle:
            self.assertIn("assets;assets", handle.read())

    def test_save_copy_is_byte_identical(self) -> None:
        script = self.library.scripts[0]
        destination = os.path.join(self.temp_dir, "copy.ps1")
        ok, result = actions.save_copy(script, destination)
        self.assertTrue(ok, result)
        with open(script.abs_path, "rb") as original, open(destination, "rb") as copied:
            self.assertEqual(original.read(), copied.read())

    def test_data_dir_discovery(self) -> None:
        discovered = actions.find_data_dir(ROOT)
        self.assertTrue(os.path.isdir(discovered))
        self.assertEqual(os.path.basename(discovered), "data")

    def test_output_line_extraction(self) -> None:
        script = next(s for s in self.library.scripts if s.output_lines)
        self.assertLessEqual(len(script.output_lines), 60)
        for line in script.output_lines:
            self.assertNotIn("Write-Host", line)
            self.assertTrue(line.strip())


if __name__ == "__main__":
    unittest.main(verbosity=2)
