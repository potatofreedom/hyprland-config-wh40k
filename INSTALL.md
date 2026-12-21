# Install

Made on Arch. It should work on anything Arch-based (EndeavourOS, CachyOS and so on).
On other distros the configs are the same, only the package step is on you.

You need Hyprland 0.56 or newer: the config is Lua, the old `hyprland.conf` format is gone.

Starting from a bare machine? Install Arch with `archinstall` (minimal profile, a user with sudo,
network), reboot, then come back here.

## Quick way

```bash
git clone https://github.com/potatofreedom/hyprland-config-wh40k.git ~/hyprland-config
cd ~/hyprland-config
./install.sh --dry-run    # shows every command, changes nothing
./install.sh
```

Keep the folder where you cloned it. Hyprland, Waybar, Kitty and the scripts are symlinked
from it, so editing a file in `~/.config` edits the repo.

The script asks before each thing that needs sudo. Step by step:

1. looks at the hardware and offers to install the packages
2. copies your current configs to `~/.config-backup-<date>/`
3. copies fish and fastfetch configs, puts the wallpaper into `~/Pictures/Wallpapers`
4. links everything else and generates the colour files
5. GTK/Qt themes, cursor, font rendering
6. sets the wallpaper if Hyprland is already running
7. system files: NVIDIA options, iwd, the SDDM theme. Each one is a separate question

Flags:

| | |
|---|---|
| `--dry-run` | print what would be done |
| `--no-packages` | I'll install packages myself |
| `--no-system` | don't touch anything outside of home |

## What it picks for your hardware

| Hardware | Packages |
|---|---|
| Intel CPU | `intel-ucode` |
| AMD CPU | `amd-ucode` |
| Intel graphics | `mesa vulkan-intel intel-media-driver` |
| AMD graphics | `mesa vulkan-radeon` |
| NVIDIA GTX 16xx, RTX 20xx and newer | `nvidia-open nvidia-utils nvidia-settings libva-nvidia-driver` |
| NVIDIA GTX 750 Ti, 9xx, 10xx | `nvidia-580xx-dkms nvidia-580xx-utils` from AUR |
| older NVIDIA | `vulkan-nouveau` |

A few details:

- with the `linux-lts` kernel you get `nvidia-open-lts`, with zen, hardened or several kernels
  at once `nvidia-open-dkms` plus the headers
- a laptop with two GPUs also gets `nvidia-prime`
- 32-bit libraries are added only if `[multilib]` is enabled in `/etc/pacman.conf`
- anything older stays on nouveau: their last NVIDIA drivers can't run Hyprland at all

The driver is guessed from the PCI id of the card. If the guess is wrong, choose yourself:

```bash
NVIDIA_DRIVER=open ./install.sh      # or 580xx, or nouveau
```

Nothing in the Hyprland config is tied to NVIDIA. `hypr/conf/env.lua` sets the NVIDIA
variables only when the driver is actually loaded, so the same files work on Intel and AMD.

### NVIDIA, the part the script doesn't do

It installs the modprobe options, the pacman hook and enables the suspend services.
Early KMS is two more lines, and I'd rather you type them yourself:

```bash
sudo nano /etc/mkinitcpio.conf
# MODULES=(nvidia nvidia_modeset nvidia_uvm nvidia_drm)
sudo mkinitcpio -P
```

Reboot and check with `nvidia-smi`.

## Packages by hand

```bash
sudo pacman -S --needed \
  hyprland hyprlock hypridle hyprpicker awww \
  xdg-desktop-portal-hyprland xdg-desktop-portal-gtk qt5-wayland qt6-wayland polkit-kde-agent \
  pipewire pipewire-pulse wireplumber pamixer pavucontrol playerctl brightnessctl \
  waybar kitty fish starship wofi dunst cava fastfetch btop eza bat zoxide thunar \
  grim slurp wl-clipboard cliphist jq libnotify ffmpeg \
  python python-gobject python-cairo gtk3 gtk-layer-shell \
  ttf-jetbrains-mono-nerd noto-fonts noto-fonts-cjk noto-fonts-emoji \
  qt5ct kvantum papirus-icon-theme blueman bluez-utils sddm

yay -S --needed wallust bibata-cursor-theme-bin catppuccin-gtk-theme-mocha kvantum-theme-catppuccin-git
```

Plus the drivers from the table above. Lucide and Manrope fonts are in `fonts/`, the script installs them.

With Waybar older than 0.16 a click on a workspace in the bar does nothing, keys and scrolling work.

## After the install

```bash
chsh -s /usr/bin/fish
sudo systemctl enable sddm bluetooth
```

Log out and choose Hyprland. `Super+Shift+W` changes the wallpaper and recolours everything.

Things that are set up for me and you will probably want to change:

| What | Where |
|---|---|
| monitors, refresh rate, scale | `hypr/conf/monitors.lua` |
| keyboard layouts (`us,ru`, Alt+Shift) | `hypr/conf/input.lua` |
| date in the bar is in Russian | `custom/date` in `waybar/config.jsonc` |
| the screen never turns off | `hypr/hypridle.conf` |
| programs on `Super+B`, `Super+E` | `hypr/conf/binds.lua` |
| how strong the neon glow is | `neon` in `theme/targets.toml` |

The login screen theme can be installed or removed separately:

```bash
sudo sddm/install.sh
sudo sddm/install.sh --remove
```

## If something went wrong

**Black screen or an error bar after login.** `Ctrl+Alt+F3`, log in, then:

```bash
Hyprland --verify-config -c ~/.config/hypr/hyprland.lua
```

It prints the file and the line.

**Black screen on NVIDIA.** Check that the driver is loaded: `lsmod | grep nvidia`.
If it isn't, the package doesn't match the card or the kernel, see the table above.

**No sound.** `systemctl --user restart pipewire pipewire-pulse wireplumber`

**I want my old setup back.**

```bash
cp -a --remove-destination ~/.config-backup-<date>/. ~/
```

`--remove-destination` matters: without it `cp` writes through the symlinks into the repo.

**Check that the repo itself is fine.** `tests/run.sh` runs every test and ends with `всё ок`.
