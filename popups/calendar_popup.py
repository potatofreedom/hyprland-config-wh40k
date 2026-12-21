#!/usr/bin/python3
"""Календарь под часами."""
import calendar
import sys
from datetime import date, datetime

WIDTH, HEIGHT = 720, 404
TOP = 54
PANEL = 356

MONTHS = ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль",
          "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]
MONTHS_OF = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля",
             "августа", "сентября", "октября", "ноября", "декабря"]
DAYS = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
DAYS_SHORT = ["ПН", "ВТ", "СР", "ЧТ", "ПТ", "СБ", "ВС"]

def weeks(year, month):
    """Шесть недель с понедельника. Всегда шесть, чтобы карточка не прыгала."""
    first = date(year, month, 1).toordinal()
    start = first - calendar.weekday(year, month, 1)
    last = date.max.toordinal()
    return [[date.fromordinal(min(max(start + 7 * w + d, 1), last)) for d in range(7)]
            for w in range(6)]

def shift(year, month, by):
    n = year * 12 + month - 1 + by
    n = min(max(n, 12), 9999 * 12 + 11)
    return n // 12, n % 12 + 1

def long_date(day):
    return f"{DAYS[day.weekday()]}, {day.day} {MONTHS_OF[day.month - 1]}"

def month_title(year, month):
    return f"{MONTHS[month - 1]} {year}"

def main():
    import glass
    from glass import INSET, Gdk, GLib, Gtk, styled

    class Calendar(glass.Popup):
        def __init__(self, app):
            face = glass.Card(WIDTH, HEIGHT, panel=(WIDTH - PANEL - INSET, PANEL))
            super().__init__(app, "calendar", face, top=TOP)
            self.today = date.today()
            self.shown = (self.today.year, self.today.month)
            self.scrolled = 0.0
            face.add(self.build())
            self.connect("scroll-event", self.on_scroll)
            self.fill()
            self.tick()
            GLib.timeout_add_seconds(1, self.tick)

        def build(self):
            row = Gtk.Box()

            left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.END)
            left.set_margin_start(28)
            left.set_margin_bottom(24)
            self.clock = styled(Gtk.Label(xalign=0), "time")
            self.day = styled(Gtk.Label(xalign=0), "date")
            left.add(self.clock)
            left.add(self.day)
            row.pack_start(left, True, True, 0)

            right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            right.set_size_request(PANEL - 32, -1)
            right.set_margin_end(INSET + 16)
            right.set_margin_top(INSET + 12)
            right.set_margin_bottom(INSET + 10)

            head = Gtk.Box()
            self.title = styled(Gtk.Button(relief=Gtk.ReliefStyle.NONE), "month")
            self.title.connect("clicked", lambda _b: self.go_today())
            head.pack_start(self.title, False, False, 0)
            for glyph, by in ((chr(0xE06F), 1), (chr(0xE06E), -1)):
                b = styled(Gtk.Button(label=glyph, relief=Gtk.ReliefStyle.NONE), "nav")
                b.connect("clicked", lambda _b, by=by: self.move(by))
                head.pack_end(b, False, False, 0)
            right.pack_start(head, False, False, 0)

            grid = Gtk.Grid(column_homogeneous=True, row_homogeneous=True)
            for col, name in enumerate(DAYS_SHORT):
                grid.attach(styled(Gtk.Label(label=name), "weekday"), col, 0, 1, 1)
            self.cells = []
            for n in range(42):
                cell = Gtk.Label(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
                styled(cell, "day")
                grid.attach(cell, n % 7, n // 7 + 1, 1, 1)
                self.cells.append(cell)
            right.pack_start(grid, True, True, 0)
            row.pack_end(right, False, False, 0)
            return row

        def fill(self):
            year, month = self.shown
            self.title.set_label(month_title(year, month))
            days = [d for week in weeks(year, month) for d in week]
            for cell, d in zip(self.cells, days):
                cell.set_text(str(d.day))
                ctx = cell.get_style_context()
                for name, on in (("other", d.month != month), ("weekend", d.weekday() > 4),
                                 ("today", d == self.today)):
                    (ctx.add_class if on else ctx.remove_class)(name)

        def tick(self):
            now = datetime.now()
            self.clock.set_text(now.strftime("%H:%M"))
            self.day.set_text(long_date(now.date()))
            if now.date() != self.today:
                self.today = now.date()
                self.fill()
            return True

        def move(self, by):
            self.shown = shift(*self.shown, by)
            self.fill()

        def go_today(self):
            self.shown = (self.today.year, self.today.month)
            self.fill()

        def on_scroll(self, _widget, event):
            if event.direction != Gdk.ScrollDirection.SMOOTH:
                return True
            self.scrolled += event.delta_y
            step = int(self.scrolled)
            self.scrolled -= step
            if step:
                self.move(1 if step > 0 else -1)
            return True

        def on_key(self, key, _event):
            steps = {"Left": -1, "Right": 1, "Up": -12, "Down": 12, "Page_Up": -1, "Page_Down": 1}
            if key == "Home":
                self.go_today()
            elif key in steps:
                self.move(steps[key])
            else:
                return False
            return True

    return glass.run("local.calendar.popup", "calendar.css", Calendar)

if __name__ == "__main__":
    sys.exit(main())
