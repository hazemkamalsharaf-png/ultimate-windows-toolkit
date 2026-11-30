"""Design tokens and the global stylesheet.

The whole UI is driven by the two :class:`Palette` instances below.  Widgets
never hard-code a colour: they read tokens from the active palette and the
global QSS is generated from the same values, so switching theme is a single
call to :func:`build_stylesheet`.
"""

from __future__ import annotations

from dataclasses import dataclass
from string import Template

# ─────────────────────────────────────────────────────────────────────
#  Palettes
# ─────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Palette:
    """A complete colour set for one appearance mode."""

    name: str

    bg: str            # window background
    bg_alt: str        # sidebar / header background
    surface: str       # cards, panels
    surface_2: str     # inputs, hovered surfaces
    surface_3: str     # pressed surfaces, menus
    border: str
    border_strong: str

    text: str
    text_muted: str
    text_dim: str

    accent: str
    accent_hover: str
    accent_pressed: str
    accent_text: str
    accent_soft: str   # translucent accent, for tints

    success: str
    warning: str
    danger: str

    code_bg: str
    code_text: str
    code_gutter_text: str
    code_selection: str
    code_current_line: str

    scroll: str
    scroll_hover: str

    # Syntax colours (kept in the palette so light mode stays readable)
    syn_comment: str
    syn_string: str
    syn_keyword: str
    syn_cmdlet: str
    syn_variable: str
    syn_number: str
    syn_parameter: str
    syn_operator: str

    @property
    def is_dark(self) -> bool:
        return self.name == "dark"


DARK = Palette(
    name="dark",
    bg="#0d1017",
    bg_alt="#11151d",
    surface="#151a23",
    surface_2="#1e2632",
    surface_3="#263243",
    border="#2b3648",
    border_strong="#3c4a60",
    text="#e8edf6",
    text_muted="#96a2b5",
    text_dim="#7d8899",
    accent="#5b9dff",
    accent_hover="#7ab0ff",
    accent_pressed="#4a8bee",
    accent_text="#08111f",
    accent_soft="rgba(91, 157, 255, 0.14)",
    success="#35d07f",
    warning="#f5b544",
    danger="#ff6161",
    code_bg="#0a0d13",
    code_text="#d7deea",
    code_gutter_text="#5b6a7e",
    code_selection="rgba(91, 157, 255, 0.28)",
    code_current_line="rgba(255, 255, 255, 0.035)",
    scroll="#2a3341",
    scroll_hover="#3b4a5f",
    syn_comment="#6a9955",
    syn_string="#ce9178",
    syn_keyword="#569cd6",
    syn_cmdlet="#dcdcaa",
    syn_variable="#9cdcfe",
    syn_number="#b5cea8",
    syn_parameter="#c586c0",
    syn_operator="#d4d4d4",
)

LIGHT = Palette(
    name="light",
    bg="#f2f5fa",
    bg_alt="#ffffff",
    surface="#ffffff",
    surface_2="#f0f3f8",
    surface_3="#e5eaf2",
    border="#dfe5ee",
    border_strong="#c6d0de",
    text="#131a24",
    text_muted="#586476",
    text_dim="#657184",
    accent="#2563eb",
    accent_hover="#1d4ed8",
    accent_pressed="#1e40af",
    accent_text="#ffffff",
    accent_soft="rgba(37, 99, 235, 0.10)",
    success="#0a7d45",
    warning="#b45309",
    danger="#dc2626",
    code_bg="#f8fafc",
    code_text="#1f2937",
    code_gutter_text="#8b98a9",
    code_selection="rgba(37, 99, 235, 0.18)",
    code_current_line="rgba(15, 23, 42, 0.04)",
    scroll="#c9d3e0",
    scroll_hover="#a9b6c8",
    syn_comment="#0a7a3d",
    syn_string="#a4211b",
    syn_keyword="#0550ae",
    syn_cmdlet="#7c3aed",
    syn_variable="#b45309",
    syn_number="#0f766e",
    syn_parameter="#9333ea",
    syn_operator="#334155",
)

PALETTES = {"dark": DARK, "light": LIGHT}


def get_palette(name: str) -> Palette:
    return PALETTES.get(name, DARK)


# ─────────────────────────────────────────────────────────────────────
#  Global stylesheet
# ─────────────────────────────────────────────────────────────────────

