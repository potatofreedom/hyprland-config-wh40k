#!/bin/bash
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
D=$(mktemp -d); pids=(); trap 'kill "${pids[@]}" 2>/dev/null; rm -rf "$D"' EXIT
fail=0; check() { if eval "$2"; then echo "ok   $1"; else echo "FAIL $1"; fail=1; fi; }
export XDG_RUNTIME_DIR="$D" WAYLAND_DISPLAY=wayland-test
PIDFILE="$D/launcher-wayland-test.pid"

mkdir "$D/popups" "$D/bin"; cp "$REPO/popups/launcher" "$D/popups/"
ln -s "$D/popups/launcher" "$D/bin/launcher"
printf '#!/bin/bash\necho "start $*" >> "%s/log"\n' "$D" > "$D/popups/launcher.py"; chmod +x "$D/popups/launcher.py"
log() { cat "$D/log" 2>/dev/null; rm -f "$D/log"; }
wait_for() { for _ in $(seq 50); do [ -e "$1" ] && return; sleep 0.02; done; }

"$D/bin/launcher"
check "not running: starts it"          '[ "$(log)" = "start " ]'
"$D/bin/launcher" --hidden
check "autostart: starts it hidden"     '[ "$(log)" = "start --hidden" ]'

printf 'trap "touch %s/woken" USR1; touch %s/ready; while :; do sleep 0.05; done\n' "$D" "$D" > "$D/fake"
bash "$D/fake" popups/launcher.py & pids+=($!); echo $! > "$PIDFILE"; wait_for "$D/ready"
"$D/bin/launcher"; wait_for "$D/woken"
check "running: wakes it"               '[ -e "$D/woken" ] && [ -z "$(log)" ]'
rm -f "$D/woken"; "$D/bin/launcher" --hidden; sleep 0.2
check "autostart does not pop it up"    '[ ! -e "$D/woken" ] && [ -z "$(log)" ]'

sleep 30 & other=$!; pids+=($other); echo $other > "$PIDFILE"
"$D/bin/launcher"; sleep 0.1
check "never signals a stranger"        'kill -0 $other 2>/dev/null && [ "$(log)" = "start " ]'
echo "" > "$PIDFILE"; "$D/bin/launcher" 2>"$D/err"
check "empty pid file"                  '[ "$(log)" = "start " ] && [ ! -s "$D/err" ]'
echo 999999999 > "$PIDFILE"; "$D/bin/launcher" 2>"$D/err"
check "process is gone"                 '[ "$(log)" = "start " ] && [ ! -s "$D/err" ]'
exit $fail
