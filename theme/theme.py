#!/usr/bin/env python3
"""Wallpaper palette -> named colour roles -> config files.

wallust only extracts sixteen colours from the picture and sorts them by
brightness, so "color5" means nothing. This script decides what each colour
is *for* (accent, background, text...) and makes sure the result is readable.
"""
import colorsys
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

MIN_TEXT = 7.0      # fg on bg
MIN_ACCENT = 4.5    # accent on bg, on_accent on accent

# hue of each ANSI slot: red, green, yellow, blue, magenta, cyan
ANSI_HUES = (0, 120, 50, 215, 290, 180)


# ── colour helpers ────────────────────────────────────────────────────────
def to_rgb(color):
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) / 255 for i in (0, 2, 4))


def to_hls(color):
    h, l, s = colorsys.rgb_to_hls(*to_rgb(color))
    return h * 360, l, s


def from_hls(h, l, s):
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360, min(max(l, 0), 1), min(max(s, 0), 1))
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))


def luminance(color):
    def lin(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in to_rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mix(a, b, t):
    ra, rb = to_rgb(a), to_rgb(b)
    return "#%02x%02x%02x" % tuple(round((x + (y - x) * t) * 255) for x, y in zip(ra, rb))


def hue_delta(a, b):
    """Signed shortest way from hue a to hue b, in degrees."""
    return (b - a + 180) % 360 - 180


def lift(color, against, floor):
    """Brighten until it reads on the background."""
    h, l, s = to_hls(color)
    while contrast(from_hls(h, l, s), against) < floor and l < 1:
        l += 0.02
    return from_hls(h, l, s)


# ── roles ─────────────────────────────────────────────────────────────────
def _vividness(color):
    _, l, s = to_hls(color)
    return s * max(0.1, 1 - abs(l - 0.55) * 1.2)


def _is_colourful(color):
    _, l, s = to_hls(color)
    return s >= 0.3 and 0.2 <= l <= 0.85


def _pick_accent(candidates):
    vivid = [c for c in candidates if _is_colourful(c)]
    if vivid:
        return max(vivid, key=_vividness)
    # washed-out or very dark picture: keep its hue, invent the rest
    tinted = max(candidates, key=lambda c: to_hls(c)[2])
    h, l, s = to_hls(tinted)
    if s >= 0.1 and 0.04 <= l <= 0.97:
        return from_hls(h, 0.70, 0.50)
    return from_hls(0, 0.82, 0)


def _pick_accent2(candidates, accent, paper_hue):
    ah = to_hls(accent)[0]
    far = [c for c in candidates
           if _is_colourful(c) and abs(hue_delta(ah, to_hls(c)[0])) >= 60]
    if far:
        best = max(far, key=lambda c: _vividness(c)
                   * (0.5 + 0.5 * abs(hue_delta(ah, to_hls(c)[0])) / 180))
        h, l, s = to_hls(best)
        return from_hls(h, max(l, 0.62), s)
    return from_hls(paper_hue, 0.82, 0.12)


def derive(palette, neon=0.5):
    candidates = [palette[f"color{i}"] for i in range(1, 16)]

    accent = _pick_accent(candidates)
    ah, _, a_sat = to_hls(accent)

    # background keeps the wallpaper's tint, unless the tint is just noise
    bh, bl, bs = to_hls(palette["background"])
    if bl < 0.04 or bs < 0.05:
        bh, bs = ah, (0.06 if a_sat > 0 else 0)
    bs = min(bs, 0.35)
    bg = from_hls(bh, 0.07, bs)

    accent = lift(accent, bg, MIN_ACCENT)

    fh, fl, fs = to_hls(palette["foreground"])
    paper_hue = fh if fs > 0.03 and 0.04 < fl < 0.98 else ah
    accent2 = lift(_pick_accent2(candidates, accent, paper_hue), bg, 3.0)

    fg = lift(from_hls(ah, 0.90, 0.20 if a_sat > 0 else 0), bg, MIN_TEXT)

    tokens = {
        "bg": bg,
        "surface": from_hls(bh, 0.11, bs),
        "surface2": from_hls(bh, 0.17, bs),
        "fg": fg,
        "muted": mix(fg, bg, 0.45),
        "accent": accent,
        "accent2": accent2,
        "on_accent": bg if contrast(bg, accent) >= contrast("#ffffff", accent) else "#ffffff",
        "glow": accent,
    }

    # terminal colours: red stays red, green stays green, all leaning
    # a little towards the wallpaper so they don't look pasted in
    sat = 0.55 + 0.35 * neon
    normal, bright = [], []
    for hue in ANSI_HUES:
        hue += max(-15, min(15, 0.12 * hue_delta(hue, ah)))
        normal.append(lift(from_hls(hue, 0.66, sat), bg, MIN_ACCENT))
        bright.append(lift(from_hls(hue, 0.76, sat), bg, MIN_ACCENT))
    ansi = [tokens["surface2"], *normal, mix(fg, bg, 0.25),
            lift(from_hls(bh, 0.32, bs), bg, 3.0), *bright, fg]
    tokens.update({f"ansi{i}": c for i, c in enumerate(ansi)})
    tokens.update(red=ansi[1], green=ansi[2], yellow=ansi[3])
    return tokens


# ── templates ─────────────────────────────────────────────────────────────
_PLACEHOLDER = re.compile(r"\{\{\s*([a-z0-9_]+)\s*(?:\|\s*([a-z]+)(?::([0-9.]+))?)?\s*\}\}")


def render(text, tokens):
    def sub(m):
        name, flt, arg = m.groups()
        value = tokens[name]
        if flt is None:
            return str(value)
        if flt == "strip":
            return value.lstrip("#")
        rgb = ", ".join(str(round(c * 255)) for c in to_rgb(value))
        if flt == "rgb":
            return rgb
        if flt == "alpha":
            return f"rgba({rgb}, {arg})"
        raise ValueError(f"unknown filter '{flt}' on {{{{{name}}}}}")
    return _PLACEHOLDER.sub(sub, text)


# ── apply ─────────────────────────────────────────────────────────────────
HERE = Path(__file__).resolve().parent
REPO = HERE.parent


def _warn(msg):
    print(f"theme: {msg}", file=sys.stderr)


def _load_palette(cache):
    try:
        return json.loads((cache / "palette.json").read_text())
    except (OSError, ValueError, KeyError) as err:
        if (cache / "palette.json").exists():
            _warn(f"palette.json unreadable ({err}), using the built-in palette")
        return json.loads((HERE / "default-palette.json").read_text())


def _extract(image):
    """Ask wallust for the sixteen colours. Returns False when it can't."""
    if not shutil.which("wallust"):
        _warn("wallust not installed")
        return False
    try:
        subprocess.run(["wallust", "run", "-s", "-q", "-d", str(REPO / "wallust"), image],
                       check=True, timeout=30, capture_output=True)
    except (subprocess.SubprocessError, OSError) as err:
        _warn(f"wallust failed on {image} ({err})")
        return False
    return True


SAMPLE = 48


def _sample(image):
    """Plan B for pictures wallust refuses ("Not enough colors!": flat fills,
    two-colour art). Shrink the picture with ffmpeg and count colours here."""
    if not shutil.which("ffmpeg"):
        return None
    try:
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", image, "-frames:v", "1",
             "-vf", f"scale={SAMPLE}:{SAMPLE}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            check=True, timeout=30, capture_output=True).stdout
    except (subprocess.SubprocessError, OSError):
        return None
    if len(raw) < 3:
        return None

    # 8 levels per channel is coarse enough to merge noise into one colour
    buckets = {}
    for i in range(0, len(raw) - 2, 3):
        r, g, b = raw[i], raw[i + 1], raw[i + 2]
        n, sr, sg, sb = buckets.get((r >> 5, g >> 5, b >> 5), (0, 0, 0, 0))
        buckets[(r >> 5, g >> 5, b >> 5)] = (n + 1, sr + r, sg + g, sb + b)
    common = sorted(buckets.values(), reverse=True)[:15]
    colours = ["#%02x%02x%02x" % (sr // n, sg // n, sb // n) for n, sr, sg, sb in common]
    by_light = sorted(colours, key=luminance)

    palette = {"background": by_light[0], "foreground": by_light[-1], "color0": by_light[0]}
    for i in range(1, 16):
        palette[f"color{i}"] = colours[(i - 1) % len(colours)]
    return palette


def _picture(wallpaper, dest, blur):
    """A 1080p copy of the wallpaper. Blurred for the login screen, which runs
    as its own user and can't read $HOME; sharp (blur = 0) for the calendar,
    which would open slowly if it had to decode an 8K original."""
    tmp = dest.with_name("tmp-" + dest.name)   # same extension: ffmpeg picks the format by it
    look = "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080"
    if blur:
        look += f",gblur=sigma={blur}"
    try:
        if shutil.which("ffmpeg"):
            try:
                subprocess.run(
                    ["ffmpeg", "-v", "error", "-y", "-i", wallpaper, "-frames:v", "1", "-vf",
                     look, "-q:v", "3", str(tmp)],
                    check=True, timeout=30, capture_output=True)
                tmp.replace(dest)
                return
            except subprocess.SubprocessError:
                pass
        shutil.copyfile(wallpaper, tmp)
        tmp.replace(dest)
    except OSError as err:
        tmp.unlink(missing_ok=True)
        _warn(f"{dest}: {err}")


def apply(image=None, reload=True):
    home = Path.home()
    cache = home / ".cache" / "theme"
    cache.mkdir(parents=True, exist_ok=True)

    if image:
        image = str(Path(image).expanduser().resolve())
        (cache / "wallpaper").write_text(image + "\n")
        link = cache / "wallpaper.img"
        link.unlink(missing_ok=True)
        link.symlink_to(image)
        if not _extract(image):
            # never leave the previous wallpaper's colours on a new wallpaper
            palette = _sample(image)
            if palette:
                (cache / "palette.json").write_text(json.dumps(palette, indent=2) + "\n")
            else:
                _warn("could not read colours from the picture, using the built-in palette")
                (cache / "palette.json").unlink(missing_ok=True)

    targets_file = Path(os.environ.get("THEME_TARGETS", HERE / "targets.toml"))
    config = tomllib.loads(targets_file.read_text())
    neon = float(config.get("neon", 0.5))

    try:
        tokens = derive(_load_palette(cache), neon)
    except (KeyError, ValueError) as err:
        _warn(f"palette is incomplete ({err}), using the built-in palette")
        tokens = derive(json.loads((HERE / "default-palette.json").read_text()), neon)

    (cache / "tokens.json").write_text(json.dumps(tokens, indent=2) + "\n")

    try:
        wallpaper = (cache / "wallpaper").read_text().strip()
    except OSError:
        wallpaper = ""
    glow = ", ".join(str(round(c * 255)) for c in to_rgb(tokens["glow"]))
    values = dict(tokens, wallpaper=wallpaper, neon=neon,
                  glow_rgba=f"rgba({glow}, {round(0.9 * neon, 2)})",
                  glow_soft_rgba=f"rgba({glow}, {round(0.45 * neon, 2)})")

    for target in config.get("target", []):
        template = Path(target["template"])
        if not template.is_absolute():
            template = HERE / "templates" / template
        dest = Path(target["dest"].replace("~", str(home), 1))
        if target.get("optional") and not dest.parent.is_dir():
            continue    # that program isn't set up on this machine
        try:
            text = render(template.read_text(), {**values, **target.get("values", {})})
            dest.parent.mkdir(parents=True, exist_ok=True)
            tmp = dest.with_name(dest.name + ".tmp")
            tmp.write_text(text)
            tmp.replace(dest)   # atomic: nobody reads a half-written file
        except (OSError, KeyError, ValueError) as err:
            _warn(f"{target['template']}: {err}")
            continue
        if target.get("picture") and wallpaper:
            picture = Path(target["picture"].replace("~", str(home), 1))
            if image or not picture.exists():
                _picture(wallpaper, picture, target.get("picture_blur", 24))
        if reload and target.get("reload"):
            try:
                subprocess.run(target["reload"], shell=True, timeout=5,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except subprocess.SubprocessError:
                pass
    return 0


# ── command line ──────────────────────────────────────────────────────────
def main(argv):
    if len(argv) == 3 and argv[1] == "derive":
        with open(argv[2]) as f:
            print(json.dumps(derive(json.load(f)), indent=2))
        return 0
    if len(argv) >= 2 and argv[1] == "apply":
        args = argv[2:]
        image = None
        if "--image" in args:
            if args[-1] == "--image":
                print("theme: --image needs a path", file=sys.stderr)
                return 2
            image = args[args.index("--image") + 1]
        return apply(image=image, reload="--no-reload" not in args)
    print("usage: theme.py apply [--image PATH] [--no-reload]\n"
          "       theme.py derive <palette.json>", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
