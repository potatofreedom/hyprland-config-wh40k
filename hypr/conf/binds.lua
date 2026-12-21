local mod = "SUPER"
local exec = hl.dsp.exec_cmd
local bin = "~/.local/bin/"

-- ===== Приложения =====
hl.bind(mod .. " + RETURN", exec("kitty"))
hl.bind(mod .. " + E",      exec("thunar"))
hl.bind(mod .. " + B",      exec("firefox"))
hl.bind(mod .. " + D",      exec(bin .. "launcher"))
hl.bind(mod .. " + L",      exec("hyprlock"))
hl.bind(mod .. " + ESCAPE", exec(bin .. "power-menu"))

-- ===== Окна =====
hl.bind(mod .. " + Q",         hl.dsp.window.close())
hl.bind(mod .. " + V",         hl.dsp.window.float({ action = "toggle" }))
hl.bind(mod .. " + P",         hl.dsp.window.pseudo())
hl.bind(mod .. " + J",         hl.dsp.layout("togglesplit"))
hl.bind(mod .. " + F",         hl.dsp.window.fullscreen({ mode = "fullscreen" }))
hl.bind(mod .. " + SHIFT + F", hl.dsp.window.fullscreen({ mode = "maximized" }))
hl.bind(mod .. " + SHIFT + M", hl.dsp.exit())

-- ===== Скриншоты =====
hl.bind("Print",                   exec(bin .. "screenshot.sh full"))
hl.bind(mod .. " + Print",         exec(bin .. "screenshot.sh area"))
hl.bind(mod .. " + SHIFT + Print", exec(bin .. "screenshot.sh window"))
hl.bind(mod .. " + SHIFT + S",     exec(bin .. "screenshot.sh area-clipboard"))

-- ===== Мелочи =====
hl.bind(mod .. " + SHIFT + C", exec(bin .. "colorpicker.sh"))
hl.bind(mod .. " + SHIFT + V", exec("cliphist list | wofi --dmenu | cliphist decode | wl-copy"))
hl.bind(mod .. " + SHIFT + A", exec("kitty --class kitty-cava -e cava"))
hl.bind(mod .. " + SHIFT + W", exec(bin .. "wallpaper.sh random"))

-- ===== Фокус / перемещение / размер стрелками =====
for key, dir in pairs({ left = "left", right = "right", up = "up", down = "down" }) do
    hl.bind(mod .. " + " .. key,         hl.dsp.focus({ direction = dir }))
    hl.bind(mod .. " + SHIFT + " .. key, hl.dsp.window.move({ direction = dir }))
end

local step = 40
for key, d in pairs({ left = { -step, 0 }, right = { step, 0 }, up = { 0, -step }, down = { 0, step } }) do
    hl.bind(mod .. " + CTRL + " .. key,
        hl.dsp.window.resize({ x = d[1], y = d[2], relative = true }),
        { repeating = true })
end

-- ===== Рабочие столы =====
-- Стол общий для всех экранов, см. desktops.lua. Если тот файл сломан,
-- остаются обычные столы Hyprland, у каждого экрана свои.
local linked, desk = pcall(require, "conf.desktops")
linked = linked and type(desk) == "table"

for i = 1, 10 do
    local key = i % 10 -- десятый стол на клавише 0
    hl.bind(mod .. " + " .. key,
        linked and function() desk.go(i) end or hl.dsp.focus({ workspace = i }))
    hl.bind(mod .. " + SHIFT + " .. key,
        linked and function() desk.send(i) end or hl.dsp.window.move({ workspace = i }))
end

hl.bind(mod .. " + mouse_down", linked and function() desk.step(1) end  or hl.dsp.focus({ workspace = "e+1" }))
hl.bind(mod .. " + mouse_up",   linked and function() desk.step(-1) end or hl.dsp.focus({ workspace = "e-1" }))

-- ===== Мышь =====
hl.bind(mod .. " + mouse:272", hl.dsp.window.drag(),   { mouse = true })
hl.bind(mod .. " + mouse:273", hl.dsp.window.resize(), { mouse = true })

-- ===== Медиаклавиши (работают и на экране блокировки) =====
hl.bind("XF86AudioRaiseVolume", exec("pamixer -i 5"), { locked = true, repeating = true })
hl.bind("XF86AudioLowerVolume", exec("pamixer -d 5"), { locked = true, repeating = true })
hl.bind("XF86AudioMute",        exec("pamixer -t"),   { locked = true })
hl.bind("XF86AudioMicMute",     exec("pamixer --default-source -t"), { locked = true })
hl.bind("XF86AudioPlay",        exec("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioNext",        exec("playerctl next"),       { locked = true })
hl.bind("XF86AudioPrev",        exec("playerctl previous"),   { locked = true })

hl.bind("XF86MonBrightnessUp",   exec("brightnessctl set +5%"), { locked = true, repeating = true })
hl.bind("XF86MonBrightnessDown", exec("brightnessctl set 5%-"), { locked = true, repeating = true })
