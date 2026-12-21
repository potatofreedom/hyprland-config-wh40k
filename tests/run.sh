#!/bin/bash
cd "$(dirname "$0")/.." || exit 1
fail=0

echo "== theme"
python3 -m unittest discover -q theme/tests || fail=1

echo "== waybar"
python3 tests/waybar_test.py | grep -v '^ok'
[ "${PIPESTATUS[0]}" -eq 0 ] || fail=1

echo "== календарь"
python3 tests/calendar_test.py -q || fail=1

echo "== лаунчер"
python3 tests/launcher_test.py -q || fail=1
python3 tests/launcher_window_test.py -q 2>&1 | grep -v 'atspi-WARNING\|^$'; [ "${PIPESTATUS[0]}" -eq 0 ] || fail=1
tests/launcher_client_test.sh | grep -v '^ok'; [ "${PIPESTATUS[0]}" -eq 0 ] || fail=1

echo "== меню питания"
python3 tests/power_test.py -q || fail=1

echo "== ff"
python3 tests/ff_test.py -q || fail=1

echo "== приглашение"
tests/prompt_test.sh | grep -v '^ok'
[ "${PIPESTATUS[0]}" -eq 0 ] || fail=1

echo "== рабочие столы"
if command -v lua >/dev/null; then
    lua tests/desktops_test.lua . | grep -v '^ok'
    [ "${PIPESTATUS[0]}" -eq 0 ] || fail=1
else
    echo "lua не установлен, пропускаю"
fi

echo "== железо и установщик"
tests/hardware_test.sh </dev/null | grep -v '^ok'
[ "${PIPESTATUS[0]}" -eq 0 ] || fail=1

echo "== link.sh"
tests/link_test.sh | grep -v '^ok'
[ "${PIPESTATUS[0]}" -eq 0 ] || fail=1

echo "== экран входа"
tests/sddm_test.sh | grep -v '^ok'
[ "${PIPESTATUS[0]}" -eq 0 ] || fail=1

echo "== старый синтаксис hyprctl dispatch"
old=$(grep -rnE "hyprctl dispatch [a-z]" hypr waybar scripts kitty wofi popups 2>/dev/null | grep -vE "hl\\.dsp|dispatch function")
[ -z "$old" ] || { echo "$old"; fail=1; }

echo "== значки записаны кодами"
raw=$(grep -rlP '[\x{e000}-\x{f8ff}]' theme/templates sddm/glass waybar/config.jsonc 2>/dev/null)
[ -z "$raw" ] || { echo "$raw"; fail=1; }

echo "== hyprland"
if command -v Hyprland >/dev/null; then
    out=$(Hyprland --verify-config -c "$PWD/hypr/hyprland.lua" 2>&1 | sed -n '/Config parsing result/,$p')
    echo "$out" | grep -q "config ok" || { echo "$out"; fail=1; }
else
    echo "Hyprland не установлен, пропускаю"
fi

[ $fail -eq 0 ] && echo "всё ок" || echo "ЕСТЬ ОШИБКИ"
exit $fail
