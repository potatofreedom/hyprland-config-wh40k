# ===== Fish Shell Config =====

set -g fish_greeting

alias ls='eza --icons --group-directories-first'
alias ll='eza -la --icons --group-directories-first'
alias lt='eza --tree --icons --level=2'
alias cat='bat'
alias vim='nvim'
alias update='sudo pacman -Syu && yay -Sua'
alias cleanup='sudo pacman -Rns (pacman -Qdtq)'

fish_add_path ~/.local/bin
fish_add_path ~/.rbenv/bin

if type -q rbenv
    status --is-interactive; and rbenv init - fish | source
end

set -gx EDITOR nvim
set -gx VISUAL nvim
set -gx TERMINAL kitty
set -gx BROWSER firefox

if type -q starship
    starship init fish | source
end

if type -q zoxide
    zoxide init fish | source
end
