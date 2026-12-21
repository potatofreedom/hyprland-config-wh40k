#!/bin/bash

set -uo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET="$HOME"
DRY=0

while [ $# -gt 0 ]; do
    case "$1" in
        --dry-run) DRY=1 ;;
        --home)    TARGET="$2"; shift ;;
        *)         echo "использование: link.sh [--dry-run] [--home DIR]" >&2; exit 2 ;;
    esac
    shift
done

BACKUP="${BACKUP_DIR:-$TARGET/.config-backup-$(date +%Y%m%d_%H%M%S)}"
status=0

link() {
    local src="$REPO/$1" dst="$TARGET/$2"

    if [ ! -e "$src" ]; then
        echo "нет в репозитории: $1" >&2
        status=1
        return
    fi
    if [ -L "$dst" ] && [ "$(readlink "$dst")" = "$src" ]; then
        return
    fi
    if [ "$dst" -ef "$src" ]; then
        return
    fi
    if [ "$DRY" = 1 ]; then
        echo "would link  ~/$2"
        return
    fi
    if [ -e "$dst" ] || [ -L "$dst" ]; then
        mkdir -p "$BACKUP/$(dirname "$2")"
        mv "$dst" "$BACKUP/$2"
        echo "backed up   ~/$2"
    fi
    mkdir -p "$(dirname "$dst")"
    ln -s "$src" "$dst"
    echo "linked      ~/$2"
}

link hypr/hyprland.lua   .config/hypr/hyprland.lua
for f in "$REPO"/hypr/conf/*.lua; do
    [ -e "$f" ] && link "hypr/conf/$(basename "$f")" ".config/hypr/conf/$(basename "$f")"
done
link hypr/hyprlock.conf  .config/hypr/hyprlock.conf
link hypr/hypridle.conf  .config/hypr/hypridle.conf

link waybar/config.jsonc .config/waybar/config.jsonc
link waybar/style.css    .config/waybar/style.css
link kitty/kitty.conf    .config/kitty/kitty.conf
link cava/config         .config/cava/config
link wofi/config         .config/wofi/config
link wofi/style.css      .config/wofi/style.css

link theme/theme.py            .local/bin/theme
link popups/calendar_popup.py  .local/bin/calendar-popup
link popups/launcher           .local/bin/launcher
link popups/power_menu.py      .local/bin/power-menu
link scripts/wallpaper.sh      .local/bin/wallpaper.sh
link scripts/screenshot.sh     .local/bin/screenshot.sh
link scripts/colorpicker.sh    .local/bin/colorpicker.sh
link scripts/wallpaper.sh      .local/bin/set-wallpaper.sh

for f in "$REPO"/fonts/*.ttf; do
    link "fonts/$(basename "$f")" ".local/share/fonts/hyprland-config/$(basename "$f")"
done
if [ "$DRY" = 0 ] && command -v fc-cache >/dev/null; then
    fc-cache -f "$TARGET/.local/share/fonts/hyprland-config" 2>/dev/null
fi

if [ "$DRY" = 0 ] && [ ! -f "$TARGET/.config/waybar/colors.css" ]; then
    if [ -f "$TARGET/.config/dunst/dunstrc" ]; then
        mkdir -p "$BACKUP/.config/dunst"
        cp -p "$TARGET/.config/dunst/dunstrc" "$BACKUP/.config/dunst/dunstrc"
        echo "backed up   ~/.config/dunst/dunstrc"
    fi
    if [ -f "$TARGET/.config/starship.toml" ]; then
        mkdir -p "$BACKUP/.config"
        cp -p "$TARGET/.config/starship.toml" "$BACKUP/.config/starship.toml"
        echo "backed up   ~/.config/starship.toml"
    fi
    HOME="$TARGET" "$REPO/theme/theme.py" apply --no-reload && echo "generated   colours"
elif [ "$DRY" = 0 ] && [ ! -f "$TARGET/.config/popups/colors.css" ]; then
    HOME="$TARGET" "$REPO/theme/theme.py" apply --no-reload && echo "generated   colours"
fi

exit $status
