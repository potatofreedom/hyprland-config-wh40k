#!/usr/bin/python3
"""Лаунчер. Открывается по Super+D и по шестерёнке в панели, повторный запуск закрывает.
Живёт в памяти спрятанным, чтобы открываться сразу; будит его popups/launcher.

Слева поиск и все приложения (чаще запускаемые выше), справа на обоях избранное.

  печатать              поиск; раскладка не важна
  ↑ ↓ Enter             выбрать и запустить
  Alt+1 … Alt+6         запустить из избранного
  правая кнопка мыши    закрепить в избранном или убрать
  Esc / щелчок мимо     закрыть
"""
import subprocess
import sys
from pathlib import Path

import apps

WIDTH, HEIGHT = 896, 504    # 16:9, как у календаря
LIST = 560                  # ширина стекла со списком
FAVS_ON_LEFT = False        # True — поменять половины местами
HOME = Path.home()


def main():
    import glass
    from gi.repository import Pango
    from glass import INSET, Gdk, Gio, GLib, Gtk, styled

    def installed():
        """{id: (App, Gio.DesktopAppInfo)}"""
        found = {}
        for info in Gio.AppInfo.get_all():
            if not info.should_show():
                continue
            words = [info.get_generic_name(), info.get_description(), info.get_executable(),
                     *(info.get_keywords() or [])]
            app = apps.App(info.get_id(), info.get_display_name(), " ".join(w for w in words if w))
            found[app.id] = (app, info)
        return found

    def icon(info, size):
        gicon = info.get_icon() or Gio.ThemedIcon.new("application-x-executable")
        image = Gtk.Image.new_from_gicon(gicon, Gtk.IconSize.DND)
        image.set_pixel_size(size)
        return image

    def title(app):
        name = Gtk.Label(label=app.name, xalign=0)
        name.set_ellipsize(Pango.EllipsizeMode.END)
        name.set_max_width_chars(1)     # иначе длинное имя раздвинет карточку
        return name

    class Launcher(glass.Popup):
        def __init__(self, app):
            x = WIDTH - LIST - INSET if FAVS_ON_LEFT else INSET
            face = glass.Card(WIDTH, HEIGHT, panel=(x, LIST), shade=(0.10, 0.55))
            super().__init__(app, "launcher", face)
            self.infos = installed()
            self.apps = [a for a, _info in self.infos.values()]
            self.usage = apps.load_usage(HOME)

            row = Gtk.Box()
            put = (row.pack_end, row.pack_start) if FAVS_ON_LEFT else (row.pack_start, row.pack_end)
            put[0](self.build_list(), False, False, 0)
            put[1](self.build_favourites(), False, False, 0)
            face.add(row)
            self.fill_favourites()
            self.refresh()
            self.entry.grab_focus()

        def on_hidden(self):
            self.usage = apps.load_usage(HOME)
            if self.entry.get_text():
                self.entry.set_text("")     # список обновится сам
            else:
                self.refresh()
            self.fill_favourites()

        # ===== Поиск и список =====
        def build_list(self):
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            box.set_size_request(LIST - 28, -1)
            box.set_margin_start(14 if FAVS_ON_LEFT else INSET + 14)
            box.set_margin_end(INSET + 14 if FAVS_ON_LEFT else 14)
            box.set_margin_top(INSET + 14)
            box.set_margin_bottom(INSET + 11)   # ровно восемь строк

            field = styled(Gtk.Box(), "search")
            field.pack_start(styled(Gtk.Label(label=chr(0xE151)), "glyph"), False, False, 0)
            self.entry = Gtk.Entry()
            self.entry.connect("changed", lambda _e: self.refresh())
            self.entry.connect("activate", lambda _e: self.launch_selected())
            # своя подсказка: встроенную GTK прячет, как только поле в фокусе
            self.hint = styled(Gtk.Label(label="Найти приложение", xalign=0), "hint")
            stack = Gtk.Overlay()
            stack.add(self.entry)
            stack.add_overlay(self.hint)
            stack.set_overlay_pass_through(self.hint, True)
            field.pack_start(stack, True, True, 0)
            box.pack_start(field, False, False, 0)

            self.list = Gtk.ListBox(activate_on_single_click=True)
            self.rows = {}
            for app, info in self.infos.values():
                line = Gtk.Box(spacing=14)
                line.pack_start(icon(info, 30), False, False, 0)
                line.pack_start(title(app), True, True, 0)
                row = Gtk.ListBoxRow()
                row.app = app
                row.add(line)
                self.rows[app.id] = row
                self.list.add(row)
            nothing = styled(Gtk.Label(label="Ничего не найдено"), "nothing")
            nothing.show()
            self.list.set_placeholder(nothing)
            self.order = {}
            self.list.set_filter_func(lambda row: row.app.id in self.order)
            self.list.set_sort_func(lambda a, b: self.order.get(a.app.id, 0) - self.order.get(b.app.id, 0))
            self.list.connect("row-activated", lambda _l, row: self.launch(row.app))
            self.list.connect("button-press-event", self.on_list_click)
            self.scroll = Gtk.ScrolledWindow()
            # полосы прокрутки не видно, но колесо работает
            self.scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.EXTERNAL)
            self.scroll.add(self.list)
            box.pack_start(self.scroll, True, True, 0)
            return box

        def refresh(self):
            self.hint.set_opacity(0 if self.entry.get_text() else 1)
            found = apps.search(self.apps, self.entry.get_text(), self.usage)
            self.order = {a.id: n for n, a in enumerate(found)}
            self.list.invalidate_filter()
            self.list.invalidate_sort()
            self.list.select_row(self.rows[found[0].id] if found else None)
            self.scroll.get_vadjustment().set_value(0)

        def step(self, by):
            row = self.list.get_selected_row()
            if not row:
                return
            near = self.list.get_row_at_index(row.get_index() + by) if row.get_index() + by >= 0 else None
            # после последнего найденного идут скрытые строки
            if not near or near.app.id not in self.order:
                return
            self.list.select_row(near)
            box, adj = near.get_allocation(), self.scroll.get_vadjustment()
            adj.clamp_page(box.y, box.y + box.height)

        def on_list_click(self, _list, event):
            if event.button != Gdk.BUTTON_SECONDARY:
                return False
            row = self.list.get_row_at_y(int(event.y))
            if row:
                self.toggle(row.app)
            return True

        # ===== Избранное =====
        def build_favourites(self):
            self.favs = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8,
                                valign=Gtk.Align.CENTER)
            self.favs.set_size_request(WIDTH - LIST - INSET - 40, -1)
            self.favs.set_margin_start(20)
            self.favs.set_margin_end(20)
            return self.favs

        def fill_favourites(self):
            for child in self.favs.get_children():
                child.destroy()
            self.shown = apps.favourites(HOME, self.apps, self.usage)
            for n, app in enumerate(self.shown, 1):
                line = Gtk.Box(spacing=13)
                line.pack_start(icon(self.infos[app.id][1], 34), False, False, 0)
                line.pack_start(title(app), True, True, 0)
                line.pack_end(styled(Gtk.Label(label=str(n)), "number"), False, False, 0)
                button = styled(Gtk.Button(can_focus=False), "fav")
                button.add(line)
                button.connect("clicked", lambda _b, app=app: self.launch(app))
                button.connect("button-press-event", self.on_fav_click, app)
                self.favs.pack_start(button, False, False, 0)
            self.favs.show_all()

        def on_fav_click(self, _button, event, app):
            if event.button != Gdk.BUTTON_SECONDARY:
                return False
            self.toggle(app)
            return True

        def toggle(self, app):
            apps.toggle_pinned(HOME, self.apps, self.usage, app)
            # не прямо сейчас: щелчок пришёл из кнопки, которую удалим
            GLib.idle_add(self.fill_favourites)

        # ===== Запуск =====
        def launch_selected(self):
            row = self.list.get_selected_row()
            if row:
                self.launch(row.app)

        def launch(self, app):
            info = self.infos[app.id][1]
            apps.count_launch(HOME, app.id)
            try:
                if info.get_boolean("Terminal"):
                    # GLib про kitty не знает
                    subprocess.Popen(["kitty", "-e", *apps.argv(info.get_commandline() or "")],
                                     start_new_session=True, cwd=info.get_string("Path") or HOME)
                else:
                    info.launch([], self.get_display().get_app_launch_context())
                    # часть программ запускается через D-Bus; дождаться, пока просьба уйдёт
                    Gio.bus_get_sync(Gio.BusType.SESSION).flush_sync()
            except (GLib.Error, OSError, ValueError) as err:
                subprocess.Popen(["notify-send", app.name, f"Не запустилось: {err}"])
            self.dismiss()

        def on_key(self, key, event):
            if event.state & Gdk.ModifierType.MOD1_MASK and key.isdigit():
                n = int(key) - 1
                if 0 <= n < len(self.shown):
                    self.launch(self.shown[n])
            elif key in ("Up", "Down"):
                self.step(-1 if key == "Up" else 1)
            elif key in ("Page_Up", "Page_Down"):
                for _ in range(7):
                    self.step(-1 if key == "Page_Up" else 1)
            else:
                return False
            return True

    return glass.run("local.launcher.popup", "launcher.css", Launcher, resident="launcher")


if __name__ == "__main__":
    sys.exit(main())
