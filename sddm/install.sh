#!/bin/bash
set -euo pipefail

REPO="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
ROOT="${DESTDIR:-}"
THEME="$ROOT/usr/share/sddm/themes/glass"
DATA="$ROOT/var/lib/glass-login"
CONF="$ROOT/etc/sddm.conf.d/theme.conf"
KEPT="$ROOT/etc/sddm-theme.before-glass.conf"

if [ -z "$ROOT" ]; then
    if [ "$(id -u)" -ne 0 ]; then
        echo "нужны права root: sudo $0" >&2
        exit 1
    fi
    OWNER="${SUDO_USER:-}"
    if [ -z "$OWNER" ] || [ "$OWNER" = root ]; then
        echo "запускай через sudo от своего пользователя, не из-под root" >&2
        exit 1
    fi
fi

# ===== Убрать =====
if [ "${1:-}" = "--remove" ]; then
    if [ -f "$KEPT" ]; then
        mv "$KEPT" "$CONF"
    fi
    rm -rf "$THEME" "$DATA"
    echo "Тема экрана входа убрана."
    exit 0
fi

# ===== Тема =====
rm -rf "$THEME"
mkdir -p "$THEME/fonts"
cp "$REPO"/sddm/glass/{Main.qml,metadata.desktop,theme.conf} "$THEME/"
cp "$REPO"/fonts/{Manrope.ttf,lucide.ttf} "$THEME/fonts/"
ln -sfn /var/lib/glass-login/colors.conf "$THEME/theme.conf.user"

# ===== Папка для цветов и картинки =====
mkdir -p "$DATA"
chmod 755 "$DATA"
if [ -z "$ROOT" ]; then
    chown "$OWNER" "$DATA"
fi

# ===== Включить тему =====
mkdir -p "$(dirname "$CONF")"
if [ -f "$CONF.before-glass" ]; then
    if [ -f "$KEPT" ]; then
        rm "$CONF.before-glass"
    else
        mv "$CONF.before-glass" "$KEPT"
    fi
fi
if [ -f "$CONF" ] && [ ! -f "$KEPT" ]; then
    cp -p "$CONF" "$KEPT"
fi
if grep -q '^Current=' "$CONF" 2>/dev/null; then
    sed -i 's/^Current=.*/Current=glass/' "$CONF"
else
    cp "$REPO/sddm/theme.conf" "$CONF"
fi

# ===== Первые цвета и картинка =====
if [ -z "$ROOT" ]; then
    sudo -H -u "$OWNER" "$REPO/theme/theme.py" apply --no-reload || true
fi

echo "Готово. Новый экран входа будет виден после выхода из сессии."
