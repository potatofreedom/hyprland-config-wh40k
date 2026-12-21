# Какой файл настроек берёт starship.
# В kitty — тот, где цвета приглашения заданы номерами из палитры терминала:
# при смене обоев kitty меняет палитру, и флажки перекрашиваются сразу,
# даже в уже напечатанных строках. В других терминалах таких номеров нет,
# там остаётся обычный ~/.config/starship.toml с готовыми цветами.
set -l for_kitty ~/.config/starship-kitty.toml

if test "$TERM" = xterm-kitty
    test -e $for_kitty; and set -gx STARSHIP_CONFIG $for_kitty
else if test "$STARSHIP_CONFIG" = $for_kitty
    # переменная досталась от kitty, из которого запустили эту программу
    set -e STARSHIP_CONFIG
end
