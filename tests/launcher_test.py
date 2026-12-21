"""Лаунчер: поиск, счётчик запусков, избранное. Окно не открывается, GTK не нужен."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "popups"))
import apps  # noqa: E402

def app(id, name, words=""):
    return apps.App(id, name, words)

CODE = app("code.desktop", "Visual Studio Code", "Text Editor vscode code")
CHROME = app("google-chrome.desktop", "Google Chrome", "Web Browser google-chrome-stable")
TELEGRAM = app("org.telegram.desktop.desktop", "Telegram", "chat im messenger")
DESIGNER = app("designer.desktop", "Qt Widgets Designer", "code interface")
FILES = app("thunar.desktop", "Файлы Thunar", "File Manager")
ALL = [CHROME, CODE, DESIGNER, TELEGRAM, FILES]

def names(query, usage=None):
    return [a.name for a in apps.search(ALL, query, usage or {})]

class Search(unittest.TestCase):
    def test_empty_query_shows_everything_most_used_first(self):
        found = names("", {"code.desktop": 5, "org.telegram.desktop.desktop": 9})
        self.assertEqual(found[:2], ["Telegram", "Visual Studio Code"])
        self.assertEqual(len(found), len(ALL))

    def test_name_beats_keywords(self):
        self.assertEqual(names("code", {"designer.desktop": 99})[0], "Visual Studio Code")

    def test_start_of_any_word(self):
        self.assertEqual(names("stu"), ["Visual Studio Code"])

    def test_letters_in_order_are_enough(self):
        self.assertEqual(names("vsc")[0], "Visual Studio Code")
        self.assertEqual(names("tlgrm"), ["Telegram"])

    def test_wrong_keyboard_layout(self):
        self.assertEqual(names("еудуп"), ["Telegram"])
        self.assertEqual(names("afqks")[0], "Файлы Thunar")

    def test_several_words(self):
        self.assertEqual(names("chrome goo"), ["Google Chrome"])

    def test_nothing_found(self):
        self.assertEqual(names("zzzz"), [])

class State(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)

    def test_history_is_taken_over_from_wofi(self):
        (self.home / ".cache").mkdir()
        (self.home / ".cache/wofi-drun").write_text(
            "495 /usr/share/applications/code.desktop\nмусор\n15 /usr/share/applications/google-chrome.desktop\n")
        self.assertEqual(apps.load_usage(self.home), {"code.desktop": 495, "google-chrome.desktop": 15})

    def test_count_survives_restart(self):
        apps.count_launch(self.home, "code.desktop")
        apps.count_launch(self.home, "code.desktop")
        self.assertEqual(apps.load_usage(self.home), {"code.desktop": 2})

    def test_broken_history_is_not_fatal(self):
        path = self.home / apps.USAGE
        path.parent.mkdir(parents=True)
        for text in ("{", "[]", '{"a": "b"}'):
            path.write_text(text)
            self.assertEqual(apps.load_usage(self.home), {}, text)

    def test_favourites_default_to_the_most_used(self):
        usage = {"code.desktop": 5, "google-chrome.desktop": 7, "gone.desktop": 100}
        self.assertEqual(apps.favourites(self.home, ALL, usage), [CHROME, CODE])

    def test_pinned_keep_their_order_and_missing_apps_are_skipped(self):
        apps.save_pinned(self.home, ["org.telegram.desktop.desktop", "gone.desktop", "code.desktop"])
        self.assertEqual(apps.favourites(self.home, ALL, {"google-chrome.desktop": 7}), [TELEGRAM, CODE])

    def test_toggle_starts_from_what_is_on_screen(self):
        usage = {"code.desktop": 5, "google-chrome.desktop": 7}
        apps.toggle_pinned(self.home, ALL, usage, TELEGRAM)
        self.assertEqual(apps.favourites(self.home, ALL, usage), [CHROME, CODE, TELEGRAM])
        apps.toggle_pinned(self.home, ALL, usage, CODE)
        self.assertEqual(apps.favourites(self.home, ALL, usage), [CHROME, TELEGRAM])

    def test_no_more_than_fit(self):
        many = [app(f"{n}.desktop", f"App {n}") for n in range(20)]
        apps.save_pinned(self.home, [a.id for a in many])
        self.assertEqual(len(apps.favourites(self.home, many, {})), apps.SLOTS)

class Terminal(unittest.TestCase):
    def test_field_codes_are_dropped(self):
        self.assertEqual(apps.argv("btop --x %U"), ["btop", "--x"])
        self.assertEqual(apps.argv('sh -c "echo 100%%" %f'), ["sh", "-c", "echo 100%"])

if __name__ == "__main__":
    unittest.main()
