local root = arg[1] or "."
local fail = 0
local function check(name, ok)
    print((ok and "ok   " or "FAIL ") .. name)
    if not ok then fail = 1 end
end

local function setup(monitors, workspaces)
    local asked, handlers = {}, {}
    for _, m in ipairs(monitors) do
        m.enabled, m.active_workspace = true, { id = m.on, special = false }
        m.set_workspace = function(self, id)
            asked[#asked + 1] = self.name .. ":" .. id
            self.active_workspace = { id = id, special = false }
        end
    end
    local noop = function() return {} end
    hl = {
        get_monitors = function() return monitors end,
        get_active_monitor = function() for _, m in ipairs(monitors) do if m.focused then return m end end end,
        get_workspaces = function() return workspaces or {} end,
        get_windows = function() return {} end,
        workspace_rule = function() return { set_enabled = noop } end,
        timer = noop,
        on = function(event, fn) handlers[event] = fn end,
        dispatch = function(what) asked[#asked + 1] = what end,
        dsp = {
            focus = function(o) return "focus " .. o.workspace end,
            window = { move = function(o) return "move " .. o.workspace end },
            workspace = { move = noop },
        },
    }
    return dofile(root .. "/hypr/conf/desktops.lua"), asked, handlers
end

local function two(focused, a, b)
    return { { name = "HDMI-A-1", id = 1, on = b, focused = focused == 2 },
             { name = "eDP-1", id = 0, on = a, focused = focused == 1 } }
end
local function str(t) return table.concat(t, ", ") end

local d, asked = setup(two(1, 1, 11))
d.go(3)
check("на ноутбуке стол 3 — это 3", str(asked) == "focus 3")

d, asked = setup(two(2, 1, 11))
d.go(3)
check("на втором экране стол 3 — это 13", str(asked) == "focus 13")

d, asked = setup(two(2, 1, 11))
d.send(10)
check("окно со второго экрана остаётся на втором", str(asked) == "move 20")

local on
d, asked, on = setup(two(1, 3, 11))
on["workspace.active"]({ id = 3, special = false, monitor = { name = "eDP-1" } })
check("второй экран идёт за первым", str(asked) == "HDMI-A-1:13")
on["workspace.active"]({ id = 3, special = false, monitor = { name = "eDP-1" } })
check("повтор ничего не меняет", #asked == 1)

d, asked, on = setup(two(2, 1, 14))
on["workspace.active"]({ id = 14, special = false, monitor = { name = "HDMI-A-1" } })
check("первый экран идёт за вторым", str(asked) == "eDP-1:4")

d, asked, on = setup(two(1, 1, 11))
on["workspace.active"]({ id = -99, special = true, monitor = { name = "eDP-1" } })
check("особый стол второй экран не трогает", #asked == 0)

d, asked, on = setup({ { name = "eDP-1", id = 0, on = 2, focused = true } })
on["workspace.active"]({ id = 2, special = false, monitor = { name = "eDP-1" } })
d.go(5)
check("с одним экраном всё как раньше", str(asked) == "focus 5")

local busy = { { id = 1, windows = 1 }, { id = 2, windows = 0 }, { id = 14, windows = 2 }, { id = -99, windows = 1 } }
d, asked = setup(two(1, 1, 11), busy)
d.step(1)
check("колесо пропускает пустые и видит второй экран", str(asked) == "focus 4")
d, asked = setup(two(1, 1, 11), busy)
d.step(-1)
check("колесо ходит по кругу", str(asked) == "focus 4")
d, asked = setup(two(1, 1, 11), {})
d.step(1)
check("крутить некуда — стоим на месте", #asked == 0)

os.exit(fail)
