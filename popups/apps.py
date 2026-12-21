"""Приложения для лаунчера: поиск, счётчик запусков, избранное. Без GTK."""
import json
import re
import shlex
from dataclasses import dataclass
from pathlib import Path

USAGE = Path(".local/state/launcher/usage.json")
PINNED = Path(".config/launcher/favorites")
SLOTS = 6

EN = "qwertyuiop[]asdfghjkl;'zxcvbnm,."
RU = "йцукенгшщзхъфывапролджэячсмитьбю"
SWAP = str.maketrans(EN + RU, RU + EN)

@dataclass(frozen=True)
class App:
    id: str
    name: str
    words: str = ""

def _score(app, query):
    """Чем меньше, тем лучше; None — не подходит."""
    name = app.name.lower()
    if name.startswith(query):
        return 0
    words = re.split(r"[\s\-_.]+", name)
    if any(w.startswith(query) for w in words):
        return 1
    if query in name:
        return 2
    parts = query.split()
    if len(parts) > 1 and all(p in name for p in parts):
        return 2
    if "".join(w[:1] for w in words).startswith(query):
        return 3
    if query in app.words.lower():
        return 4
    if len(query) > 2:
        letters = iter(name)
        if all(ch in letters for ch in query):
            return 5
    return None

def search(apps, query, usage):
    query = " ".join(query.lower().split())
    found = []
    for a in apps:
        score = 0
        if query:
            scores = [_score(a, query), _score(a, query.translate(SWAP))]
            scores = [s for s in scores if s is not None]
            if not scores:
                continue
            score = min(scores)
        found.append((score, -usage.get(a.id, 0), a.name.lower(), a.id, a))
    found.sort(key=lambda f: f[:4])
    return [f[-1] for f in found]

def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text)
    tmp.replace(path)

def load_usage(home):
    path = home / USAGE
    if path.exists():
        try:
            data = json.loads(path.read_text())
        except (OSError, ValueError):
            return {}
        if not isinstance(data, dict):
            return {}
        return {k: v for k, v in data.items() if isinstance(v, int)}
    usage = {}
    try:
        lines = (home / ".cache/wofi-drun").read_text().splitlines()
    except OSError:
        return usage
    for line in lines:
        n, _, desktop = line.partition(" ")
        if n.isdigit() and desktop.endswith(".desktop"):
            usage[Path(desktop).name] = int(n)
    return usage

def count_launch(home, app_id):
    usage = load_usage(home)
    usage[app_id] = usage.get(app_id, 0) + 1
    _write(home / USAGE, json.dumps(usage, indent=1, sort_keys=True) + "\n")

def load_pinned(home):
    try:
        lines = (home / PINNED).read_text().splitlines()
    except OSError:
        return None
    return [s for s in (line.strip() for line in lines) if s and not s.startswith("#")]

def save_pinned(home, ids):
    _write(home / PINNED, "".join(i + "\n" for i in ids))

def favourites(home, apps, usage):
    """Закреплённые, а пока ничего не закреплено — самые запускаемые."""
    by_id = {a.id: a for a in apps}
    ids = load_pinned(home)
    if ids is None:
        ids = sorted((i for i in usage if usage[i] > 0), key=lambda i: -usage[i])
    return [by_id[i] for i in ids if i in by_id][:SLOTS]

def toggle_pinned(home, apps, usage, app):
    ids = [a.id for a in favourites(home, apps, usage)]
    if app.id in ids:
        ids.remove(app.id)
    else:
        ids = ids[:SLOTS - 1] + [app.id]
    save_pinned(home, ids)

def argv(command):
    """Команда из .desktop без подстановок вида %U."""
    args = [a for a in shlex.split(command) if not re.fullmatch(r"%[a-zA-Z]", a)]
    return [a.replace("%%", "%") for a in args]
