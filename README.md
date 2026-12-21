# Hyprland config WH40K

Glass desktop for Arch Linux and Hyprland. Every colour on screen is taken from the current wallpaper,
the one below is Adeptus Mechanicus green.

Made on a laptop with an i5-12450H and an RTX 4060. The installer looks at the machine and picks
the drivers for Intel, AMD or NVIDIA itself.

![desktop](screenshots/desktop.png)

Same desktop, other wallpaper. Nothing was edited by hand, I only pressed `Super+Shift+W`:

![desktop, second wallpaper](screenshots/japan.png)

Tiled, the way it is most of the day:

![tiled windows](screenshots/tiled.png)

| Power menu | Calendar |
|---|---|
| ![power menu](screenshots/power.png) | ![calendar](screenshots/calendar.png) |

| Launcher | Lock screen |
|---|---|
| ![launcher](screenshots/launcher.png) | ![lock screen](screenshots/lock.png) |

## What's included

- **Hyprland** — Lua config (0.56+), blur, glow on the focused window, gradient border
- **One desktop on all screens** — plug in a second monitor and desktop 3 is 3 on both, they switch together (`hypr/conf/desktops.lua`, no plugins). Unplug it and its windows move to the laptop, plug it back and they return
- **Waybar** — three floating islands, Roman numerals for workspaces, Lucide icons, a cog painted with the wallpaper accent instead of a logo. CPU temperature and used memory on the right, click them for btop
- **Calendar** — click the clock: the current wallpaper, big time and a month on frosted glass (arrows or wheel to flip, Esc to close)
- **Power menu** — Super+Esc or the button in the bar: the wallpaper again, actions on a strip of glass, the desktop behind is dimmed and blurred. Arrows and Enter, or the letter under an icon (works in any keyboard layout). Hibernate shows up only if the machine can do it
- **Kitty** — terminal, transparent background, 16 colours from the wallpaper
- **Launcher** — Super+D: search on the left, favourites on the right over the wallpaper (`Alt+1..6` to start, right click to pin or unpin). Most used apps go first, the keyboard layout doesn't matter: `еудуп` finds Telegram. Own GTK window in `popups/`, same as the calendar; it waits hidden in memory (about 40 MB), so it opens in a frame or two
- **Wofi** — clipboard history (Super+Shift+V)
- **Dunst** — notifications
- **Hyprlock** — lock screen: blurred wallpaper, big clock
- **Hypridle** — idle daemon (all timeouts are off, I don't want the laptop to sleep)
- **cava** — audio visualizer (Super+Shift+A)
- **Fish** + starship prompt (the path sits in a flag painted with the wallpaper accent; in kitty it is drawn with palette slots, so lines already on screen change colour with the wallpaper too), fastfetch: `ff` picks a picture size that fits the window and redraws when the window is resized
- **SDDM** — login screen that looks like the lock screen and follows the wallpaper too (`sudo sddm/install.sh`)
- **awww** — wallpapers with a transition

## How the colours work

```
wallpaper ──> wallust (16 colours) ──> theme/theme.py ──> colour files for every program
```

`wallust` only pulls colours out of the picture. Deciding what is the accent, what is the
background and whether the text is still readable happens in `theme/theme.py`:

- the accent is the most vivid colour of the wallpaper, lightened until it reads on a dark background
- the second accent is another vivid colour at least 60° away on the wheel; if the wallpaper has
  only one colour (like the red one above) it becomes a paper-like neutral
- the background is always near black with a hint of the wallpaper's hue
- text contrast is checked (WCAG), so a pale wallpaper can't give you grey text on grey
- black-and-white wallpaper? Then the accent is a light neutral and everything still works
- flat or two-colour pictures that wallust refuses are sampled through `ffmpeg` instead

After that the templates from `theme/templates/` are filled in and every program is told to
re-read its colours. No windows close, it takes about a second.

How loud the neon is (window glow, text glow in the bar, saturation of terminal colours) is one
number: `neon` in `theme/targets.toml`, from 0 to 1.

To colour one more program, add a template and three lines to `theme/targets.toml`.

The login screen runs before you log in, as another user, so it can't look into your home folder.
`sudo sddm/install.sh` puts the theme into the system and makes one folder, `/var/lib/glass-login`,
where `theme.py` drops the colours and a blurred copy of the wallpaper. `--remove` puts the old theme back.

## Install

```bash
git clone https://github.com/potatofreedom/hyprland-config-wh40k.git ~/hyprland-config
cd ~/hyprland-config
./install.sh --dry-run    # shows every command, changes nothing
./install.sh
```

The installer checks the CPU and the graphics card and offers the matching packages:
microcode, Mesa for Intel and AMD, and for NVIDIA the driver that fits the card
(`nvidia-open` for GTX 16xx / RTX, the 580 branch for GTX 9xx / 10xx, nouveau for older ones).
It asks before every step that needs sudo. `--no-packages` and `--no-system` skip those parts.

The repo has to stay where you cloned it: Hyprland, Waybar, Kitty and the scripts are **symlinked**
from it (`scripts/link.sh`), not copied. Edit a file in `~/.config` and you edit the repo.
Whatever was there before goes to `~/.config-backup-<date>/`.

Package list, what to change for your machine and what to do when something breaks: [INSTALL.md](INSTALL.md).

## Keys

| | |
|---|---|
| `Super+Enter` | terminal |
| `Super+D` | launcher |
| `Super+Q` | close window |
| `Super+Shift+W` | next wallpaper + recolour everything |
| `Super+L` | lock |
| `Super+Esc` | power menu |
| `Super+F` / `Super+Shift+F` | fullscreen / maximize |
| `Super+V` | float |
| `Super+1..0` | workspace, with `Shift` — move window there |
| `Super+Shift+S` | screenshot of an area to clipboard |
| `Super+Shift+C` | colour picker |
| `Super+Shift+V` | clipboard history |
| `Super+Shift+A` | cava |

Everything else is in `hypr/conf/binds.lua`.

Wallpapers live in `~/Pictures/Wallpapers`; the green one from the screenshots is in `wallpapers/` and `install.sh` puts it there. A specific one: `wallpaper.sh ~/path/to/picture.jpg`.

## If the session doesn't start

Hyprland 0.57 dropped the old `hyprland.conf` format, that's why the config is Lua now.
If you get a black screen or an error bar after an update:

1. `Ctrl+Alt+F3`, log in
2. `Hyprland --verify-config -c ~/.config/hypr/hyprland.lua` shows the file and line
3. to go back to what you had before the install:

   ```bash
   rm ~/.config/hypr/hyprland.lua     # Hyprland <= 0.56 reads hyprland.conf again when there is no .lua
   cp -a --remove-destination ~/.config-backup-<date>/. ~/
   ```

   `--remove-destination` matters: without it `cp` writes through the symlinks into the repo.
   On 0.57 there is no way back to `hyprland.conf`, fix the line from step 2 instead.

The files in `hypr/conf/` are loaded one by one and keybinds go first, so a mistake in, say,
`rules.lua` leaves you with a working keyboard.

## Tests

```bash
tests/run.sh
```

Checks the colour maths on a few palettes (including grey and very pale ones), the bar config,
the link script and the Hyprland config itself.

## Credits

- icons — [Lucide](https://lucide.dev) (ISC)
- font — [Manrope](https://github.com/sharanda/manrope) (OFL)
- colour extraction — [wallust](https://codeberg.org/explosion-mental/wallust)
