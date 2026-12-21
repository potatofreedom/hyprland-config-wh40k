hl.config({
    dwindle = {
        preserve_split = true,
        smart_split    = false,
        smart_resizing = true,
    },

    master = {
        new_status = "master",
    },

    misc = {
        force_default_wallpaper  = 0,
        disable_hyprland_logo    = true,
        disable_splash_rendering = true,
        mouse_move_enables_dpms  = true,
        key_press_enables_dpms   = true,
        vrr = 0,
        animate_manual_resizes       = true,
        animate_mouse_windowdragging = true,
        enable_swallow = true,
        swallow_regex  = "^(kitty)$",
    },

    xwayland = {
        force_zero_scaling = true,
    },
})
