#!/usr/bin/python3
"""Меню питания. Открывается по Super+Esc и по кнопке в панели, повторный запуск
закрывает.

На обоях — название выбранного действия и сколько компьютер уже работает,
внизу на стекле сами действия. Сама карточка — glass.py.

  ← →  Tab            выбрать
  Enter               выполнить
  буква под значком   выполнить сразу; раскладка не важна
  Esc / щелчок мимо   закрыть
"""
import subprocess
import sys
from collections import namedtuple

from apps import SWAP

WIDTH, HEIGHT = 880, 495    # 16:9, чтобы обои не обрезались
STRIP = 156                 # высота стекла с кнопками

Action = namedtuple("Action", "name title glyph key command")

# значки из lucide: lock-keyhole, door-open, moon-star, snowflake, refresh-ccw-dot, skull
ACTIONS = [
    Action("lock", "Блокировка", chr(0xE531), "l", ["hyprlock"]),
    # в Lua-сессии выход зовётся иначе, чем в старой
    Action("logout", "Выход", chr(0xE3D6), "e",
           ["sh", "-c", "hyprctl dispatch 'hl.dsp.exit()' | grep -q ok || hyprctl dispatch exit"]),
    Action("suspend", "Сон", chr(0xE410), "u", ["systemctl", "suspend"]),
    Action("hibernate", "Гибернация", chr(0xE165), "h", ["systemctl", "hibernate"]),
    Action("reboot", "Перезагрузка", chr(0xE4B2), "r", ["systemctl", "reboot"]),
    Action("shutdown", "Выключение", chr(0xE221), "s", ["systemctl", "poweroff"]),
]


def actions(can_hibernate):
    """Гибернация есть не на каждой машине: нужна подкачка и настроенный resume."""
    return [a for a in ACTIONS if can_hibernate or a.name != "hibernate"]


def by_key(char, acts):
    """Действие по букве; та же клавиша в русской раскладке тоже считается."""
    char = char.lower()
    if len(char) != 1 or not char.isalpha():
        return None
    for a in acts:
        if a.key in (char, char.translate(SWAP)):
            return a
    return None


def step(index, by, count):
    return (index + by) % count


def uptime(seconds):
    minutes = int(seconds) // 60
    days, hours, minutes = minutes // 1440, minutes // 60 % 24, minutes % 60
    if days:
        return f"{days} д {hours} ч"
    if hours:
        return f"{hours} ч {minutes} мин"
    return f"{minutes} мин" if minutes else "меньше минуты"


# ===== Окно =====
def main():
    import glass
    from glass import INSET, Gdk, Gio, GLib, Gtk, styled

    def can_hibernate():
        try:
            bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
            answer = bus.call_sync("org.freedesktop.login1", "/org/freedesktop/login1",
                                   "org.freedesktop.login1.Manager", "CanHibernate",
                                   None, None, Gio.DBusCallFlags.NONE, 1000, None)
            return answer.unpack()[0] == "yes"
        except GLib.Error:
            return False

    def since_boot():
        try:
            with open("/proc/uptime") as f:
                return "В сети " + uptime(float(f.read().split()[0]))
        except (OSError, ValueError, IndexError):
            return ""

    class Menu(glass.Popup):
        def __init__(self, app):
            self.acts = actions(can_hibernate())
            self.at = 0     # блокировка: случайный Enter ничего не сломает
            face = glass.Card(WIDTH, HEIGHT, shade=(0.05, 0.8),
                              panel=(INSET, HEIGHT - INSET - STRIP, WIDTH - 2 * INSET, STRIP))
            super().__init__(app, "power-menu", face)
            styled(self, "backdrop")
            face.add(self.build())
            self.mark()

        def build(self):
            column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)

            words = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.END)
            words.set_margin_start(36)
            words.set_margin_bottom(22)
            self.title = styled(Gtk.Label(xalign=0), "title")
            words.add(self.title)
            words.add(styled(Gtk.Label(label=since_boot(), xalign=0), "sub"))
            column.pack_start(words, True, True, 0)

            row = Gtk.Box(homogeneous=True, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
            row.set_size_request(-1, STRIP)
            row.set_margin_bottom(INSET)
            self.tiles = []
            for n, act in enumerate(self.acts):
                tile = styled(Gtk.Button(relief=Gtk.ReliefStyle.NONE, can_focus=False), "tile")
                inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9,
                                valign=Gtk.Align.CENTER)
                inner.add(styled(Gtk.Label(label=act.glyph, halign=Gtk.Align.CENTER), "icon"))
                inner.add(styled(Gtk.Label(label=act.key.upper()), "key"))
                tile.add(inner)
                tile.connect("clicked", lambda _b, act=act: self.run(act))
                tile.connect("enter-notify-event", lambda _b, _e, n=n: self.select(n))
                row.add(tile)
                self.tiles.append(tile)
            column.pack_end(row, False, False, 0)
            return column

        def select(self, n):
            self.at = n
            self.mark()

        def mark(self):
            self.title.set_text(self.acts[self.at].title)
            for n, tile in enumerate(self.tiles):
                ctx = tile.get_style_context()
                (ctx.add_class if n == self.at else ctx.remove_class)("on")

        def run(self, act):
            # сначала убрать слой: он лежит поверх всего, в том числе экрана блокировки
            self.hide()
            subprocess.Popen(act.command, start_new_session=True, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.close()

        def on_key(self, key, event):
            held = event.state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.MOD1_MASK
                                  | Gdk.ModifierType.SUPER_MASK | Gdk.ModifierType.MOD4_MASK)
            moves = {"Left": -1, "Right": 1, "Tab": 1, "ISO_Left_Tab": -1}
            if key in moves:
                self.select(step(self.at, moves[key], len(self.acts)))
            elif key in ("Return", "KP_Enter"):
                self.run(self.acts[self.at])
            elif not held:
                act = by_key(chr(Gdk.keyval_to_unicode(event.keyval) or 32), self.acts)
                if not act:
                    return False
                self.run(act)
            else:
                return False
            return True

    return glass.run("local.power.menu", "power_menu.css", Menu)


if __name__ == "__main__":
    sys.exit(main())
