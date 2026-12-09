-- campaign_check_battle.lua -- campaign check, battle side (test pack only: script/battle/mod/flyer_bench_battle.lua).
-- [PATCH-906 2026-12-08, report S12] Watches the one battle the campaign half (campaign_check_bench.lua) started from
-- the campaign; it decides nothing, kills nothing and never ends the battle (the driver closes the game). Lines
-- (flyer_bench_status.txt):
--   "battle_loaded from_campaign=<bool> mp=<bool>"            when this script runs
--   "battle phase <name>"                                     on every change of bm:get_current_phase_name()
--   "battle_mrp_dialogs <ids|none>"                           UI root children named mrp_*, on every change
--   "battle click start"                                      the deployment's start button, clicked once
--   "battle_mrp_dialogs_final <ids|none>", "battle_done"      RUN_S of real time after the phase "Deployed"
--   "bench_fail battle_<why>"                                 start button not found in FIND_LIMIT_S, or an error
-- The start button's path comes from the HAR bench's own dump of a real battle (HAR tools/data/bench_battle_ids.txt:
-- "battle_start finish_deployment>deployment_end_sp>button_battle_start", run m1 2026-12-02); each segment is the
-- first visible component with that id below the previous one (HAR campaign_battle.lua find_path).
-- INERT unless the control file flyer_bench_cmd.txt exists. / 战斗一半：只看不动，开打后满 60 秒写 battle_done。

local CMD_FILE = "flyer_bench_cmd.txt"
local STATUS_FILE = "flyer_bench_status.txt"
local START_PATH = { "finish_deployment", "deployment_end_sp", "button_battle_start" }
local TICK_MS = 2000
local START_AFTER_S = 10
local FIND_LIMIT_S = 60
local RUN_S = 60

local function present(path)
    local f = io.open(path, "r")
    if f then f:close() return true end
    return false
end

if not (core and core:is_battle() and bm and present(CMD_FILE)) then return end

local function status(line)
    local f = io.open(STATUS_FILE, "a")
    if f then
        local stamp = "?"
        pcall(function() stamp = os.date("%H:%M:%S") end)
        f:write(stamp .. " " .. line .. "\n")
        f:close()
    end
end

local function find_visible(uic, id, depth)
    if depth > 14 then return nil end
    for i = 0, uic:ChildCount() - 1 do
        local child = UIComponent(uic:Find(i))
        if child:Visible(true) then
            if child:Id() == id then return child end
            local deeper = find_visible(child, id, depth + 1)
            if deeper then return deeper end
        end
    end
    return nil
end

local function find_path(parts)
    local at = core:get_ui_root()
    for _, id in ipairs(parts) do
        at = find_visible(at, id, 0)
        if not at then return nil end
    end
    return at
end

local function mrp_children()
    local ids = {}
    local root = core:get_ui_root()
    for i = 0, root:ChildCount() - 1 do
        local id = UIComponent(root:Find(i)):Id() or ""
        if (string.find_lua or string.find)(id, "^mrp_") then ids[#ids + 1] = id end
    end
    table.sort(ids)
    return #ids > 0 and table.concat(ids, ",") or "none"
end

local from_campaign, mp = "?", "?"
pcall(function() from_campaign = tostring(bm:is_from_campaign() and true or false) end)
pcall(function() mp = tostring(bm:is_multiplayer() and true or false) end)
status("battle_loaded from_campaign=" .. from_campaign .. " mp=" .. mp)

local ticks, phase_seen, dialogs_seen, clicked, deployed_tick, finished = 0, nil, nil, false, nil, false
local function stop() finished = true; bm:remove_real_callback("flyer_bench_battle_tick") end

local function tick()
    if finished then return end
    ticks = ticks + 1
    local phase = tostring(bm:get_current_phase_name())
    if phase ~= phase_seen then
        phase_seen = phase
        status("battle phase " .. phase)
    end
    local ok, cell = pcall(mrp_children)
    cell = ok and cell or ("read failed: " .. tostring(cell))
    if cell ~= dialogs_seen then
        dialogs_seen = cell
        status("battle_mrp_dialogs " .. cell)
    end
    if phase == "Deployed" then
        deployed_tick = deployed_tick or ticks
        if (ticks - deployed_tick) * TICK_MS >= RUN_S * 1000 then
            stop()
            status("battle_mrp_dialogs_final " .. cell)
            status("battle_done")
        end
        return
    end
    if clicked or ticks * TICK_MS < START_AFTER_S * 1000 then return end
    local button = find_path(START_PATH)
    if button then
        clicked = true
        status("battle click start")
        button:SimulateLClick()
    elseif ticks * TICK_MS >= (START_AFTER_S + FIND_LIMIT_S) * 1000 then
        stop()
        status("bench_fail battle_start_not_found")
    end
end

bm:repeat_real_callback(function()
    local ok, err = pcall(tick)
    if not ok then
        stop()
        status("bench_fail battle_tick: " .. tostring(err))
    end
end, TICK_MS, "flyer_bench_battle_tick")
