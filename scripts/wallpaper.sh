#!/bin/bash

DIR="$HOME/Pictures/Wallpapers"
THEME="$(dirname "$(readlink -f "$0")")/../theme/theme.py"
STATE="$HOME/.cache/theme/wallpaper"

case "${1:-random}" in
    random)
        current=$(cat "$STATE" 2>/dev/null)
        img=$(find "$DIR" -type f \( -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.png' -o -iname '*.webp' \) \
              ! -path "$current" | shuf -n 1)
        [ -z "$img" ] && img="$current"
        ;;
    restore)
        img=$(cat "$STATE" 2>/dev/null)
        [ -f "$img" ] || exec "$0" random
        ;;
    *)
        img="$1"
        ;;
esac

if [ ! -f "$img" ]; then
    "$THEME" apply
    echo "в $DIR нет обоев" >&2
    exit 1
fi

awww img "$img" \
    --transition-type grow \
    --transition-pos "0.925,0.977" \
    --transition-step 90 \
    --transition-fps 60 \
    --transition-duration 2 &

"$THEME" apply --image "$img"
wait
