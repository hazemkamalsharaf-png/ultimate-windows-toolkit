"""Discovery, metadata and search for the bundled PowerShell scripts.

The module is deliberately UI-free so it can be unit-tested headlessly.  A
single :class:`Library` instance owns the catalogue for the whole app.
"""

from __future__ import annotations

import json
import os
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable, Optional, Sequence

from . import i18n

# ─────────────────────────────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────────────────────────────

_NUM_PREFIX = re.compile(r"^(?P<num>\d+)\s+(?P<rest>.*)$")
_NATURAL = re.compile(r"(\d+)")


def natural_key(text: str) -> list[object]:
    """Sort key that puts '2 x' before '10 x'."""
    return [
        int(part) if part.isdigit() else part.casefold()
        for part in _NATURAL.split(text)
    ]


_ARABIC_FOLD = str.maketrans(
    {
        "أ": "ا",
        "إ": "ا",
        "آ": "ا",
        "ٱ": "ا",
        "ى": "ي",
        "ئ": "ي",
        "ؤ": "و",
        "ة": "ه",
        "ـ": "",
        "ً": "",
        "ٌ": "",
        "ٍ": "",
        "َ": "",
        "ُ": "",
        "ِ": "",
        "ّ": "",
        "ْ": "",
    }
)


def normalize(text: str) -> str:
    """Case/diacritic-insensitive form used for searching."""
    text = unicodedata.normalize("NFKC", text or "")
    text = text.translate(_ARABIC_FOLD)
    return text.casefold().replace("_", " ")


def human_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.1f} MB"


def human_mtime(timestamp: float) -> str:
    try:
        return datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M")
    except (OSError, ValueError, OverflowError):
        return "—"


# ─────────────────────────────────────────────────────────────────────
#  Model
# ─────────────────────────────────────────────────────────────────────

RISK_SEVERITY = {"High": 3, "Medium": 2, "Low": 1}
RISK_ORDER = {"High": 0, "Medium": 1, "Low": 2}


@dataclass
class Script:
    """One PowerShell file plus its display metadata."""

    rel_path: str          # "1 Check/1 Bios Check.ps1"
    abs_path: str
    section: str           # key from i18n.SECTIONS, e.g. "Check"
    section_dir: str       # raw folder name, e.g. "1 Check"
    filename: str
    title: str
    description_ar: str
    description_en: str
    risk: str
    tags: tuple[str, ...]
    restart: bool
    size: int
    mtime: float
    number: int

    # lazily filled
    _code: Optional[str] = field(default=None, repr=False, compare=False)
    _flags: Optional[dict[str, bool]] = field(default=None, repr=False, compare=False)
    _outputs: Optional[list[str]] = field(default=None, repr=False, compare=False)
    _search_blob: str = field(default="", repr=False, compare=False)

    # ── display ────────────────────────────────────────────────────
    def description(self, lang: str) -> str:
        if lang == "ar":
            return self.description_ar or self.description_en
        return self.description_en or self.description_ar

    @property
    def risk_severity(self) -> int:
        return RISK_SEVERITY.get(self.risk, 2)

    @property
    def line_count(self) -> int:
        code = self.code
        return code.count("\n") + 1 if code else 0

    @property
    def code(self) -> str:
        if self._code is None:
            self._code = _read_text(self.abs_path)
        return self._code

    @property
    def flags(self) -> dict[str, bool]:
        if self._flags is None:
            self._flags = _detect_flags(self.code)
        return self._flags

    @property
    def output_lines(self) -> list[str]:
        if self._outputs is None:
            self._outputs = _extract_output_lines(self.code)
        return self._outputs

    def search_blob(self) -> str:
        if not self._search_blob:
            self._search_blob = normalize(
                " ".join(
                    [
                        self.title,
                        self.filename,
                        self.description_ar,
                        self.description_en,
                        " ".join(self.tags),
                        i18n.SECTIONS.get(self.section, {}).get("ar", ""),
                        i18n.SECTIONS.get(self.section, {}).get("en", ""),
                        i18n.RISK_LABELS.get(self.risk, {}).get("ar", ""),
                        i18n.RISK_LABELS.get(self.risk, {}).get("en", ""),
                    ]
                )
            )
        return self._search_blob


