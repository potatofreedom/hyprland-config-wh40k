import colorsys
import json
import os
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import theme  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"
NAMES = ["forest", "japan", "mono", "dark", "light"]


def load(name):
    return json.loads((FIXTURES / f"{name}.json").read_text())


def palettes():
    out = {n: load(n) for n in NAMES}
    out["default"] = json.loads((ROOT / "default-palette.json").read_text())
    return out


def hls(color):
    r, g, b = (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return h * 360, l, s


def hue_in(h, lo, hi):
    return lo <= h <= hi if lo <= hi else (h >= lo or h <= hi)


class Derive(unittest.TestCase):
    def test_contrast_floors(self):
        for name, pal in palettes().items():
            t = theme.derive(pal)
            with self.subTest(name):
                self.assertGreaterEqual(theme.contrast(t["fg"], t["bg"]), 7)
                self.assertGreaterEqual(theme.contrast(t["accent"], t["bg"]), 4.5)
                self.assertGreaterEqual(theme.contrast(t["on_accent"], t["accent"]), 4.5)

    def test_bg_is_dark(self):
        for name, pal in palettes().items():
            t = theme.derive(pal)
            with self.subTest(name):
                # contrast against black below 1.6 means relative luminance below 0.03
                self.assertLess(theme.contrast(t["bg"], "#000000"), 1.6)

    def test_forest_roles(self):
        t = theme.derive(load("forest"))
        self.assertTrue(hue_in(hls(t["accent"])[0], 25, 50), t["accent"])
        self.assertTrue(hue_in(hls(t["accent2"])[0], 170, 200), t["accent2"])

    def test_japan_roles(self):
        t = theme.derive(load("japan"))
        h, _, s = hls(t["accent"])
        self.assertTrue(hue_in(h, 345, 15), t["accent"])
        self.assertGreaterEqual(s, 0.7)
        self.assertLessEqual(hls(t["accent2"])[2], 0.25)

    def test_mono_has_usable_accent(self):
        t = theme.derive(load("mono"))
        self.assertGreaterEqual(theme.contrast(t["accent"], t["bg"]), 4.5)

    def test_ansi_semantic(self):
        for name, pal in palettes().items():
            t = theme.derive(pal)
            with self.subTest(name):
                self.assertTrue(hue_in(hls(t["ansi1"])[0], 340, 20), t["ansi1"])
                self.assertTrue(hue_in(hls(t["ansi2"])[0], 80, 160), t["ansi2"])
                self.assertTrue(hue_in(hls(t["ansi4"])[0], 190, 260), t["ansi4"])

    def test_neon_zero_and_scale(self):
        pal = load("forest")
        calm, loud = theme.derive(pal, neon=0), theme.derive(pal, neon=1)
        self.assertGreaterEqual(hls(loud["ansi1"])[2], hls(calm["ansi1"])[2])

    def test_all_tokens_are_hex(self):
        t = theme.derive(load("forest"))
        names = ["bg", "surface", "surface2", "fg", "muted", "accent", "accent2",
                 "on_accent", "red", "green", "yellow", "glow"] + [f"ansi{i}" for i in range(16)]
        for n in names:
            with self.subTest(n):
                self.assertRegex(t[n], r"^#[0-9a-f]{6}$")


class BrightBlack(unittest.TestCase):
    def test_bright_black_is_readable(self):
        # fish autosuggestions and comments are drawn in this colour
        blue_tinted = dict(load("dark"), background="#0c0c30")
        for name, palette in {**palettes(), "blue": blue_tinted}.items():
            with self.subTest(name):
                t = theme.derive(palette)
                self.assertGreaterEqual(theme.contrast(t["ansi8"], t["bg"]), 3.0)


class Render(unittest.TestCase):
    TOKENS = {"accent": "#f2a53c", "path": "/a b/обои.jpg"}

    def test_render_filters(self):
        r = lambda s: theme.render(s, self.TOKENS)
        self.assertEqual(r("x {{accent}} y"), "x #f2a53c y")
        self.assertEqual(r("{{accent|strip}}"), "f2a53c")
        self.assertEqual(r("{{accent|rgb}}"), "242, 165, 60")
        self.assertEqual(r("{{accent|alpha:0.5}}"), "rgba(242, 165, 60, 0.5)")
        self.assertEqual(r("{{ path }}"), "/a b/обои.jpg")

    def test_render_unknown_raises(self):
        with self.assertRaises(KeyError):
            theme.render("{{nope}}", self.TOKENS)


class Apply(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.cache = self.home / ".cache" / "theme"
        self.cache.mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def run_apply(self, *args, targets=None, path=None):
        env = dict(os.environ, HOME=str(self.home))
        if path is not None:
            env["PATH"] = str(path)
        if targets is not None:
            env["THEME_TARGETS"] = str(targets)
        return subprocess.run([sys.executable, str(ROOT / "theme.py"), "apply", "--no-reload", *args],
                              env=env, capture_output=True, text=True)

    def dests(self):
        cfg = tomllib.loads((ROOT / "targets.toml").read_text())
        return [Path(t["dest"].replace("~", str(self.home), 1)) for t in cfg["target"]
                if not t.get("optional")]

    def test_apply_writes_all_targets(self):
        (self.cache / "palette.json").write_text((FIXTURES / "forest.json").read_text())
        r = self.run_apply()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertGreaterEqual(len(self.dests()), 8)
        for dest in self.dests():
            with self.subTest(dest.name):
                self.assertTrue(dest.is_file(), dest)
                self.assertNotIn("{{", dest.read_text())
        tokens = json.loads((self.cache / "tokens.json").read_text())
        self.assertEqual(tokens["accent"], theme.derive(load("forest"))["accent"])

    def test_apply_without_palette_uses_default(self):
        r = self.run_apply()
        self.assertEqual(r.returncode, 0, r.stderr)
        default = json.loads((ROOT / "default-palette.json").read_text())
        tokens = json.loads((self.cache / "tokens.json").read_text())
        self.assertEqual(tokens["accent"], theme.derive(default)["accent"])

    # --- wallust gives up on flat pictures ("Not enough colors!") ---

    def stubs(self, pixel=None):
        """A PATH with a wallust that always fails and, if `pixel` is given,
        an ffmpeg that returns a picture made of pixel(x, y)."""
        bin_dir = self.home / "bin"
        bin_dir.mkdir()
        (bin_dir / "wallust").write_text("#!/bin/sh\nexit 1\n")
        (bin_dir / "wallust").chmod(0o755)
        if pixel is not None:
            data = bytes(c for y in range(48) for x in range(48) for c in pixel(x, y))
            (self.home / "frame.raw").write_bytes(data)
            (bin_dir / "ffmpeg").write_text(
                f"#!{sys.executable}\nimport sys\n"
                f"sys.stdout.buffer.write(open({str(self.home / 'frame.raw')!r}, 'rb').read())\n")
            (bin_dir / "ffmpeg").chmod(0o755)
        (self.home / "wall.png").write_bytes(b"not really a picture")
        (self.cache / "palette.json").write_text((FIXTURES / "forest.json").read_text())
        return bin_dir

    def tokens(self):
        return json.loads((self.cache / "tokens.json").read_text())

    def test_failed_extraction_drops_the_previous_wallpapers_colours(self):
        path = self.stubs()
        r = self.run_apply("--image", str(self.home / "wall.png"), path=path)
        self.assertEqual(r.returncode, 0, r.stderr)
        default = json.loads((ROOT / "default-palette.json").read_text())
        self.assertEqual(self.tokens()["accent"], theme.derive(default)["accent"])

    def test_flat_wallpaper_gets_its_own_colours(self):
        path = self.stubs(pixel=lambda x, y: (30, 60, 200))
        r = self.run_apply("--image", str(self.home / "wall.png"), path=path)
        self.assertEqual(r.returncode, 0, r.stderr)
        hue = hls(self.tokens()["accent"])[0]
        self.assertTrue(200 <= hue <= 260, f"accent hue {hue:.0f} is not blue")

    def test_black_and_white_wallpaper_gives_a_neutral_accent(self):
        path = self.stubs(pixel=lambda x, y: (255, 255, 255) if (x // 6 + y // 6) % 2 else (0, 0, 0))
        r = self.run_apply("--image", str(self.home / "wall.png"), path=path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLess(hls(self.tokens()["accent"])[2], 0.15)

    def test_odd_wallpaper_name_cannot_break_generated_files(self):
        odd = self.home / "it's #1 \"x\".jpg"
        odd.write_bytes(b"x")
        r = self.run_apply("--image", str(odd), path=self.stubs())
        self.assertEqual(r.returncode, 0, r.stderr)
        for dest in self.dests():
            with self.subTest(dest.name):
                self.assertNotIn(odd.name, dest.read_text())

    # --- shell prompt (starship): the path sits in a flag painted with the accent ---

    def prompt_config(self, name="starship.toml"):
        (self.cache / "palette.json").write_text((FIXTURES / "forest.json").read_text())
        r = self.run_apply()
        self.assertEqual(r.returncode, 0, r.stderr)
        text = (self.home / ".config" / name).read_text()
        return tomllib.loads(text), json.loads((self.cache / "tokens.json").read_text())

    def test_prompt_config_is_valid_toml_on_one_line(self):
        cfg, _ = self.prompt_config()
        self.assertNotIn("\n", cfg["format"].strip())
        self.assertFalse(cfg["add_newline"])

    def test_prompt_path_flag_uses_the_accent(self):
        cfg, tokens = self.prompt_config()
        flag = cfg["directory"]["format"]
        self.assertIn("bg:accent", flag)
        self.assertIn("fg:on_accent", flag)
        colours = cfg["palettes"][cfg["palette"]]
        self.assertEqual(colours["accent"], tokens["accent"])
        self.assertEqual(colours["on_accent"], tokens["on_accent"])

    # in kitty the prompt is painted with palette numbers, not ready-made colours:
    # kitty repaints those in lines that are already on the screen

    def test_prompt_for_kitty_names_palette_slots_that_kitty_fills(self):
        cfg, tokens = self.prompt_config("starship-kitty.toml")
        slots = cfg["palettes"][cfg["palette"]]
        kitty = (self.home / ".config/kitty/colors.conf").read_text().split("\n")
        self.assertEqual(set(slots), set(cfg["palettes"]["hex"]))
        for name, slot in slots.items():
            with self.subTest(name):
                self.assertGreaterEqual(int(slot), 16)     # 0-15 belong to programs
                self.assertIn(f"color{slot} {tokens[name]}", kitty)

    def test_prompt_outside_kitty_keeps_ready_made_colours(self):
        cfg, tokens = self.prompt_config()
        for name, colour in cfg["palettes"][cfg["palette"]].items():
            with self.subTest(name):
                self.assertEqual(colour, tokens[name])

    def test_prompt_has_no_colour_outside_the_palette(self):
        cfg, _ = self.prompt_config()
        text = json.dumps({k: v for k, v in cfg.items() if k != "palettes"})
        self.assertNotIn("#", text)

    def test_target_can_bring_its_own_values(self):
        (self.home / "t.tpl").write_text("{{who}} {{accent}}\n")
        targets = self.home / "targets.toml"
        targets.write_text('[[target]]\ntemplate = "%s"\ndest = "%s/out"\nvalues = { who = "me" }\n'
                           % (self.home / "t.tpl", self.home))
        r = self.run_apply(targets=targets)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex((self.home / "out").read_text(), r"^me #[0-9a-f]{6}\n$")

    def test_prompt_flags_end_with_an_arrow_in_the_last_flags_colour(self):
        cfg, _ = self.prompt_config()
        for state in ("success_symbol", "error_symbol"):
            self.assertIn("[\ue0b0](fg:prev_bg)", cfg["character"][state])

    # --- the login screen: lives outside $HOME and may not be installed ---

    def login_targets(self, folder):
        (self.home / "t.tpl").write_text("accent={{accent}}\n")
        targets = self.home / "targets.toml"
        targets.write_text(
            '[[target]]\ntemplate = "%s"\ndest = "%s/colors.conf"\n'
            'optional = true\npicture = "%s/wallpaper.jpg"\n' % (self.home / "t.tpl", folder, folder))
        return targets

    def blur_stub(self):
        """A PATH with a failing wallust and an ffmpeg that writes its
        arguments into the output file (the last argument)."""
        bin_dir = self.home / "bin"
        bin_dir.mkdir()
        (bin_dir / "wallust").write_text("#!/bin/sh\nexit 1\n")
        (bin_dir / "ffmpeg").write_text(
            f"#!{sys.executable}\nimport sys\n"
            "if sys.argv[-1] == '-': sys.exit(1)\n"
            "open(sys.argv[-1], 'w').write(' '.join(sys.argv[1:]))\n")
        for f in bin_dir.iterdir():
            f.chmod(0o755)
        (self.home / "wall.png").write_bytes(b"the picture")
        return bin_dir

    def test_optional_target_is_skipped_quietly_when_not_installed(self):
        folder = self.home / "var" / "login"
        r = self.run_apply(targets=self.login_targets(folder))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(folder.exists())
        self.assertEqual(r.stderr, "")

    def test_optional_target_is_written_when_installed(self):
        folder = self.home / "var" / "login"
        folder.mkdir(parents=True)
        r = self.run_apply(targets=self.login_targets(folder))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex((folder / "colors.conf").read_text(), r"^accent=#[0-9a-f]{6}$")

    def test_login_screen_gets_a_blurred_copy_of_the_wallpaper(self):
        folder = self.home / "var" / "login"
        folder.mkdir(parents=True)
        r = self.run_apply("--image", str(self.home / "wall.png"),
                           targets=self.login_targets(folder), path=self.blur_stub())
        self.assertEqual(r.returncode, 0, r.stderr)
        args = (folder / "wallpaper.jpg").read_text()
        self.assertIn("gblur", args)
        self.assertIn(str(self.home / "wall.png"), args)
        self.assertEqual(sorted(f.name for f in folder.iterdir()), ["colors.conf", "wallpaper.jpg"])

    def test_picture_can_stay_sharp(self):
        folder = self.home / "var" / "login"
        folder.mkdir(parents=True)
        targets = self.login_targets(folder)
        targets.write_text(targets.read_text() + "picture_blur = 0\n")
        r = self.run_apply("--image", str(self.home / "wall.png"), targets=targets, path=self.blur_stub())
        self.assertEqual(r.returncode, 0, r.stderr)
        args = (folder / "wallpaper.jpg").read_text()
        self.assertIn("scale=1920", args)
        self.assertNotIn("gblur", args)

    def test_picture_is_copied_as_is_without_ffmpeg(self):
        folder = self.home / "var" / "login"
        folder.mkdir(parents=True)
        path = self.blur_stub()
        (path / "ffmpeg").unlink()
        r = self.run_apply("--image", str(self.home / "wall.png"),
                           targets=self.login_targets(folder), path=path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((folder / "wallpaper.jpg").read_bytes(), b"the picture")

    def test_picture_is_not_remade_when_only_colours_are_reapplied(self):
        folder = self.home / "var" / "login"
        folder.mkdir(parents=True)
        (folder / "wallpaper.jpg").write_text("old")
        (self.cache / "wallpaper").write_text(str(self.home / "wall.png") + "\n")
        r = self.run_apply(targets=self.login_targets(folder), path=self.blur_stub())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((folder / "wallpaper.jpg").read_text(), "old")

    def test_extractor_uses_the_fast_backend(self):
        # "resized" needs over two minutes for an 8K 16-bit PNG, "thumb" three seconds
        cfg = tomllib.loads((ROOT.parent / "wallust" / "wallust.toml").read_text())
        self.assertEqual(cfg["backend"], "thumb")

    def test_apply_survives_broken_palette(self):
        (self.cache / "palette.json").write_text("{ not json")
        r = self.run_apply()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.home / ".config/hypr/colors.lua").is_file())

    def test_apply_reload_failure_is_nonfatal(self):
        targets = self.home / "targets.toml"
        (self.home / "t.tpl").write_text("{{accent}}")
        targets.write_text('neon = 0.5\n[[target]]\ntemplate = "%s"\ndest = "~/out"\nreload = "false"\n'
                           % (self.home / "t.tpl"))
        env = dict(os.environ, HOME=str(self.home), THEME_TARGETS=str(targets))
        r = subprocess.run([sys.executable, str(ROOT / "theme.py"), "apply"],
                           env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex((self.home / "out").read_text(), r"^#[0-9a-f]{6}$")

    def test_wallpaper_path_with_spaces(self):
        # generated files point at a fixed symlink, the symlink points at the picture
        pic = self.home / "мои обои" / "a b.jpg"
        pic.parent.mkdir()
        pic.write_bytes(b"x")
        r = self.run_apply("--image", str(pic), path=self.stubs())
        self.assertEqual(r.returncode, 0, r.stderr)
        link = self.cache / "wallpaper.img"
        self.assertEqual(link.resolve(), pic.resolve())

    def test_neon_zero_means_no_glow(self):
        targets = self.home / "targets.toml"
        (self.home / "t.tpl").write_text("{{glow_rgba}}")
        targets.write_text('neon = 0\n[[target]]\ntemplate = "%s"\ndest = "~/out"\n' % (self.home / "t.tpl"))
        r = self.run_apply(targets=targets)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.home / "out").read_text().endswith(", 0.0)"))


if __name__ == "__main__":
    unittest.main()
