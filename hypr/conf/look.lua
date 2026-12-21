-- Цвета берутся из обоев: theme.py при каждой смене обоев пишет colors.lua
-- рядом с конфигом. Если файла нет или он битый — остаются эти запасные,
-- так что сессия стартует в любом случае.
local c = {
    bg = "#1e1e2e", fg = "#cdd6f4",
    accent = "#cba6f7", accent2 = "#89b4fa",
    neon = 0.5,
}

local config_home = os.getenv("XDG_CONFIG_HOME") or (os.getenv("HOME") .. "/.config")
local ok, generated = pcall(dofile, config_home .. "/hypr/colors.lua")
if ok and type(generated) == "table" then
    for k, v in pairs(generated) do c[k] = v end
end

-- "#rrggbb" + 0..1  ->  "#rrggbbaa"
local function alpha(hex, a)
    return hex .. string.format("%02x", math.floor(a * 255 + 0.5))
end

-- тот же цвет, но темнее: 1 = как есть, 0 = чёрный
local function shade(hex, k)
    local r, g, b = hex:match("^#(%x%x)(%x%x)(%x%x)")
    if not r then return hex end
    return string.format("#%02x%02x%02x",
        math.floor(tonumber(r, 16) * k + 0.5),
        math.floor(tonumber(g, 16) * k + 0.5),
        math.floor(tonumber(b, 16) * k + 0.5))
end

hl.config({
    general = {
        gaps_in     = 5,
        gaps_out    = 10,
        border_size = 2,
        col = {
            -- рамка одного цвета — акцент обоев. По ней ходит полоса потемнее
            -- (вращение задано в animations.lua), отсюда лёгкое мерцание
            active_border   = { colors = { alpha(c.accent, 0.95), alpha(shade(c.accent, 0.55), 0.95), alpha(c.accent, 0.95) }, angle = 135 },
            -- у остальных окон рамка того же цвета, но приглушённая и без полосы
            inactive_border = alpha(shade(c.accent, 0.6), 0.6),
        },
        layout        = "dwindle",
        allow_tearing = false,
    },

    decoration = {
        rounding       = 16,
        rounding_power = 2,

        active_opacity     = 1.0,
        inactive_opacity   = 1.0,
        fullscreen_opacity = 1.0,
        dim_inactive = true,
        dim_strength = 0.05,

        blur = {
            enabled        = true,
            size           = 8,
            passes         = 3,
            ignore_opacity = true,
            xray           = false,
            noise          = 0.02,
            contrast       = 1.0,
            brightness     = 0.85,
            vibrancy       = 0.2,
            vibrancy_darkness = 0.1,
            popups             = true,
            popups_ignorealpha = 0.2,
        },

        shadow = {
            enabled      = true,
            range        = 30,
            render_power = 3,
            color        = "#00000073",
            offset       = { 0, 8 },
        },

        -- активное окно светится акцентным цветом;
        -- сила свечения — `neon` в theme/targets.toml
        glow = {
            enabled        = c.neon > 0,
            range          = 26,
            render_power   = 3,
            color          = alpha(c.accent, 0.2 + 0.3 * c.neon),
            color_inactive = "#00000000",
        },
    },
})
