"""Windows integration: launching scripts, revealing files, saving copies."""

from __future__ import annotations

import base64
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
    """Directory we may write to (logs, saved copies).

    A frozen build may live in ``Program Files``, which is read-only for a
    standard user, so its data goes to ``%LOCALAPPDATA%\\UltimateScripts``.
    """
    if getattr(sys, "frozen", False):
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        return os.path.join(base, "UltimateScripts")
    return project_root()


def output_dir() -> str:
    path = os.path.join(writable_root(), "output")
    os.makedirs(path, exist_ok=True)
    return path


# Runs elevated, before the chosen script. Windows normally refuses a second
# restore point within 24 hours; the frequency value is lifted for this one call
# and put back afterwards.
_RESTORE_POINT_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
$key = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\SystemRestore'
$name = 'SystemRestorePointCreationFrequency'
$script = @SCRIPT@
$created = $false
Write-Host 'Creating a restore point...'
try {
    $old = (Get-ItemProperty -Path $key -Name $name -ErrorAction SilentlyContinue).$name
    New-ItemProperty -Path $key -Name $name -Value 0 -PropertyType DWord -Force | Out-Null
    try {
        Enable-ComputerRestore -Drive "$env:SystemDrive\"
        Checkpoint-Computer -Description 'Ultimate Scripts' -RestorePointType 'MODIFY_SETTINGS' -WarningAction Stop
        $created = $true
    } finally {
        if ($null -eq $old) { Remove-ItemProperty -Path $key -Name $name -ErrorAction SilentlyContinue }
        else { Set-ItemProperty -Path $key -Name $name -Value $old }
    }
} catch {
    Write-Host "Restore point failed: $($_.Exception.Message)" -ForegroundColor Red
}
if ($created) {
    Write-Host 'Restore point created.' -ForegroundColor Green
} else {
    $answer = Read-Host 'Run the script WITHOUT a restore point? (y/N)'
    if ($answer -notmatch '^(y|yes)$') { exit 1 }
}
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File $script
"""


def _encode_command(command: str) -> str:
    """PowerShell's -EncodedCommand format; immune to quoting problems."""
    return base64.b64encode(command.encode("utf-16-le")).decode("ascii")


def build_launch_command(path: str, restore_point: bool = False) -> list[str]:
    """Command line that runs *path*, optionally after a restore point."""
    base = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass"]
    if not restore_point:
        return [*base, "-File", path]
    quoted = "'" + path.replace("'", "''") + "'"
    inner = _encode_command(_RESTORE_POINT_SCRIPT.replace("@SCRIPT@", quoted))
    # One UAC prompt covers both the restore point and the script.
    outer = (
        "Start-Process powershell.exe -Verb RunAs -ArgumentList "
        f"'-NoProfile -ExecutionPolicy Bypass -EncodedCommand {inner}'"
    )
    return [*base, "-Command", outer]


def _stable_path(script: Script) -> str:
    """Path that outlives this process.

    A one-file build unpacks to a temporary folder that is deleted when the app
    closes, possibly before the user has answered the UAC prompt.
    """
    if not getattr(sys, "frozen", False):
        return script.abs_path
    target = os.path.join(writable_root(), "scripts", script.section_dir, script.filename)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    shutil.copyfile(script.abs_path, target)
    return target


def launch_script(script: Script, restore_point: bool = False) -> tuple[bool, str]:
    """Open the script in a new PowerShell console.

    The scripts elevate themselves, so UAC is only forced here when a restore
    point has to be created first.
    """
    if sys.platform != "win32":
        return False, "PowerShell scripts can only run on Windows."
    try:
        path = _stable_path(script)
        subprocess.Popen(
            build_launch_command(path, restore_point),
            cwd=os.path.dirname(path),
            creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0),
            close_fds=True,
        )
        return True, ""
    except (OSError, shutil.Error, subprocess.SubprocessError) as exc:
        return False, str(exc)


def reveal_in_explorer(path: str) -> tuple[bool, str]:
    """Select *path* in Windows Explorer."""
    if sys.platform != "win32":
        return False, "Windows Explorer is not available."
    try:
        # A list would quote the whole argument and Explorer would ignore it.
        subprocess.Popen(f'explorer.exe /select,"{os.path.normpath(path)}"')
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
