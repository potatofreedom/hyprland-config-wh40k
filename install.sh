#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$SCRIPT_DIR/scripts/hardware.sh"

usage() {
    cat <<EOF
usage: install.sh [--dry-run] [--no-packages] [--no-system]

  --dry-run       only show what would be done
  --no-packages   don't offer to install packages
  --no-system     skip the part that needs sudo (NVIDIA, iwd, SDDM)

The NVIDIA driver is picked from the card. To choose yourself:
  NVIDIA_DRIVER=open|580xx|nouveau ./install.sh
EOF
}

DRY=0 PACKAGES=1 SYSTEM=1
for arg in "$@"; do
    case "$arg" in
        --dry-run)     DRY=1 ;;
        --no-packages) PACKAGES=0 ;;
        --no-system)   SYSTEM=0 ;;
        -h|--help)     usage; exit 0 ;;
        *)             usage >&2; exit 2 ;;
    esac
done

GREEN='\033[0;32m' BLUE='\033[0;34m' PURPLE='\033[0;35m' YELLOW='\033[1;33m' NC='\033[0m'

step() { echo -e "${YELLOW}[$1/7] $2${NC}"; }
note() { echo -e "  ${BLUE}$1${NC} $2"; }

run() {
    if ((DRY)); then
        echo "    $*"
    else
        "$@"
    fi
}

confirm() {
    if ((DRY)); then
        echo "  $1 [y/N] y"
        return 0
    fi
    read -p "  $1 [y/N] " -n 1 -r
    echo
    [[ $REPLY =~ ^[Yy]$ ]]
}

BASE_PACKAGES=(
    hyprland hyprlock hypridle hyprpicker awww
    xdg-desktop-portal-hyprland xdg-desktop-portal-gtk qt5-wayland qt6-wayland polkit-kde-agent
    pipewire pipewire-pulse wireplumber pamixer pavucontrol playerctl brightnessctl
    waybar kitty fish starship wofi dunst cava fastfetch btop eza bat zoxide thunar
    grim slurp wl-clipboard cliphist jq libnotify ffmpeg
    python python-gobject python-cairo gtk3 gtk-layer-shell
    ttf-jetbrains-mono-nerd noto-fonts noto-fonts-cjk noto-fonts-emoji
    qt5ct kvantum papirus-icon-theme blueman bluez-utils sddm
)
AUR_PACKAGES=(wallust bibata-cursor-theme-bin catppuccin-gtk-theme-mocha kvantum-theme-catppuccin-git)

echo -e "${PURPLE}"
echo "  ╔══════════════════════════════════════╗"
echo "  ║   Hyprland config installer          ║"
echo "  ║   glass + colours from wallpaper     ║"
echo "  ╚══════════════════════════════════════╝"
echo -e "${NC}"
((DRY)) && echo "  dry run: nothing is changed, commands are only printed"

step 1 "Hardware and packages"

NVIDIA=$(nvidia_choice)
MODULE=$(nvidia_module_package)

echo "  CPU     $(cpu_vendor)"
while read -r vendor id; do
    [ -n "$vendor" ] || continue
    if [ "$vendor" = nvidia ]; then
        echo "  GPU     nvidia $id  ->  driver: $NVIDIA"
    else
        echo "  GPU     $vendor $id"
    fi
done < <(gpus)
is_laptop && echo "  laptop  yes" || echo "  laptop  no"

case "$NVIDIA" in
    580xx)   echo "  This card is too old for the current NVIDIA driver, it gets the 580 branch from AUR." ;;
    nouveau) echo "  This card is too old for any NVIDIA driver that Hyprland works with, it stays on nouveau." ;;
esac

pacman_list=("${BASE_PACKAGES[@]}")
aur_list=("${AUR_PACKAGES[@]}")
while IFS=: read -r where name; do
    case "$where" in
        pacman) pacman_list+=("$name") ;;
        aur)    aur_list+=("$name") ;;
    esac
done < <(hardware_packages)

if ((PACKAGES)); then
    if ! command -v pacman > /dev/null; then
        echo "  No pacman here. Install these with your package manager:"
        echo "    ${pacman_list[*]} ${aur_list[*]}"
    elif confirm "Install packages (${#pacman_list[@]} from the repos, ${#aur_list[@]} from AUR)?"; then
        run sudo pacman -S --needed "${pacman_list[@]}"
        helper=$(command -v yay || command -v paru || true)
        if [ -n "$helper" ]; then
            run "$helper" -S --needed "${aur_list[@]}"
        else
            echo "  No yay or paru found. Install these from AUR yourself:"
            echo "    ${aur_list[*]}"
        fi
    fi
fi

step 2 "Backup"
BACKUP_DIR="$HOME/.config-backup-$(date +%Y%m%d_%H%M%S)"
run mkdir -p "$BACKUP_DIR/.config"

for dir in hypr kitty fish waybar wofi dunst cava fastfetch wallust gtk-3.0 gtk-4.0 qt5ct Kvantum fontconfig; do
    if [ -d "$HOME/.config/$dir" ]; then
        run cp -r "$HOME/.config/$dir" "$BACKUP_DIR/.config/"
        echo "  backed up ~/.config/$dir"
    fi
