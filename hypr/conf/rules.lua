-- ===== Правила окон =====

hl.window_rule({ name = "no-maximize-requests", match = { class = ".*" }, suppress_event = "maximize" })

for _, class in ipairs({
    "pavucontrol",
    "blueman-manager",
    "org.kde.polkit-kde-authentication-agent-1",
    "easyeffects",
}) do
    hl.window_rule({ name = "float-" .. class, match = { class = class }, float = true })
end

hl.window_rule({
    name  = "float-term",
    match = { class = "float-term" },
    float = true,
    center = true,
    size = "900 560",
})

hl.window_rule({
    name  = "float-thunar-progress",
    match = { class = "thunar", title = "File Operation Progress" },
    float = true,
})

hl.window_rule({
    name  = "clipboard",
    match = { class = "wofi" },
    float = true,
    center = true,
    size = "780 480",
    rounding = 20,
    opacity = "1.0 override",
    no_shadow = true,
    border_size = 0,
})

hl.window_rule({
    name  = "visualizer",
    match = { class = "kitty-cava" },
    float = true,
    size = "800 300",
    move = "monitor_w*0.25 monitor_h*0.65",
    opacity = "0.85",
    border_size = 0,
    no_anim = true,
    pin = true,
})

hl.window_rule({
    name  = "amnezia",
    match = { class = "AmneziaVPN" },
    float = true,
    center = true,
    move = "((monitor_w-window_w)/2) ((monitor_h-window_h)/2)",
})

hl.window_rule({ name = "glass-code",   match = { class = "Code" },   opacity = "0.92 0.88" })
hl.window_rule({ name = "glass-thunar", match = { class = "thunar" }, opacity = "0.88 0.84" })

-- ===== Layer Rules (блюр для панели, уведомлений, меню питания) =====

hl.layer_rule({ name = "bar",   match = { namespace = "waybar" }, blur = true, ignore_alpha = 0.3, no_anim = true })
hl.layer_rule({ name = "notif", match = { namespace = "notifications" }, blur = true, ignore_alpha = 0.3 })
hl.layer_rule({ name = "power", match = { namespace = "power-menu" }, blur = true, ignore_alpha = 0.2, animation = "fade" })
hl.layer_rule({ name = "launcher", match = { namespace = "launcher" }, animation = "popin 88%" })
hl.layer_rule({ name = "gtk-layers", match = { namespace = "gtk-layer-shell" }, blur = true, ignore_alpha = 0 })
