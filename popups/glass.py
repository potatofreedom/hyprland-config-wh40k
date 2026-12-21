"""Общее для всплывающих окон (календарь, лаунчер, меню питания): карточка с обоями и матовым
стеклом, прозрачный слой под ней и закрытие по Esc, щелчку мимо и повторному запуску.

Картинку ~/.cache/theme/wallpaper-small.jpg и цвета ~/.config/popups/colors.css
кладёт theme.py при смене обоев.
"""
import math
import os
import signal
import sys
from pathlib import Path

import cairo
import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, GtkLayerShell  # noqa: E402

HERE = Path(__file__).resolve().parent
CACHE = Path.home() / ".cache" / "theme"
COLORS = Path.home() / ".config" / "popups" / "colors.css"

RADIUS = 22     # столько же у .card в css
INSET = 12      # отступ стекла от края карточки


def styled(widget, *classes):
    for c in classes:
        widget.get_style_context().add_class(c)
    return widget


def _wallpaper(width, height):
    for name in ("wallpaper-small.jpg", "wallpaper.img"):
        try:
            pic = GdkPixbuf.Pixbuf.new_from_file(str(CACHE / name))
        except GLib.Error:
            continue
        k = max(width / pic.get_width(), height / pic.get_height())
        w, h = math.ceil(pic.get_width() * k), math.ceil(pic.get_height() * k)
        pic = pic.scale_simple(w, h, GdkPixbuf.InterpType.BILINEAR)
        return pic.new_subpixbuf((w - width) // 2, (h - height) // 2, width, height)
    return None


def _frosted(pic):
    # размытие без лишних библиотек: сильно уменьшить и плавно растянуть обратно
    w, h = pic.get_width(), pic.get_height()
    for k in (4, 16, 8, 4, 1):
        pic = pic.scale_simple(max(w // k, 1), max(h // k, 1), GdkPixbuf.InterpType.BILINEAR)
    return pic


def _rounded(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


class Card(Gtk.EventBox):
    """Обои во всю карточку, книзу темнее; на полосе panel — стекло.
    panel = (x, ширина) — во всю высоту, или (x, y, ширина, высота)."""

    def __init__(self, width, height, panel, shade=(0.10, 0.88)):
        super().__init__(visible_window=False, above_child=False)
        self.set_size_request(width, height)
        self.size, self.panel, self.shade = (width, height), panel, shade
        self.picture = _wallpaper(width, height)
        self.glass = _frosted(self.picture) if self.picture else None
        self.face = None
        self.connect("draw", self.paint)

    def paint(self, _widget, cr):
        # рисуем один раз: иначе каждая буква в поиске перерисовывала бы обои
        scale = self.get_scale_factor()
        if self.face is None or self.face.get_device_scale()[0] != scale:
            width, height = self.size
            self.face = cairo.ImageSurface(cairo.Format.ARGB32, width * scale, height * scale)
            self.face.set_device_scale(scale, scale)
            self.render(cairo.Context(self.face))
        cr.set_source_surface(self.face, 0, 0)
        cr.paint()
        return False

    def render(self, cr):
        ok, bg = self.get_style_context().lookup_color("bg")
        r, g, b = (bg.red, bg.green, bg.blue) if ok else (0.07, 0.07, 0.07)
        width, height = self.size
        _rounded(cr, 0, 0, width, height, RADIUS)
        cr.clip()
        cr.set_source_rgb(r, g, b)
        cr.paint()
        if self.picture:
            Gdk.cairo_set_source_pixbuf(cr, self.picture, 0, 0)
            cr.paint()
        shade = cairo.LinearGradient(0, height * 0.25, 0, height)
        shade.add_color_stop_rgba(0, r, g, b, self.shade[0])
        shade.add_color_stop_rgba(1, r, g, b, self.shade[1])
        cr.set_source(shade)
        cr.paint()

        x, y, w, h = self.panel if len(self.panel) == 4 else (
            self.panel[0], INSET, self.panel[1], height - 2 * INSET)
        _rounded(cr, x, y, w, h, RADIUS - 8)
        cr.save()
        cr.clip_preserve()
        if self.glass:
            Gdk.cairo_set_source_pixbuf(cr, self.glass, 0, 0)
            cr.paint()
        cr.set_source_rgba(r, g, b, 0.70)
        cr.paint()
        cr.restore()
        cr.set_source_rgba(1, 1, 1, 0.11)
        cr.set_line_width(1)
        cr.stroke()

        _rounded(cr, 0.5, 0.5, width - 1, height - 1, RADIUS)
        cr.set_source_rgba(1, 1, 1, 0.16)
        cr.stroke()


class Popup(Gtk.ApplicationWindow):
    """Прозрачный слой на весь экран с карточкой. top — отступ сверху, None — по центру."""

    resident = False    # True — прятать окно вместо закрытия, см. Resident

    def __init__(self, app, namespace, face, top=None):
        super().__init__(application=app)
        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_namespace(self, namespace)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_exclusive_zone(self, -1)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.EXCLUSIVE)
        for edge in (GtkLayerShell.Edge.TOP, GtkLayerShell.Edge.BOTTOM,
                     GtkLayerShell.Edge.LEFT, GtkLayerShell.Edge.RIGHT):
            GtkLayerShell.set_anchor(self, edge, True)
        visual = self.get_screen().get_rgba_visual()
        if visual:
            self.set_visual(visual)

        self.card = styled(Gtk.Box(), "card")    # держит тень
        self.card.set_halign(Gtk.Align.CENTER)
        self.card.set_valign(Gtk.Align.CENTER if top is None else Gtk.Align.START)
        self.card.set_margin_top(top or 0)
        self.card.add(face)
        self.add(self.card)

        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.SCROLL_MASK
                        | Gdk.EventMask.SMOOTH_SCROLL_MASK)
        self.connect("button-press-event", self._on_click)
        self.connect("key-press-event", self._on_key)

    def dismiss(self):
        if self.resident:
            self.hide()
            self.on_hidden()
        else:
            self.close()

    def on_hidden(self):
        """Переопределить: привести окно в порядок к следующему показу."""

    def on_key(self, _key, _event):
        """Переопределить; вернуть True, если клавиша обработана."""
        return False

    def _on_key(self, _widget, event):
        key = Gdk.keyval_name(event.keyval)
        if key == "Escape":
            self.dismiss()
            return True
        return self.on_key(key, event)

    def _on_click(self, _widget, event):
        box = self.card.get_allocation()
        inside = (box.x <= event.x_root < box.x + box.width
                  and box.y <= event.y_root < box.y + box.height)
        if not inside:
            self.dismiss()
        return True


class Styles:
    def __init__(self, css_name):
        self.paths = (COLORS, HERE / css_name)
        self.providers = []

    def load(self):
        screen = Gdk.Screen.get_default()
        for css in self.providers:
            Gtk.StyleContext.remove_provider_for_screen(screen, css)
        self.providers = []
        for path in self.paths:
            css = Gtk.CssProvider()
            try:
                css.load_from_path(str(path))
            except GLib.Error as err:
                print(f"{path}: {err.message}", file=sys.stderr)
                continue
            Gtk.StyleContext.add_provider_for_screen(screen, css, Gtk.STYLE_PROVIDER_PRIORITY_USER)
            self.providers.append(css)


class Resident:
    """Держит окно готовым и спрятанным: показать его — дело одного кадра.

    Показывает и прячет по сигналу USR1. Номер процесса лежит в pid-файле,
    его читает popups/launcher. Сменились обои или список программ — окно
    собирается заново, пока его не видно.
    """

    def __init__(self, app, styles, make_window, pid_name):
        self.app, self.styles, self.make_window = app, styles, make_window
        self.window, self.timer = None, 0
        self.build()

        self.watched = [Gio.AppInfoMonitor.get()]
        for path in (COLORS, CACHE / "wallpaper-small.jpg"):
            self.watched.append(Gio.File.new_for_path(str(path)).monitor_file(
                Gio.FileMonitorFlags.WATCH_MOVES, None))
        for monitor in self.watched:
            monitor.connect("changed", lambda *_: self.rebuild_later())

        # приоритет не выше событий GDK: иначе показ окна вклинится в чтение
        # сокета Wayland и будет вечно ждать ответа, который никто не прочтёт
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGUSR1, self.toggle)
        # только теперь: без обработчика USR1 просто убил бы процесс
        pid = f"{pid_name}-{os.environ.get('WAYLAND_DISPLAY', '')}.pid"
        Path(GLib.get_user_runtime_dir(), pid).write_text(f"{os.getpid()}\n")

    def build(self):
        self.timer = 0
        if self.window and self.window.get_visible():
            return self.rebuild_later()     # не из-под рук
        old = self.window
        self.styles.load()
        self.window = self.make_window(self.app)
        self.window.resident = True
        # экран отключили вместе с окном: спрятать, а не закрыть
        self.window.connect("delete-event", lambda w, _e: w.dismiss() or True)
        self.window.get_child().show_all()
        self.warm_up()
        if old:
            old.destroy()
        return False

    def warm_up(self):
        # GTK грузит значки и шрифты при первой отрисовке; рисуем её за кадром,
        # чтобы и самое первое открытие не тормозило
        card = self.window.card
        self.window.remove(card)
        stage = Gtk.OffscreenWindow()
        stage.add(card)
        stage.show()
        size = stage.get_preferred_size().natural_size
        area = Gdk.Rectangle()
        area.width, area.height = size.width, size.height
        stage.size_allocate(area)
        stage.draw(cairo.Context(cairo.ImageSurface(cairo.Format.ARGB32, size.width, size.height)))
        stage.remove(card)
        stage.destroy()
        self.window.add(card)

    def rebuild_later(self):
        # theme.py пишет несколько файлов подряд, ждём последний
        if self.timer:
            GLib.source_remove(self.timer)
        self.timer = GLib.timeout_add(400, self.build)
        return False

    def toggle(self):
        if self.window.get_visible():
            self.window.dismiss()
        else:
            self.window.show()
        return True


def run(app_id, css_name, make_window, resident=None):
    """resident — имя pid-файла: остаться в памяти и открываться сразу."""
    hidden = "--hidden" in sys.argv[1:]     # автозапуск: приготовиться, но не показывать
    state = {}

    def activate(app):
        if resident:
            if "keeper" not in state:
                app.hold()
                state["keeper"] = Resident(app, Styles(css_name), make_window, resident)
                if hidden:
                    return
            state["keeper"].toggle()
            return
        # второй запуск приходит сюда же, в уже работающую программу
        window = app.get_active_window()
        if window:
            window.close()
            return
        Styles(css_name).load()
        make_window(app).show_all()

    app = Gtk.Application(application_id=app_id, flags=Gio.ApplicationFlags.FLAGS_NONE)
    app.connect("activate", activate)
    app.register(None)
    if hidden and app.get_is_remote():
        return 0
    return app.run(None)
