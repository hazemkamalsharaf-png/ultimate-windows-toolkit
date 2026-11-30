"""PowerShell syntax highlighting that stays readable in both themes.

Highlights comments, strings (including here-strings and block comments),
variables, keywords, cmdlets, parameters and numbers.  String/comment ranges
are detected first so nothing inside them gets re-coloured.
"""

from __future__ import annotations

import re
from typing import Iterable

from PyQt6.QtGui import QColor, QFont, QSyntaxHighlighter, QTextCharFormat, QTextDocument

from .theme import Palette

_STATE_BLOCK_COMMENT = 1
_STATE_HERE_DOUBLE = 2
_STATE_HERE_SINGLE = 3

_VERBS = (
    "Add|Approve|Assert|Backup|Block|Build|Checkpoint|Clear|Close|Compare|Complete|Compress|"
    "Confirm|Connect|Convert|ConvertFrom|ConvertTo|Copy|Debug|Deny|Deploy|Disable|Disconnect|"
    "Dismount|Edit|Enable|Enter|Exit|Expand|Export|Find|Format|Get|Grant|Group|Hide|Import|"
    "Initialize|Install|Invoke|Join|Lock|Measure|Merge|Mount|Move|New|Open|Optimize|Out|"
    "Publish|Push|Read|Receive|Register|Remove|Rename|Repair|Reset|Resize|Resolve|Restart|"
    "Restore|Resume|Revoke|Save|Search|Select|Send|Set|Show|Sort|Split|Start|Step|Stop|"
    "Submit|Suspend|Switch|Sync|Test|Trace|Unblock|Undo|Uninstall|Unlock|Unpublish|Unregister|"
    "Update|Use|Wait|Watch|Where|Write"
)

_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r"\b(?:0x[0-9a-fA-F]+|\d+(?:\.\d+)?)\b"),
        "number",
    ),
    (
        re.compile(
            r"\b(?:if|elseif|else|foreach|for|while|do|until|switch|function|filter|param|"
            r"begin|process|end|try|catch|finally|throw|return|break|continue|exit|trap|"
            r"class|enum|in|using|static|default|workflow|configuration)\b",
            re.IGNORECASE,
        ),
        "keyword",
    ),
    (
        re.compile(rf"\b(?:{_VERBS})-[A-Za-z][\w]*\b"),
        "cmdlet",
    ),
    (
        re.compile(r"(?<![\w])-[A-Za-z][A-Za-z0-9_]*\b"),
        "parameter",
    ),
    (
        re.compile(r"\$\{[^}\n]+\}|\$[A-Za-z_][\w:]*|\$[?$^_]"),
        "variable",
    ),
)


class PowerShellHighlighter(QSyntaxHighlighter):
    """QSyntaxHighlighter tuned for PowerShell scripts."""

    def __init__(self, document: QTextDocument, palette: Palette):
        super().__init__(document)
        self._formats: dict[str, QTextCharFormat] = {}
        self.set_palette(palette)

    # ── theme ─────────────────────────────────────────────────────
    def set_palette(self, palette: Palette) -> None:
        self._formats = {}
        mapping = {
            "comment": palette.syn_comment,
            "string": palette.syn_string,
            "keyword": palette.syn_keyword,
            "cmdlet": palette.syn_cmdlet,
            "variable": palette.syn_variable,
            "number": palette.syn_number,
            "parameter": palette.syn_parameter,
        }
        for name, color in mapping.items():
            fmt = QTextCharFormat()
            fmt.setForeground(QColor(color))
            if name == "comment":
                fmt.setFontItalic(True)
            elif name in ("keyword", "cmdlet"):
                fmt.setFontWeight(QFont.Weight.DemiBold)
            self._formats[name] = fmt
        self.rehighlight()

    # ── highlighting ──────────────────────────────────────────────
    def highlightBlock(self, text: str) -> None:  # noqa: N802 (Qt naming)
        spans: list[tuple[int, int, str]] = []
        length = len(text)
        index = 0
        state = self.previousBlockState()

        if state == _STATE_BLOCK_COMMENT:
            end = text.find("#>")
            if end == -1:
                self._apply(text, [(0, length, "comment")])
                self.setCurrentBlockState(_STATE_BLOCK_COMMENT)
                return
            spans.append((0, end + 2, "comment"))
            index = end + 2
        elif state in (_STATE_HERE_DOUBLE, _STATE_HERE_SINGLE):
            terminator = '"@' if state == _STATE_HERE_DOUBLE else "'@"
            end = text.find(terminator)
            if end == -1:
                self._apply(text, [(0, length, "string")])
                self.setCurrentBlockState(state)
                return
            spans.append((0, end + 2, "string"))
            index = end + 2

        while index < length:
            char = text[index]

            # Block comment start
            if char == "<" and text.startswith("<#", index):
                end = text.find("#>", index + 2)
                if end == -1:
                    spans.append((index, length - index, "comment"))
                    self.setCurrentBlockState(_STATE_BLOCK_COMMENT)
                    index = length
                else:
                    spans.append((index, end + 2 - index, "comment"))
                    index = end + 2
                continue

            # Line comment
            if char == "#":
                spans.append((index, length - index, "comment"))
                index = length
                continue

            # Here-string opener:  @"  or  @'  at end of line
            if char == "@" and index + 1 < length and text[index + 1] in "\"'":
                quote = text[index + 1]
                if not text[index + 2 :].strip():
                    spans.append((index, length - index, "string"))
                    self.setCurrentBlockState(
                        _STATE_HERE_DOUBLE if quote == '"' else _STATE_HERE_SINGLE
                    )
                    index = length
                    continue

            # Normal string
            if char in "\"'":
                end = self._string_end(text, index, char)
                spans.append((index, end - index, "string"))
                index = end
                continue

            index += 1

        self.setCurrentBlockState(0)
        self._apply(text, spans)

    def _apply(self, text: str, spans: Iterable[tuple[int, int, str]]) -> None:
        spans = list(spans)
        for start, span_length, kind in spans:
            if span_length > 0:
                self.setFormat(start, span_length, self._formats[kind])

        for pattern, kind in _RULES:
            for match in pattern.finditer(text):
                start, end = match.span()
                if self._overlaps(start, end, spans):
                    continue
                self.setFormat(start, end - start, self._formats[kind])

    @staticmethod
    def _string_end(text: str, start: int, quote: str) -> int:
        """Return the index just past the closing quote (or end of line)."""
        index = start + 1
        length = len(text)
        while index < length:
            char = text[index]
            if char == "`":  # PowerShell escape character
                index += 2
                continue
            if quote == "'" and char == "'" and text[index + 1 : index + 2] == "'":
                index += 2
                continue
            if char == quote:
                return index + 1
            index += 1
        return length

    @staticmethod
    def _overlaps(start: int, end: int, spans: list[tuple[int, int, str]]) -> bool:
        for span_start, span_length, _kind in spans:
            if start < span_start + span_length and end > span_start:
                return True
        return False
