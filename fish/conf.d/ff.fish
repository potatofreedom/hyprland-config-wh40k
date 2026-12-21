status is-interactive; or exit

function ff --description 'fastfetch по размеру окна'
    if set -q argv[1]; or not isatty stdout
        command fastfetch $argv
        return
    end
    printf '\e[22J'
    __ff_draw
    set -g __ff_shown
end

function __ff_draw
    set -l dir ~/.config/fastfetch
    set -l config (string match -rv '^\s*(//.*|"break",)$' <$dir/config.jsonc)
    set -l text (printf '%s\n' $config | command fastfetch -c - --logo none --pipe)
    set -l text_cols (math "max(0, $(string join ', ' 0 (string length --visible -- $text)))")

    set -l name
    set -l rows 0
    set -l place left
    for try in logo logo-medium logo-small
        set -l art (command cat $dir/$try.txt 2>/dev/null)
        set -q art[1]; or continue
        set name $try
        set rows (count $art)
        test (math (string length --visible -- $art[1]) + 5 + $text_cols) -le $COLUMNS
        and test (math $rows + 4) -le $LINES
        and break
        if test $try = logo-small; and test (math $rows + (count $text) + 4) -le $LINES
            set place top
        end
    end

    set -l breaks
    if test $place = left; and test $rows -gt (count $text)
        set breaks (string repeat -n (math "floor(($rows - $(count $text)) / 2)") '"break",')
    end

    printf '\e[H\e[2J\e[?7l'
    string replace '"modules": [' "\"modules\": [$breaks" -- $config \
        | command fastfetch -c - --logo $dir/$name.txt --logo-position $place
    printf '\e[?7h'
end

function __ff_forget --on-event fish_preexec
    set -e __ff_shown
end

function __ff_resize --on-signal WINCH
    set -q __ff_shown; or return
    __ff_draw
    commandline -f repaint
end
