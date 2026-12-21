set -l for_kitty ~/.config/starship-kitty.toml

if test "$TERM" = xterm-kitty
    test -e $for_kitty; and set -gx STARSHIP_CONFIG $for_kitty
else if test "$STARSHIP_CONFIG" = $for_kitty
    set -e STARSHIP_CONFIG
end
