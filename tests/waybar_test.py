#!/usr/bin/env python3
"""Sanity checks for waybar/config.jsonc that don't need a running bar."""
import json
import pathlib
import re
import sys

path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else
                    pathlib.Path(__file__).parent.parent / "waybar/config.jsonc")
text = path.read_text(encoding="utf-8")
failures = []

def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        failures.append(name)

try:
    cfg = json.loads(re.sub(r"^\s*//.*$", "", text, flags=re.M))
except json.JSONDecodeError as e:
    print(f"FAIL config is not valid JSON: {e}")
    sys.exit(1)

BUILTIN_OK = {"tray"}

used = [m for side in ("modules-left", "modules-center", "modules-right") for m in cfg.get(side, [])]
for name, section in cfg.items():
    if name.startswith("group/"):
        used += section.get("modules", [])

for m in used:
    check(f"{m} is configured", m in cfg or m in BUILTIN_OK)

for name, section in cfg.items():
    if isinstance(section, dict) and name not in used and "/" in name + "#":
        if name.split("#")[0] in ("clock", "battery", "network", "bluetooth", "mpris", "wireplumber", "tray", "image",
                                  "temperature", "memory") \
                or "/" in name:
            check(f"{name} is placed on the bar", False)

for name, section in cfg.items():
    if name.split("#")[0] == "image":
        check(f"{name} has an interval", "interval" in section)
        check(f"{name} path has no tilde", "~" not in section.get("path", ""))

for name in cfg.get("modules-center", []):
    check(f"{name} opens the calendar", "calendar-popup" in cfg[name].get("on-click", ""))

for name in ("temperature", "memory"):
    check(f"{name} is on the right island", name in cfg.get("modules-right", []) and name in cfg)
temperature = json.dumps(cfg.get("temperature", {}))
check("temperature sensor is not tied to a hwmon number", not re.search(r"hwmon\d", temperature))
check("temperature sensor is a CPU one", "coretemp" in temperature)

check("no raw private-use glyphs", not re.search("[-]", text))

sys.exit(1 if failures else 0)