_QSS = Template(
    r"""
/* ---------- Base ---------- */
QWidget {
    color: $text;
    font-size: 13px;
}
#Root {
    background: $bg;
}
QMainWindow, QDialog {
    background: $bg;
}
QLabel {
    background: transparent;
    color: $text;
}
QLabel[role="muted"]      { color: $text_muted; }
QLabel[role="dim"]        { color: $text_dim; }
QLabel[role="title"]      { font-size: 20px; font-weight: bold; }
QLabel[role="subtitle"]   { color: $text_muted; font-size: 12px; }
QLabel[role="eyebrow"]    { color: $text_dim; font-size: 11px; font-weight: bold; }
QLabel[role="sectionhead"]{ color: $text_dim; font-size: 11px; font-weight: bold; }
QLabel[role="body"]       { color: $text_muted; font-size: 13px; }
QLabel[role="danger"]     { color: $danger; }

/* ---------- Panels ---------- */
#HeaderBar {
    background: $bg_alt;
    border-bottom: 1px solid $border;
}
#Sidebar {
    background: $bg_alt;
    border-right: 1px solid $border;
}
#SidebarBody {
    background: $bg_alt;
}
#DetailPanel {
    background: $bg_alt;
    border-left: 1px solid $border;
}
#DetailScrollBody {
    background: $bg_alt;
}
#DetailStack {
    background: $bg_alt;
}
#ContentArea {
    background: $bg;
}
#FooterBar {
    background: $bg_alt;
    border-top: 1px solid $border;
}
#CardGridHost {
    background: $bg;
}

/* ---------- Buttons ---------- */
QPushButton {
    background: $surface_2;
    color: $text;
    border: 1px solid $border;
    border-radius: 8px;
    padding: 8px 14px;
    font-size: 13px;
}
QPushButton:hover {
    background: $surface_3;
    border-color: $border_strong;
}
QPushButton:pressed {
    background: $surface_2;
}
QPushButton:focus {
    border-color: $accent;
}
QPushButton:disabled {
    color: $text_dim;
    background: $surface_2;
    border-color: $border;
}
QPushButton[variant="primary"] {
    background: $accent;
    color: $accent_text;
    border: 1px solid $accent;
    font-weight: bold;
}
QPushButton[variant="primary"]:hover   { background: $accent_hover; border-color: $accent_hover; }
QPushButton[variant="primary"]:pressed { background: $accent_pressed; }
QPushButton[variant="primary"]:disabled {
    background: $surface_3;
    border-color: $border;
    color: $text_dim;
}
QPushButton[variant="subtle"] {
    background: transparent;
    border: 1px solid $border;
    color: $text_muted;
}
QPushButton[variant="subtle"]:hover {
    background: $surface_2;
    color: $text;
}
QPushButton[variant="ghost"] {
    background: transparent;
    border: 1px solid transparent;
    color: $text_muted;
}
QPushButton[variant="ghost"]:hover {
    background: $surface_2;
    color: $text;
}
QPushButton[variant="tool"] {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 9px;
    padding: 6px;
}
QPushButton[variant="tool"]:hover {
    background: $surface_2;
    border-color: $border;
}
QPushButton[variant="tool"]:checked {
    background: $accent_soft;
    border-color: $accent;
}
QPushButton[variant="danger"] {
    background: transparent;
    border: 1px solid $danger_border;
    color: $danger;
}
QPushButton[variant="danger"]:hover {
    background: $danger_soft;
}
QPushButton[variant="chip"] {
    background: transparent;
    border: 1px solid $border;
    border-radius: 13px;
    padding: 5px 13px;
    font-size: 12px;
    color: $text_muted;
}
QPushButton[variant="chip"]:hover {
    border-color: $border_strong;
    color: $text;
}
QPushButton[variant="chip"]:checked {
    background: $accent_soft;
    border-color: $accent;
    color: $accent;
    font-weight: bold;
}
QPushButton[variant="ghost-chip"] {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 13px;
    padding: 5px 11px;
    font-size: 12px;
    color: $text_muted;
}
QPushButton[variant="ghost-chip"]:hover { background: $surface_2; color: $text; }

/* ---------- Segmented control ---------- */
#Segmented {
    background: $surface_2;
    border: 1px solid $border;
    border-radius: 9px;
}
QPushButton[variant="segment"] {
    background: transparent;
    border: none;
    border-radius: 7px;
    padding: 6px 14px;
    font-size: 12px;
    color: $text_muted;
}
QPushButton[variant="segment"]:hover { color: $text; }
QPushButton[variant="segment"]:checked {
    background: $surface;
    color: $text;
    font-weight: bold;
}

/* ---------- Inputs ---------- */
QLineEdit {
    background: $surface_2;
    color: $text;
    border: 1px solid $border;
    border-radius: 8px;
    padding: 7px 10px;
    selection-background-color: $accent;
    selection-color: $accent_text;
}
QLineEdit:focus { border-color: $accent; }
QLineEdit[readOnly="true"] { color: $text_muted; }

#SearchBox {
    background: $surface_2;
    border: 1px solid $border;
    border-radius: 10px;
}
#SearchBox[focused="true"] { border-color: $accent; background: $surface_3; }
#SearchBox QLineEdit {
    background: transparent;
    border: none;
    padding: 0px;
    font-size: 13px;
}
#SearchBox QLineEdit:focus { border: none; }

QPlainTextEdit, QTextEdit {
    background: $code_bg;
    color: $code_text;
    border: none;
    selection-background-color: $accent;
    selection-color: $accent_text;
}

QCheckBox { color: $text; font-size: 13px; spacing: 8px; }
QCheckBox::indicator {
    width: 15px;
    height: 15px;
    border: 1px solid $border_strong;
    border-radius: 4px;
    background: $surface_2;
}
QCheckBox::indicator:hover { border-color: $accent; }
QCheckBox::indicator:checked {
    background: $accent;
    border-color: $accent;
}

/* ---------- Scroll bars ---------- */
QScrollArea { border: none; background: transparent; }
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 4px 2px;
}
QScrollBar::handle:vertical {
    background: $scroll;
    border-radius: 4px;
    min-height: 32px;
}
QScrollBar::handle:vertical:hover { background: $scroll_hover; }
QScrollBar:horizontal {
    background: transparent;
    height: 10px;
    margin: 2px 4px;
}
QScrollBar::handle:horizontal {
    background: $scroll;
    border-radius: 4px;
    min-width: 32px;
}
QScrollBar::handle:horizontal:hover { background: $scroll_hover; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0px; height: 0px; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }

/* ---------- Splitter ---------- */
QSplitter::handle { background: $border; }
QSplitter::handle:hover { background: $accent; }

/* ---------- Menus & tooltips ---------- */
QMenu {
    background: $surface;
    border: 1px solid $border_strong;
    border-radius: 8px;
    padding: 6px;
}
QMenu::item {
    padding: 7px 26px 7px 12px;
    border-radius: 6px;
    color: $text;
    font-size: 12px;
}
QMenu::item:selected { background: $accent_soft; color: $accent; }
QMenu::separator { height: 1px; background: $border; margin: 5px 8px; }

QToolTip {
    background: $surface_3;
    color: $text;
    border: 1px solid $border_strong;
    padding: 5px 8px;
    border-radius: 6px;
    font-size: 12px;
}

/* ---------- Misc ---------- */
#Divider { background: $border; }
QFrame[role="hairline"] { background: $border; }
#Toast {
    background: $surface_3;
    border: 1px solid $border_strong;
    border-radius: 10px;
}
#Toast QLabel { color: $text; font-size: 12px; }

#Callout {
    background: $warning_soft;
    border: 1px solid $warning_border;
    border-radius: 10px;
}
#Callout QLabel { color: $text; }

#EmptyState QLabel { background: transparent; }
"""
)


