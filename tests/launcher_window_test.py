"""Окно лаунчера: что запускает Enter и куда идут стрелки. Окно собирается, но не показывается."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

HOME = Path(tempfile.mkdtemp())
DATA = HOME / "share"
(DATA / "applications").mkdir(parents=True)
for name, title in (("editor", "Alpha Editor"), ("notes", "Beta Notes"), ("player", "Alpha Player")):
    (DATA / "applications" / f"{name}.desktop").write_text(
        f"[Desktop Entry]\nType=Application\nName={title}\nExec=true\n")
os.environ["XDG_DATA_DIRS"] = str(DATA)
os.environ["XDG_DATA_HOME"] = str(HOME / "none")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "popups"))
import apps  # noqa: E402

try:
    import glass  # noqa: E402
    from glass import Gdk, Gtk  # noqa: E402
    READY = Gtk.init_check()[0]
except Exception:
    READY = False

class Fake:
    def __init__(self, info, log):
        self.info, self.log = info, log

    def get_boolean(self, _key):
        return False

    def get_icon(self):
        return self.info.get_icon()

    def launch(self, _files, _context):
        self.log.append(self.info.get_id())
        return True

def key(name, state=0):
    event = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
    event.keyval = Gdk.keyval_from_name(name)
    event.state = state
    return event

@unittest.skipUnless(READY, "нет экрана")
class Window(unittest.TestCase):
    def setUp(self):
        import launcher
        launcher.HOME = HOME
        apps._write(HOME / apps.USAGE, '{"notes.desktop": 9, "editor.desktop": 5, "player.desktop": 1}')
        made = {}
        run, glass.run = glass.run, lambda _id, _css, make, resident=None: made.update(make=make)
        try:
            launcher.main()
        finally:
            glass.run = run
        self.log = []
        self.w = made["make"](None)
        self.w.resident = True
        self.w.infos = {i: (a, Fake(info, self.log)) for i, (a, info) in self.w.infos.items()}
        self.w.get_child().show_all()

    def tearDown(self):
        self.w.destroy()

    def selected(self):
        return self.w.list.get_selected_row().app.name

    def click(self, app_id):
        row = self.w.rows[app_id]
        row.grab_focus()
        self.w.list.emit("row-activated", row)

    def test_enter_starts_the_highlighted_app(self):
        self.assertEqual(self.selected(), "Beta Notes")
        self.w._on_key(self.w, key("Return"))
        self.assertEqual(self.log, ["notes.desktop"])

    def test_enter_after_a_mouse_click_starts_the_highlighted_app_not_the_clicked_one(self):
        self.click("player.desktop")
        self.log.clear()
        self.assertEqual(self.selected(), "Beta Notes")
        if not self.w._on_key(self.w, key("Return")):
            self.w.activate_focus()
        self.assertEqual(self.log, ["notes.desktop"])

    def test_typing_works_after_a_mouse_click(self):
        self.click("player.desktop")
        self.assertIs(self.w.get_focus(), self.w.entry)

    def test_enter_does_not_start_the_app_twice(self):
        handled = self.w._on_key(self.w, key("Return"))
        if not handled:
            self.w.activate_focus()
        self.assertEqual(len(self.log), 1)

    def test_down_moves_through_search_results(self):
        self.w.entry.set_text("alpha")
        self.assertEqual(self.selected(), "Alpha Editor")
        self.w._on_key(self.w, key("Down"))
        self.assertEqual(self.selected(), "Alpha Player")
        self.w._on_key(self.w, key("Return"))
        self.assertEqual(self.log, ["player.desktop"])

    def test_down_stops_at_the_last_result(self):
        self.w.entry.set_text("alpha")
        for _ in range(5):
            self.w._on_key(self.w, key("Down"))
        self.assertEqual(self.selected(), "Alpha Player")

if __name__ == "__main__":
    unittest.main()
