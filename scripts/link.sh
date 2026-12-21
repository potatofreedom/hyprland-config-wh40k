#!/bin/bash
# Раскладывает конфиги из репозитория по $HOME симлинками, по одному файлу.
#
# Файлы именно линкуются, а не копируются: правишь ~/.config/... — правишь
# репозиторий, и они больше не расходятся. Папки остаются обычными папками:
# сгенерированные файлы с цветами лежат рядом с линками и в git не попадают.
#
#   link.sh              разложить всё
#   link.sh --dry-run    только показать, что изменится
#   link.sh --home DIR   работать с DIR вместо $HOME (для тестов)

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

# install.sh передаёт свою папку бэкапа, чтобы всё старое лежало в одном месте
BACKUP="${BACKUP_DIR:-$TARGET/.config-backup-$(date +%Y%m%d_%H%M%S)}"
status=0

# link <путь в репозитории> <путь от домашней папки>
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
    # папка в ~/.config сама симлинк в репозиторий: это уже тот же самый файл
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

# --- Hyprland ---
link hypr/hyprland.lua   .config/hypr/hyprland.lua
for f in "$REPO"/hypr/conf/*.lua; do
    [ -e "$f" ] && link "hypr/conf/$(basename "$f")" ".config/hypr/conf/$(basename "$f")"
done
link hypr/hyprlock.conf  .config/hypr/hyprlock.conf
link hypr/hypridle.conf  .config/hypr/hypridle.conf

# --- панель, терминал, визуализатор ---
link waybar/config.jsonc .config/waybar/config.jsonc
link waybar/style.css    .config/waybar/style.css
link kitty/kitty.conf    .config/kitty/kitty.conf
link cava/config         .config/cava/config
link wofi/config         .config/wofi/config
link wofi/style.css      .config/wofi/style.css

# --- скрипты ---
link theme/theme.py            .local/bin/theme
link popups/calendar_popup.py  .local/bin/calendar-popup
link popups/launcher           .local/bin/launcher
link popups/power_menu.py      .local/bin/power-menu
link scripts/wallpaper.sh      .local/bin/wallpaper.sh
link scripts/screenshot.sh     .local/bin/screenshot.sh
link scripts/colorpicker.sh    .local/bin/colorpicker.sh
# старое имя: на него ещё завязана сессия, которую не перезапускали
link scripts/wallpaper.sh      .local/bin/set-wallpaper.sh

# --- шрифты ---
for f in "$REPO"/fonts/*.ttf; do
    link "fonts/$(basename "$f")" ".local/share/fonts/hyprland-config/$(basename "$f")"
done
if [ "$DRY" = 0 ] && command -v fc-cache >/dev/null; then
    fc-cache -f "$TARGET/.local/share/fonts/hyprland-config" 2>/dev/null
fi

# --- цвета ---
# waybar, kitty и hyprlock читают файлы с цветами, которых нет до первой
# смены обоев. Создаём их сразу, чтобы ничего не стартовало «голым».
if [ "$DRY" = 0 ] && [ ! -f "$TARGET/.config/waybar/colors.css" ]; then
    # dunstrc theme.py переписывает целиком — старый сохраняем
    if [ -f "$TARGET/.config/dunst/dunstrc" ]; then
        mkdir -p "$BACKUP/.config/dunst"
        cp -p "$TARGET/.config/dunst/dunstrc" "$BACKUP/.config/dunst/dunstrc"
        echo "backed up   ~/.config/dunst/dunstrc"
    fi
    # то же с приглашением терминала
    if [ -f "$TARGET/.config/starship.toml" ]; then
        mkdir -p "$BACKUP/.config"
        cp -p "$TARGET/.config/starship.toml" "$BACKUP/.config/starship.toml"
        echo "backed up   ~/.config/starship.toml"
    fi
    HOME="$TARGET" "$REPO/theme/theme.py" apply --no-reload && echo "generated   colours"
elif [ "$DRY" = 0 ] && [ ! -f "$TARGET/.config/popups/colors.css" ]; then
    # обновились со старой версии, где лаунчера и календаря ещё не было
    HOME="$TARGET" "$REPO/theme/theme.py" apply --no-reload && echo "generated   colours"
fi

exit $status
