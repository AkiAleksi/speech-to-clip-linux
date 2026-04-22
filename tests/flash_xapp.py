"""Minimal XApp.StatusIcon test: flashes red/green every 2s.

Run: .venv/bin/python tests/flash_xapp.py

If the panel icon flashes red/green, XApp updates work → bug is in our app.
If it stays one color, XApp updates are broken on this panel → switch approach.
"""

import tempfile

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("XApp", "1.0")
from gi.repository import GLib, Gtk, XApp
from PIL import Image, ImageDraw


def make_icon(color: tuple[int, int, int, int]) -> str:
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    ImageDraw.Draw(img).ellipse((6, 6, 58, 58), fill=color)
    path = tempfile.mktemp(suffix=".png")
    img.save(path, "PNG")
    return path


red = make_icon((230, 60, 60, 255))
green = make_icon((60, 220, 90, 255))

icon = XApp.StatusIcon()
icon.set_name("flash-test")
icon.set_icon_name(red)
icon.set_tooltip_text("Flash test — red")
icon.set_visible(True)

menu = Gtk.Menu()
quit_item = Gtk.MenuItem(label="Quit")
quit_item.connect("activate", lambda _: Gtk.main_quit())
menu.append(quit_item)
menu.show_all()
icon.set_secondary_menu(menu)
icon.set_primary_menu(menu)

state = [0]
def flash() -> bool:
    state[0] = 1 - state[0]
    if state[0]:
        icon.set_icon_name(green)
        icon.set_tooltip_text("Flash test — green")
        print("→ GREEN")
    else:
        icon.set_icon_name(red)
        icon.set_tooltip_text("Flash test — red")
        print("→ RED")
    return True


GLib.timeout_add_seconds(2, flash)
print("XApp flash test running — Ctrl+C to quit.")
print(f"Red icon: {red}")
print(f"Green icon: {green}")
Gtk.main()
