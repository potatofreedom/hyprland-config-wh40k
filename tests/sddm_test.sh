#!/bin/bash
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
fail=0; check() { if eval "$2"; then echo "ok   $1"; else echo "FAIL $1"; fail=1; fi; }
THEME="$D/usr/share/sddm/themes/glass"; CONF="$D/etc/sddm.conf.d/theme.conf"
KEPT="$D/etc/sddm-theme.before-glass.conf"

mkdir -p "$D/etc/sddm.conf.d"
printf '[Theme]\nCurrent=sugar-candy\nCursorTheme=Mine\n' > "$CONF"

DESTDIR="$D" "$REPO/sddm/install.sh" >/dev/null 2>&1
check "exits 0"                          '[ $? -eq 0 ]'
check "theme files are in place"         '[ -f "$THEME/Main.qml" ] && [ -f "$THEME/metadata.desktop" ] && [ -f "$THEME/theme.conf" ]'
check "fonts travel with the theme"      '[ -f "$THEME/fonts/Manrope.ttf" ] && [ -f "$THEME/fonts/lucide.ttf" ]'
check "colours come from the data dir"   '[ "$(readlink "$THEME/theme.conf.user")" = /var/lib/glass-login/colors.conf ]'
check "data dir exists"                  '[ -d "$D/var/lib/glass-login" ]'
check "theme is switched on"             'grep -qx "Current=glass" "$CONF"'
check "cursor setting survives"          'grep -qx "CursorTheme=Mine" "$CONF"'
check "old setting is kept aside"        'grep -qx "Current=sugar-candy" "$KEPT"'
check "nothing extra in sddm.conf.d"     '[ "$(ls "$D/etc/sddm.conf.d")" = theme.conf ]'

DESTDIR="$D" "$REPO/sddm/install.sh" >/dev/null 2>&1
check "second run keeps the first backup" 'grep -qx "Current=sugar-candy" "$KEPT"'

rm "$KEPT"; printf '[Theme]\nCurrent=sugar-candy\n' > "$CONF.before-glass"
DESTDIR="$D" "$REPO/sddm/install.sh" >/dev/null 2>&1
check "misplaced backup is moved out"    '[ "$(ls "$D/etc/sddm.conf.d")" = theme.conf ] && grep -qx "Current=sugar-candy" "$KEPT"'
check "and the theme is still on"        'grep -qx "Current=glass" "$CONF"'

DESTDIR="$D" "$REPO/sddm/install.sh" --remove >/dev/null 2>&1
check "remove brings the old theme back" 'grep -qx "Current=sugar-candy" "$CONF" && [ ! -e "$THEME" ]'

if [ "$(id -u)" -ne 0 ]; then
    "$REPO/sddm/install.sh" >/dev/null 2>&1
    check "refuses to run without root"  '[ $? -ne 0 ]'
fi

used=$(grep -o 'config\.[a-z0-9_]*' "$REPO/sddm/glass/Main.qml" | cut -d. -f2 | sort -u)
for k in $used; do
    check "theme.conf has $k"            'grep -q "^$k=" "$REPO/sddm/glass/theme.conf"'
done
for k in $(grep -o '^[a-z0-9_]*=' "$REPO/theme/templates/sddm.conf" | tr -d =); do
    check "template key $k is used"      'echo "$used" | grep -qx "$k"'
done
check "theme paints the same folder theme.py writes to" \
      '[ "$(grep -c /var/lib/glass-login "$REPO/theme/targets.toml")" -ge 2 ] && grep -q "^background=/var/lib/glass-login/" "$REPO/sddm/glass/theme.conf"'

exit $fail
