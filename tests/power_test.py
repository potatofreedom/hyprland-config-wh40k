"""Меню питания: какие действия, какие клавиши. Окно не открывается, GTK не нужен."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "popups"))
import power_menu as menu  # noqa: E402


class Actions(unittest.TestCase):
    def names(self, **kw):
        return [a.name for a in menu.actions(**kw)]

    def test_safe_first_and_power_off_last(self):
        self.assertEqual(self.names(can_hibernate=True),
                         ["lock", "logout", "suspend", "hibernate", "reboot", "shutdown"])

    def test_hibernate_is_offered_only_where_it_works(self):
        self.assertNotIn("hibernate", self.names(can_hibernate=False))

    def test_commands(self):
        run = {a.name: a.command for a in menu.actions(can_hibernate=True)}
        self.assertEqual(run["shutdown"], ["systemctl", "poweroff"])
        self.assertEqual(run["reboot"], ["systemctl", "reboot"])
        self.assertEqual(run["suspend"], ["systemctl", "suspend"])
        self.assertEqual(run["hibernate"], ["systemctl", "hibernate"])
        self.assertEqual(run["lock"], ["hyprlock"])
        self.assertIn("hl.dsp.exit()", " ".join(run["logout"]))    # Lua-сессия

    def test_every_action_has_its_own_key_and_icon(self):
        acts = menu.actions(can_hibernate=True)
        self.assertEqual(len({a.key for a in acts}), len(acts))
        self.assertEqual(len({a.glyph for a in acts}), len(acts))
        for a in acts:
            with self.subTest(a.name):
                self.assertTrue(a.title)
                self.assertTrue(0xE000 <= ord(a.glyph) <= 0xF8FF)   # значок из lucide


class Keys(unittest.TestCase):
    def setUp(self):
        self.acts = menu.actions(can_hibernate=True)

    def test_letter_picks_the_action(self):
        self.assertEqual(menu.by_key("r", self.acts).name, "reboot")
        self.assertEqual(menu.by_key("s", self.acts).name, "shutdown")

    def test_keyboard_layout_and_caps_do_not_matter(self):
        self.assertEqual(menu.by_key("к", self.acts).name, "reboot")     # r на русской
        self.assertEqual(menu.by_key("Ы", self.acts).name, "shutdown")   # S
        self.assertEqual(menu.by_key("L", self.acts).name, "lock")

    def test_other_keys_do_nothing(self):
        for char in ("x", "", "1", " ", "rs"):
            with self.subTest(char):
                self.assertIsNone(menu.by_key(char, self.acts))

    def test_key_of_a_hidden_action_does_nothing(self):
        self.assertIsNone(menu.by_key("h", menu.actions(can_hibernate=False)))

    def test_selection_goes_round(self):
        self.assertEqual(menu.step(0, -1, 5), 4)
        self.assertEqual(menu.step(4, 1, 5), 0)
        self.assertEqual(menu.step(2, 1, 5), 3)


class Uptime(unittest.TestCase):
    def test_words(self):
        self.assertEqual(menu.uptime(40), "меньше минуты")
        self.assertEqual(menu.uptime(12 * 60 + 5), "12 мин")
        self.assertEqual(menu.uptime(3 * 3600 + 12 * 60), "3 ч 12 мин")
        self.assertEqual(menu.uptime(2 * 86400 + 5 * 3600 + 59 * 60), "2 д 5 ч")


if __name__ == "__main__":
    unittest.main()
