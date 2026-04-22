"""Systray icon for Cinnamon / Linux Mint via XAppStatusIcon.

Why not AppIndicator: Cinnamon's panel bridges AppIndicator to its own
XApp StatusIcon protocol, and the bridge doesn't reliably propagate icon
updates. Going directly to XApp.StatusIcon avoids the bridge — updates
show up instantly.

We pre-generate one PNG per state in ``CACHE_DIR/icons`` and switch the
icon by calling ``set_icon_name(absolute_path)``.
"""

from __future__ import annotations

import enum
import signal
from pathlib import Path
from typing import Callable

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("XApp", "1.0")
from gi.repository import GLib, Gtk, XApp  # noqa: E402

from PIL import Image, ImageDraw  # noqa: E402

from .config import CACHE_DIR  # noqa: E402


class State(enum.Enum):
    LOADING = "loading"
    IDLE = "idle"
    RECORDING = "recording"
    TRANSCRIBING = "transcribing"
    ERROR = "error"


_COLORS: dict[State, tuple[int, int, int, int]] = {
    State.LOADING: (120, 120, 120, 160),
    State.IDLE: (200, 200, 200, 255),
    State.RECORDING: (60, 220, 90, 255),
    State.TRANSCRIBING: (240, 180, 40, 255),
    State.ERROR: (230, 70, 70, 255),
}

_SIZE = 64
_ICON_DIR = CACHE_DIR / "icons"


def _render(state: State) -> Image.Image:
    img = Image.new("RGBA", (_SIZE, _SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    color = _COLORS[state]
    pad = 6
    draw.ellipse((pad, pad, _SIZE - pad, _SIZE - pad), fill=color)
    draw.line(
        [(14, 32), (22, 20), (32, 44), (42, 20), (50, 32)],
        fill=(30, 30, 30, 220),
        width=3,
    )
    return img


def _generate_icon_files() -> dict[State, Path]:
    _ICON_DIR.mkdir(parents=True, exist_ok=True)
    paths: dict[State, Path] = {}
    for state in State:
        path = _ICON_DIR / f"stc-{state.value}.png"
        _render(state).save(path, "PNG")
        paths[state] = path
    return paths


class TrayIcon:
    def __init__(self, on_quit: Callable[[], None]) -> None:
        self._on_quit_cb = on_quit
        self._state = State.LOADING
        self._icon_paths = _generate_icon_files()

        self._icon = XApp.StatusIcon()
        self._icon.set_name("speech-to-clip")
        self._icon.set_icon_name(str(self._icon_paths[self._state]))
        self._icon.set_tooltip_text("Speech to Clip — loading…")
        self._icon.set_visible(True)

        self._status_item = Gtk.MenuItem(label="Status: loading…")
        self._status_item.set_sensitive(False)

        menu = Gtk.Menu()
        menu.append(self._status_item)
        menu.append(Gtk.SeparatorMenuItem())
        quit_item = Gtk.MenuItem(label="Quit")
        quit_item.connect("activate", self._on_quit_clicked)
        menu.append(quit_item)
        menu.show_all()

        # Same menu for left- and right-click.
        self._icon.set_primary_menu(menu)
        self._icon.set_secondary_menu(menu)

    # ---- public API (thread-safe) --------------------------------------

    def set_state(self, state: State, detail: str = "") -> None:
        GLib.idle_add(self._apply_state, state, detail)

    def run(self) -> None:
        GLib.unix_signal_add(GLib.PRIORITY_HIGH, signal.SIGINT, self._sigint_quit)
        Gtk.main()

    # ---- internals -----------------------------------------------------

    def _apply_state(self, state: State, detail: str) -> bool:
        self._state = state
        self._icon.set_icon_name(str(self._icon_paths[state]))
        tooltip = f"Speech to Clip — {state.value}"
        if detail:
            tooltip += f": {detail}"
        self._icon.set_tooltip_text(tooltip)
        self._status_item.set_label(f"Status: {state.value}")
        return False

    def _on_quit_clicked(self, _item: Gtk.MenuItem) -> None:
        self._on_quit_cb()
        Gtk.main_quit()

    def _sigint_quit(self) -> bool:
        self._on_quit_cb()
        Gtk.main_quit()
        return False