# ─────────────────────────────────────────────────────────────────────
#  File analysis
# ─────────────────────────────────────────────────────────────────────

_WRITE_HOST = re.compile(
    r"""Write-(?:Host|Output)\s+(?P<arg>"[^"\r\n]*"|'[^'\r\n]*'|[^\r\n|;]+)""",
    re.IGNORECASE,
)
_ONLY_STRING_ARG = re.compile(r"""^\s*(?:-NoNewline\s+)?(?P<text>"[^"]*"|'[^']*')""")


def _read_text(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8-sig", errors="replace") as handle:
            return handle.read().replace("\r\n", "\n").replace("\r", "\n")
    except OSError as exc:  # pragma: no cover - defensive
        return f"# Could not read {os.path.basename(path)}: {exc}\n"


def _clean_console_text(text: str) -> str:
    text = re.sub(r"`[nrt]", " ", text)
    text = text.replace("\\n", " ").replace("\\t", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip(" :-–—\t")


def _extract_output_lines(code: str, limit: int = 60) -> list[str]:
    """Pull the human-readable Write-Host/Write-Output messages out of a script."""
    lines: list[str] = []
    for match in _WRITE_HOST.finditer(code):
        arg = match.group("arg").strip()
        # Strip trailing parameters such as -ForegroundColor Red
        arg = re.split(r"\s+-(?:ForegroundColor|BackgroundColor|NoNewline)\b", arg)[0]
        string_match = _ONLY_STRING_ARG.match(arg)
        if string_match:
            arg = string_match.group("text")
            if arg[:1] in "\"'":
                arg = arg[1:-1]
        else:
            # Only keep plain quoted fragments, skip computed expressions
            quoted = re.findall(r'"([^"]*)"', arg)
            if quoted:
                arg = " ".join(quoted)
            elif re.search(r"[$(){}]", arg):
                continue
        cleaned = _clean_console_text(arg)
        if not cleaned or set(cleaned) <= {"-", "_", "=", "*", " "}:
            continue
        if lines and lines[-1] == cleaned:
            continue
        lines.append(cleaned)
        if len(lines) >= limit:
            break
    return lines


def _detect_flags(code: str) -> dict[str, bool]:
    head = code[:4000]
    lower = code.lower()
    needs_admin = bool(
        re.search(r"IsInRole\(.*Administrator", head, re.IGNORECASE)
        or re.search(r"-Verb\s+RunAs", head, re.IGNORECASE)
        or re.search(r"#.*run as admin", head, re.IGNORECASE)
    )
    # ``lower`` is lower-case, so every pattern below must be lower-case too.
    downloads = bool(
        re.search(
            r"\b(?:iwr|irm|invoke-webrequest|invoke-restmethod|start-bitstransfer"
            r"|webclient|downloadfile)\b",
            lower,
        )
    )
    needs_internet = downloads or "test-connection" in lower
    restarts = bool(
        re.search(r"\bshutdown(\.exe)?\s+[/-](r|l|s)\b|restart-computer|/fw\b", lower)
    )
    return {
        "admin": needs_admin,
        "internet": needs_internet,
        "downloads": downloads,
        "restart": restarts,
    }


# ─────────────────────────────────────────────────────────────────────
#  Metadata
# ─────────────────────────────────────────────────────────────────────

_DEFAULT_RISK_KEYWORDS: dict[str, tuple[str, ...]] = {
    "High": (
        "defender", "firewall", "spectre", "meltdown", "secure boot", "services",
        "uac", "core isolation", "dep", "execution prevention", "mpo", "rebar",
        "smt", "ht", "thread", "ulps", "whea", "whql", "priority", "nvme",
        "hardware legacy flip", "hardware composed",
    ),
    "Medium": (
        "bitlocker", "activation", "convert home", "driver clean", "hags",
        "factory reset", "autounattend", "p0 state", "write cache", "timer",
        "gamebar", "copilot", "widgets", "edge", "store", "bloatware",
    ),
}


def infer_risk(text: str) -> str:
    lower = text.casefold()
    for level, keywords in _DEFAULT_RISK_KEYWORDS.items():
        if any(word in lower for word in keywords):
            return level
    return "Low"


class Library:
    """The complete script catalogue."""

    def __init__(self, data_dir: str, metadata_path: Optional[str] = None):
        self.data_dir = data_dir
        self.metadata_path = metadata_path or self._find_metadata(data_dir)
        self.metadata: dict = {}
        self.metadata_warnings: list[str] = []
        self.scripts: list[Script] = []
        self.sections: list[str] = []
        self.section_dirs: dict[str, str] = {}
        self._load_metadata()
        self._discover()

    # ── loading ───────────────────────────────────────────────────
    @staticmethod
    def _find_metadata(data_dir: str) -> Optional[str]:
        candidates = [
            os.path.join(os.path.dirname(data_dir.rstrip("\\/")), "metadata.json"),
            os.path.join(data_dir, "metadata.json"),
            os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "metadata.json"),
        ]
        for path in candidates:
            if os.path.isfile(path):
                return path
        return None

    def _load_metadata(self) -> None:
        if not self.metadata_path or not os.path.isfile(self.metadata_path):
            self.metadata_warnings.append("metadata.json not found")
            return
        try:
            with open(self.metadata_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, dict):
                self.metadata = data
            else:
                self.metadata_warnings.append("metadata.json is not an object")
        except (OSError, json.JSONDecodeError) as exc:
            self.metadata_warnings.append(f"metadata.json unreadable: {exc}")

    def _meta_for(self, rel_path: str, filename: str) -> dict:
        """Look up metadata for a script (v2 path key, with v1 fallback)."""
        if not self.metadata:
            return {}
        # v2: exact relative path (accept / and \ separators)
        for key in (rel_path, rel_path.replace("/", "\\"), rel_path.replace("\\", "/")):
            entry = self.metadata.get(key)
            if isinstance(entry, dict):
                return entry

        stem = os.path.splitext(filename)[0]
        stem = _NUM_PREFIX.sub(lambda m: m.group("rest"), stem)
        norm_stem = normalize(stem).replace(" ", "")

        # v1: keys are filename-derived ("BiosCheck", "Startup Apps", ...)
        best: tuple[float, dict] = (0.0, {})
        for key, entry in self.metadata.items():
            if not isinstance(entry, dict):
                continue
            norm_key = normalize(key).replace(" ", "")
            if not norm_key:
                continue
            if norm_key == norm_stem:
                return entry
            score = 0.0
            if norm_stem.startswith(norm_key):
                score = len(norm_key) / max(len(norm_stem), 1)
            elif norm_key.startswith(norm_stem):
                score = len(norm_stem) / max(len(norm_key), 1)
            if score > best[0]:
                best = (score, entry)
        return best[1] if best[0] >= 0.6 else {}

    # ── discovery ─────────────────────────────────────────────────
    def _discover(self) -> None:
        if not os.path.isdir(self.data_dir):
            raise FileNotFoundError(self.data_dir)

        folders: list[tuple[int, str, str]] = []
        for entry in os.scandir(self.data_dir):
            if not entry.is_dir():
                continue
            match = _NUM_PREFIX.match(entry.name)
            if not match:
                continue
            folders.append((int(match.group("num")), entry.name, match.group("rest").strip()))

        folders.sort(key=lambda item: item[0])

        scripts: list[Script] = []
        for _index, dir_name, section_name in folders:
            section_dir = os.path.join(self.data_dir, dir_name)
            section_key = section_name if section_name in i18n.SECTIONS else section_name
            self.sections.append(section_key)
            self.section_dirs[section_key] = dir_name

            files = [
                f
                for f in os.listdir(section_dir)
                if f.lower().endswith(".ps1") and os.path.isfile(os.path.join(section_dir, f))
            ]
            for filename in sorted(files, key=natural_key):
                abs_path = os.path.join(section_dir, filename)
                rel_path = f"{dir_name}/{filename}"
                meta = self._meta_for(rel_path, filename)

                number_match = _NUM_PREFIX.match(os.path.splitext(filename)[0])
                number = int(number_match.group("num")) if number_match else 999
                fallback_title = (
                    number_match.group("rest") if number_match else os.path.splitext(filename)[0]
                )

                try:
                    stat = os.stat(abs_path)
                    size, mtime = stat.st_size, stat.st_mtime
                except OSError:
                    size, mtime = 0, 0.0

                risk = str(meta.get("risk") or meta.get("risk_level") or "").title()
                if risk not in RISK_SEVERITY:
                    risk = infer_risk(f"{section_key} {fallback_title}")

                tags = meta.get("tags") or []
                if not isinstance(tags, list):
                    tags = []
                tags = tuple(str(tag) for tag in tags if str(tag).strip())

                scripts.append(
                    Script(
                        rel_path=rel_path,
                        abs_path=abs_path,
                        section=section_key,
                        section_dir=dir_name,
                        filename=filename,
                        title=str(meta.get("title_en") or fallback_title).strip(),
                        description_ar=str(meta.get("description_ar") or "").strip(),
                        description_en=str(meta.get("description_en") or "").strip(),
                        risk=risk,
                        tags=tags,
                        restart=bool(meta.get("restart", False)),
                        size=size,
                        mtime=mtime,
                        number=number,
                    )
                )

        self.scripts = scripts

    # ── querying ──────────────────────────────────────────────────
    def section_scripts(self, section: Optional[str]) -> list[Script]:
        if section is None:
            return list(self.scripts)
        return [script for script in self.scripts if script.section == section]

    def section_count(self, section: str) -> int:
        return sum(1 for script in self.scripts if script.section == section)

    def find(self, rel_path: str) -> Optional[Script]:
        for script in self.scripts:
            if script.rel_path == rel_path:
                return script
        return None

    def query(
        self,
        text: str = "",
        *,
        section: Optional[str] = None,
        risks: Optional[Iterable[str]] = None,
        favorites_only: bool = False,
        favorites: Optional[Sequence[str]] = None,
        sort: str = "default",
    ) -> list[Script]:
        """Filter + sort the catalogue."""
        favourite_set = set(favorites or ())
        tokens = [normalize(part) for part in (text or "").split() if part.strip()]
        risk_filter = set(risks) if risks else set()

        results: list[Script] = []
        for script in self.scripts:
            if section is not None and script.section != section:
                continue
            if favorites_only and script.rel_path not in favourite_set:
                continue
            if risk_filter and script.risk not in risk_filter:
                continue
            if tokens:
                blob = script.search_blob()
                if not all(token in blob for token in tokens):
                    continue
            results.append(script)

        return self.sort_scripts(results, sort)

    @staticmethod
    def sort_scripts(scripts: Sequence[Script], sort: str) -> list[Script]:
        ordered = list(scripts)
        if sort == "name":
            ordered.sort(key=lambda s: normalize(s.title))
        elif sort == "risk":
            ordered.sort(key=lambda s: (-s.risk_severity, normalize(s.title)))
        elif sort == "recent":
            ordered.sort(key=lambda s: -s.mtime)
        else:
            ordered.sort(
                key=lambda s: (
                    i18n.SECTION_ORDER.index(s.section)
                    if s.section in i18n.SECTION_ORDER
                    else 99,
                    s.number,
                    natural_key(s.title),
                )
            )
        return ordered

    # ── stats ─────────────────────────────────────────────────────
    @property
    def total(self) -> int:
        return len(self.scripts)

    def risk_counts(self) -> dict[str, int]:
        counts = {"High": 0, "Medium": 0, "Low": 0}
        for script in self.scripts:
            counts[script.risk] = counts.get(script.risk, 0) + 1
        return counts