def _hex_to_rgba(color: str, alpha: float) -> str:
    color = color.lstrip("#")
    r, g, b = (int(color[i : i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r}, {g}, {b}, {alpha:.2f})"


def build_stylesheet(p: Palette) -> str:
    """Render the global stylesheet for *p*."""
    tokens = {
        key: getattr(p, key)
        for key in p.__dataclass_fields__  # type: ignore[attr-defined]
        if isinstance(getattr(p, key), str)
    }
    tokens.update(
        {
            "danger_soft": _hex_to_rgba(p.danger, 0.12),
            "danger_border": _hex_to_rgba(p.danger, 0.45),
            "warning_soft": _hex_to_rgba(p.warning, 0.10),
            "warning_border": _hex_to_rgba(p.warning, 0.38),
            "success_soft": _hex_to_rgba(p.success, 0.12),
        }
    )
    return _QSS.safe_substitute(tokens)


# ─────────────────────────────────────────────────────────────────────
#  Metrics shared by widgets
# ─────────────────────────────────────────────────────────────────────

CARD_MIN_WIDTH = 252
CARD_HEIGHT = 164
GRID_GAP = 14
SIDEBAR_WIDTH = 252
DETAIL_WIDTH = 520
HEADER_HEIGHT = 66
FOOTER_HEIGHT = 30
RADIUS = 12
