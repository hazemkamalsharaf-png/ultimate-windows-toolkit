"""Windows integration: launching scripts, revealing files, saving copies."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from typing import Optional

from .data import Script


def project_root() -> str:
    """Directory that holds the bundled resources (frozen-aware)."""
    if getattr(sys, "frozen", False):
        return getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def writable_root() -> str:
    """Directory we may write to (logs, saved copies)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return project_root()


def output_dir() -> str:
    path = os.path.join(writable_root(), "output")
    os.makedirs(path, exist_ok=True)
    return path


def launch_script(script: Script) -> tuple[bool, str]:
    """Open the script in a new PowerShell console.

    The scripts elevate themselves, so we do not force UAC here — the console
    shows the script's own messages first.
    """
    try:
        if sys.platform == "win32":
            flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
            subprocess.Popen(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    script.abs_path,
                ],
                cwd=os.path.dirname(script.abs_path),
                creationflags=flags,
                close_fds=True,
            )
        else:
            os.startfile(script.abs_path)  # type: ignore[attr-defined]
        return True, ""
    except (OSError, subprocess.SubprocessError) as exc:
        return False, str(exc)


def reveal_in_explorer(path: str) -> tuple[bool, str]:
    """Select *path* in Windows Explorer."""
    try:
        if sys.platform == "win32":
            subprocess.Popen(
                ["explorer.exe", f"/select,{os.path.normpath(path)}"]
            )
        else:
            os.startfile(os.path.dirname(path))  # type: ignore[attr-defined]
        return True, ""
    except OSError as exc:
        return False, str(exc)


def default_save_path(script: Script) -> str:
    return os.path.join(output_dir(), script.filename)


def save_copy(script: Script, destination: str) -> tuple[bool, str]:
    try:
        parent = os.path.dirname(destination)
        if parent:
            os.makedirs(parent, exist_ok=True)
        shutil.copy2(script.abs_path, destination)
        return True, destination
    except (OSError, shutil.Error) as exc:
        return False, str(exc)


def find_data_dir(base: Optional[str] = None) -> str:
    """Locate the folder holding the numbered script sections."""
    base = base or project_root()
    candidates = [
        os.path.join(base, "data"),
        os.path.join(os.path.dirname(base), "Ultimate"),
        os.path.join(base, "Ultimate"),
    ]
    for candidate in candidates:
        if not os.path.isdir(candidate):
            continue
        try:
            entries = os.listdir(candidate)
        except OSError:
            continue
        if any(entry.lower().endswith(".ps1") for entry in entries) or any(
            os.path.isdir(os.path.join(candidate, entry))
            and entry[:1].isdigit()
            for entry in entries
        ):
            return os.path.abspath(candidate)

    raise FileNotFoundError(
        "لم يتم العثور على مجلد السكربتات.\n"
        "تأكد من وجود مجلد data/ أو Ultimate/ بجوار التطبيق.\n"
        "Scripts folder (data/ or Ultimate/) was not found next to the app."
    )
