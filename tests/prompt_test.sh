#!/bin/bash
# В kitty приглашение берёт цвета из палитры терминала, в остальных — готовые.
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
H=$(mktemp -d); trap 'rm -rf "$H"' EXIT
fail=0; check() { if eval "$2"; then echo "ok   $1"; else echo "FAIL $1"; fail=1; fi; }

mkdir -p "$H/.config/fish/conf.d"
cp "$REPO/fish/conf.d/prompt.fish" "$H/.config/fish/conf.d/" 2>/dev/null
ask() { env -u STARSHIP_CONFIG HOME="$H" XDG_CONFIG_HOME="$H/.config" "$@" fish -c 'echo $STARSHIP_CONFIG'; }

check "без готового файла kitty ничего не трогает" '[ -z "$(ask TERM=xterm-kitty)" ]'
touch "$H/.config/starship-kitty.toml"
check "в kitty — файл с номерами палитры"  '[ "$(ask TERM=xterm-kitty)" = "$H/.config/starship-kitty.toml" ]'
check "в другом терминале — обычный"       '[ -z "$(ask TERM=xterm-256color)" ]'
check "программа, запущенная из kitty, не тащит его настройку за собой" \
      '[ -z "$(ask TERM=xterm-256color STARSHIP_CONFIG="$H/.config/starship-kitty.toml")" ]'
check "свой файл пользователя остаётся"    '[ "$(ask TERM=xterm-256color STARSHIP_CONFIG=/my.toml)" = /my.toml ]'

exit $fail