done
if [ -f "$HOME/.config/starship.toml" ]; then
    run cp "$HOME/.config/starship.toml" "$BACKUP_DIR/.config/"
    echo "  backed up ~/.config/starship.toml"
fi
echo -e "${GREEN}  old files go to $BACKUP_DIR${NC}"

step 3 "Shell, fastfetch, wallpaper"
for dir in .config/fish/conf.d .config/fastfetch .config/gtk-3.0 .config/gtk-4.0 .config/qt5ct \
           .config/Kvantum .config/fontconfig .icons/default .local/bin Pictures/Wallpapers Pictures/Screenshots; do
    run mkdir -p "$HOME/$dir"
done

run cp "$SCRIPT_DIR/fish/config.fish" "$HOME/.config/fish/"
run cp "$SCRIPT_DIR"/fish/conf.d/*.fish "$HOME/.config/fish/conf.d/"
run cp "$SCRIPT_DIR/fastfetch/config.jsonc" "$SCRIPT_DIR/fastfetch"/logo*.txt "$HOME/.config/fastfetch/"
run cp --update=none "$SCRIPT_DIR"/wallpapers/* "$HOME/Pictures/Wallpapers/"

step 4 "Linking configs, generating colours"
if ((DRY)); then
    BACKUP_DIR="$BACKUP_DIR" "$SCRIPT_DIR/scripts/link.sh" --dry-run | sed 's/^/    /'
else
    BACKUP_DIR="$BACKUP_DIR" "$SCRIPT_DIR/scripts/link.sh"
fi
note "Hyprland, Waybar, Kitty, Wofi, cava, popups" "linked"

step 5 "GTK/Qt themes, cursor, fonts"
run cp "$SCRIPT_DIR/gtk/settings.ini"         "$HOME/.config/gtk-3.0/settings.ini"
run cp "$SCRIPT_DIR/gtk/gtk4-settings.ini"    "$HOME/.config/gtk-4.0/settings.ini"
run cp "$SCRIPT_DIR/qt5ct/qt5ct.conf"         "$HOME/.config/qt5ct/qt5ct.conf"
run cp "$SCRIPT_DIR/kvantum/kvantum.kvconfig" "$HOME/.config/Kvantum/kvantum.kvconfig"
run cp "$SCRIPT_DIR/cursor/index.theme"       "$HOME/.icons/default/index.theme"
run cp "$SCRIPT_DIR/fontconfig/fonts.conf"    "$HOME/.config/fontconfig/fonts.conf"

step 6 "Wallpaper"
if ((DRY)); then
    echo "    wallpaper.sh restore"
elif [ -n "$WAYLAND_DISPLAY" ] && pgrep -x awww-daemon > /dev/null; then
    "$HOME/.local/bin/wallpaper.sh" restore || true
else
    echo "  wallpaper and colours are applied on the first login to Hyprland"
fi

step 7 "System files (sudo)"
if ((SYSTEM)); then
    if [ -n "$MODULE" ] && confirm "NVIDIA: modprobe options, initramfs hook, suspend services?"; then
        run sudo install -Dm644 -b -S .bak "$SCRIPT_DIR/system/nvidia.conf" /etc/modprobe.d/nvidia.conf
        if [ -f "$SYSROOT/etc/mkinitcpio.conf" ]; then
            hook=$(mktemp)
            awk -v module="$MODULE" -v kernels="$(installed_kernels)" '
                /@MODULE@/ { print "Target=" module; next }
                /@KERNELS@/ { n = split(kernels, k, " "); for (i = 1; i <= n; i++) print "Target=" k[i]; next }
                { print }' "$SCRIPT_DIR/system/nvidia.hook" > "$hook"
            ((DRY)) && sed 's/^/      | /' "$hook"
            run sudo install -Dm644 "$hook" /etc/pacman.d/hooks/nvidia.hook
            rm -f "$hook"
        fi
        run sudo systemctl enable nvidia-suspend.service nvidia-hibernate.service nvidia-resume.service
        note "NVIDIA" "done. For early KMS see INSTALL.md, the part about mkinitcpio"
    fi

    if systemctl is-enabled -q iwd 2> /dev/null && confirm "iwd: put my /etc/iwd/main.conf (yours is kept as main.conf.bak)?"; then
        run sudo install -Dm644 -b -S .bak "$SCRIPT_DIR/system/iwd-main.conf" /etc/iwd/main.conf
    fi

    if command -v sddm > /dev/null && confirm "SDDM: install the login screen theme?"; then
        run sudo "$SCRIPT_DIR/sddm/install.sh"
    fi
else
    echo "  skipped"
fi

echo
echo -e "${GREEN}Done.${NC} Old files, if there were any: $BACKUP_DIR"
echo
echo "  1. your own wallpapers go to ~/Pictures/Wallpapers (one is already there)"
echo "  2. log out and into Hyprland again (Super+Shift+M)"
echo "  3. Super+Shift+W picks the next wallpaper and recolours everything"
