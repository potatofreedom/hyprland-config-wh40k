#!/bin/bash
# link.sh must be safe to run twice and must never destroy a file it replaces.
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
H=$(mktemp -d); trap 'rm -rf "$H"' EXIT
fail=0; check() { if eval "$2"; then echo "ok   $1"; else echo "FAIL $1"; fail=1; fi; }

mkdir -p "$H/.config/kitty"; echo "mine" > "$H/.config/kitty/kitty.conf"
mkdir -p "$H/.config/dunst"; echo "mine-dunst" > "$H/.config/dunst/dunstrc"
echo "mine-prompt" > "$H/.config/starship.toml"

"$REPO/scripts/link.sh" --home "$H" >/dev/null 2>&1
check "exits 0"                       '[ $? -eq 0 ]'
check "kitty.conf is a link to repo"  '[ "$(readlink "$H/.config/kitty/kitty.conf")" = "$REPO/kitty/kitty.conf" ]'
check "power menu is on the path"      '[ "$(readlink "$H/.local/bin/power-menu")" = "$REPO/popups/power_menu.py" ]'
check "keys and the bar open it"       'grep -q "bin .. \"power-menu\"" "$REPO/hypr/conf/binds.lua" && grep -q "bin/power-menu" "$REPO/waybar/config.jsonc"'
check "old kitty.conf kept in backup" 'grep -qx mine "$H"/.config-backup-*/.config/kitty/kitty.conf'
check "old dunstrc kept before colours overwrite it" 'grep -qx mine-dunst "$H"/.config-backup-*/.config/dunst/dunstrc'
check "old starship.toml kept before colours overwrite it" 'grep -qx mine-prompt "$H"/.config-backup-*/.config/starship.toml'
check "prompt is generated"           'grep -q "^\[directory\]" "$H/.config/starship.toml"'
check "hyprland.lua linked"           '[ "$(readlink "$H/.config/hypr/hyprland.lua")" = "$REPO/hypr/hyprland.lua" ]'
check "every conf module linked"      '[ "$(ls "$REPO"/hypr/conf/*.lua | wc -l)" -eq "$(find "$H/.config/hypr/conf" -type l | wc -l)" ]'
check "every linked script can be run"  '[ -z "$(find -L "$H/.local/bin" -type f ! -perm -u+x)" ]'
check "launcher on PATH dir"          '[ -x "$H/.local/bin/launcher" ]'
check "calendar on PATH dir"          '[ -x "$H/.local/bin/calendar-popup" ]'
check "calendar colours are generated" 'grep -q "define-color accent" "$H/.config/popups/colors.css"'
check "theme on PATH dir"             '[ -x "$H/.local/bin/theme" ]'
check "fonts linked"                  '[ -e "$H/.local/share/fonts/hyprland-config/Manrope.ttf" ]'
check "colours exist right after linking" '[ -f "$H/.config/waybar/colors.css" ] && [ -f "$H/.config/hypr/colors.lua" ] && [ -f "$H/.config/kitty/colors.conf" ]'
check "no dangling links"             '[ -z "$(find "$H" -xtype l)" ]'

before=$(find "$H" | sort | md5sum)
out=$("$REPO/scripts/link.sh" --home "$H" 2>&1)
check "second run changes nothing"    '[ "$before" = "$(find "$H" | sort | md5sum)" ]'
check "second run makes no backup"    '[ "$(ls -d "$H"/.config-backup-* | wc -l)" -eq 1 ]'

# обновление со старой версии: основные цвета уже есть, а этих ещё не было
rm "$H/.config/popups/colors.css"
"$REPO/scripts/link.sh" --home "$H" >/dev/null 2>&1
check "colours added by an update are generated" '[ -f "$H/.config/popups/colors.css" ]'

D=$(mktemp -d)
"$REPO/scripts/link.sh" --home "$D" --dry-run >/dev/null 2>&1
check "dry run touches nothing"       '[ -z "$(ls -A "$D")" ]'
rm -rf "$D"

# install.sh и link.sh должны складывать старое в одну папку и в одном виде,
# иначе команда отката из README возвращает не всё.
H3=$(mktemp -d); mkdir -p "$H3/.config/kitty"; echo "mine" > "$H3/.config/kitty/kitty.conf"
BACKUP_DIR="$H3/old" "$REPO/scripts/link.sh" --home "$H3" >/dev/null 2>&1
check "backup goes where install.sh says" 'grep -qx mine "$H3/old/.config/kitty/kitty.conf"'
check "install.sh keeps the same layout"  '! grep -qE "cp .*\\\$BACKUP_DIR/\"?\$" "$REPO/install.sh"'
rm -rf "$H3"

# ~/.config/waybar может уже быть симлинком на папку в репозитории (так делают
# stow и ручная раскладка). Тогда файл в ~/.config и файл в репозитории — один
# и тот же, и трогать его нельзя. Проверяем на копии репозитория.
R2=$(mktemp -d); H2=$(mktemp -d)
cp -r "$REPO"/{hypr,waybar,kitty,cava,wofi,popups,theme,scripts,fonts,wallust} "$R2/"
mkdir -p "$H2/.config"; ln -s "$R2/waybar" "$H2/.config/waybar"
"$R2/scripts/link.sh" --home "$H2" >/dev/null 2>&1
check "repo file survives a folder symlink" '[ -f "$R2/waybar/config.jsonc" ] && [ ! -L "$R2/waybar/config.jsonc" ]'
rm -rf "$R2" "$H2"

exit $fail
