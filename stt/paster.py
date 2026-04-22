"""Clipboard + auto-paste for X11. Uses xclip and xdotool.

Paste strategy: we capture the focused window id when the user starts
recording. After transcription, we reactivate that window before pasting —
this way the text always lands where the user was typing, regardless of
where focus drifted during recording/processing.
"""

from __future__ import annotations

import shutil
import subprocess


class PasteError(RuntimeError):
    pass


def _require(tool: str) -> str:
    path = shutil.which(tool)
    if path is None:
        raise PasteError(f"{tool!r} not found on PATH — install with: sudo apt install {tool}")
    return path


def get_active_window() -> str | None:
    """Return the X11 window id of the currently focused window, or None."""
    xdotool = _require("xdotool")
    proc = subprocess.run(
        [xdotool, "getactivewindow"],
        capture_output=True, text=True, check=False,
    )
    if proc.returncode != 0:
        return None
    wid = proc.stdout.strip()
    return wid or None


def activate_window(window_id: str) -> bool:
    xdotool = _require("xdotool")
    proc = subprocess.run(
        [xdotool, "windowactivate", "--sync", window_id],
        capture_output=True, check=False,
    )
    return proc.returncode == 0


def get_window_classes(window_id: str) -> tuple[str, ...]:
    """Return (instance, class) from WM_CLASS, via xprop. Empty on failure."""
    xprop = shutil.which("xprop")
    if xprop is None:
        return ()
    proc = subprocess.run(
        [xprop, "-id", window_id, "WM_CLASS"],
        capture_output=True, text=True, check=False,
    )
    if proc.returncode != 0:
        return ()
    # Line looks like:  WM_CLASS(STRING) = "instance", "Class"
    line = proc.stdout.strip()
    if "=" not in line:
        return ()
    rhs = line.split("=", 1)[1]
    # Pull out quoted strings
    parts = [p.strip().strip('"') for p in rhs.split(",")]
    return tuple(p for p in parts if p)


# App classes where Ctrl+V is unreliable (terminals, VS Code). For these
# we synthesise keystrokes via ``xdotool type`` — works universally.
_TYPE_CLASSES = {
    "gnome-terminal-server", "Gnome-terminal",
    "xterm", "XTerm", "UXTerm", "uxterm",
    "konsole", "Konsole",
    "Alacritty", "alacritty",
    "kitty", "Kitty", "xterm-kitty",
    "tilix", "Tilix",
    "xfce4-terminal", "Xfce4-terminal",
    "mate-terminal", "Mate-terminal",
    "terminator", "Terminator",
    "Code", "code",  # VS Code — may have integrated terminal focused
}


def copy_to_clipboard(text: str) -> None:
    xclip = _require("xclip")
    proc = subprocess.run(
        [xclip, "-selection", "clipboard"],
        input=text.encode("utf-8"),
        check=False,
    )
    if proc.returncode != 0:
        raise PasteError(f"xclip failed with exit code {proc.returncode}")


def send_paste() -> None:
    xdotool = _require("xdotool")
    proc = subprocess.run(
        [xdotool, "key", "--clearmodifiers", "ctrl+v"],
        check=False,
    )
    if proc.returncode != 0:
        raise PasteError(f"xdotool key ctrl+v failed with exit code {proc.returncode}")


def send_type(text: str, delay_ms: int = 8) -> None:
    """Type text keystroke-by-keystroke — works even where Ctrl+V doesn't."""
    xdotool = _require("xdotool")
    proc = subprocess.run(
        [xdotool, "type", "--clearmodifiers", "--delay", str(delay_ms), "--", text],
        check=False,
    )
    if proc.returncode != 0:
        raise PasteError(f"xdotool type failed with exit code {proc.returncode}")


def deliver(text: str, auto_paste: bool = True, target_window: str | None = None) -> str:
    """Copy to clipboard; if auto_paste, insert into target_window.

    Terminals and VS Code don't honour Ctrl+V, so for those we synthesise
    the text with ``xdotool type`` instead. Returns the method used:
    ``"clipboard"``, ``"paste"``, or ``"type"``.
    """
    copy_to_clipboard(text)
    if not auto_paste:
        return "clipboard"
    if target_window is not None:
        activate_window(target_window)
        classes = get_window_classes(target_window)
        if any(c in _TYPE_CLASSES for c in classes):
            send_type(text)
            return "type"
    send_paste()
    return "paste"
