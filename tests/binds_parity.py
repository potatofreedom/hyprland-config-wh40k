#!/usr/bin/env python3
"""Check that no key binding got lost when moving from hyprland.conf to Lua."""
import json
import re
import sys

MODS = {"SHIFT": 1, "CTRL": 4, "CONTROL": 4, "ALT": 8, "SUPER": 64}

RENAMED = {
    "~/.local/bin/set-wallpaper.sh": "~/.local/bin/wallpaper.sh random",
}

def old_binds(path):
    variables, binds = {}, {}
    for line in open(path, encoding="utf-8"):
        line = line.split("#", 1)[0].strip()
        m = re.match(r"\$(\w+)\s*=\s*(.+)", line)
        if m:
            variables[m.group(1)] = m.group(2).strip()
            continue
        m = re.match(r"bind[a-z]*\s*=\s*(.*)", line)
        if not m:
            continue
        parts = [p.strip() for p in m.group(1).split(",", 3)]
        mods, key, dispatcher = parts[0], parts[1], parts[2]
        arg = parts[3] if len(parts) > 3 else ""
        for name, value in variables.items():
            mods = mods.replace("$" + name, value)
        mask = sum(MODS[m] for m in mods.split())
        binds[(mask, key.lower())] = (dispatcher, arg)
    return binds

def new_binds(path):
    return {(b["modmask"], b["key"].lower()): b for b in json.load(open(path))}

def main():
    old, new = old_binds(sys.argv[1]), new_binds(sys.argv[2])
    missing = sorted(k for k in old if k not in new)
    extra = sorted(k for k in new if k not in old)
    source = open(sys.argv[3], encoding="utf-8").read()
    wrong = []
    for k, (dispatcher, arg) in old.items():
        if dispatcher != "exec":
            continue
        want = RENAMED.get(arg, arg)
        needle = want.removeprefix("~/.local/bin/")
        if needle not in source:
            wrong.append((k, want, "not found in binds.lua"))

    print(f"old: {len(old)} binds, new: {len(new)} binds")
    for k in missing:
        print(f"MISSING  mods={k[0]} key={k[1]}  was: {old[k]}")
    for k, want, got in wrong:
        print(f"CHANGED  mods={k[0]} key={k[1]}  want: {want!r}  got: {got!r}")
    for k in extra:
        print(f"extra    mods={k[0]} key={k[1]}")
    print(f"{len(missing)} missing, {len(wrong)} changed, {len(extra)} extra")
    return 1 if missing or wrong else 0

if __name__ == "__main__":
    sys.exit(main())
