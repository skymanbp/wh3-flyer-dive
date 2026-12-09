-- campaign_check_bench.lua -- campaign check, campaign side (test pack only: script/campaign/mod/flyer_bench.lua).
-- [PATCH-906 2026-12-08, report S12] Part 1 of the campaign check: a new campaign loads with the flyer mod's campaign
-- entries (campaign/mod/flyer_takeoff.lua, flyer_dive.lua) and memreader Plus's agreement. This file only watches:
--   * "first_tick" when the campaign's first tick runs;
--   * every 5 s of real time for WATCH_S, the ids of every child of the UI root whose id starts with "mrp_" (memreader
--     Plus shows its agreement notice as a dialog named "mrp_<owner>_message", agree.lua show_dialog / schedule_popup),
--     one line per change, so the ABSENCE of the "off for everyone" notice is a recorded observation, not a silence;
--   * "bench_done" after WATCH_S (or "bench_fail <why>").
-- The agreement's own decisions are read by pipelines/campaign_check.py from lua_mod_log.txt (memreader Plus's
-- "<owner> single player: on=… off=…" and the mod's "[flyer_takeoff] allowed for this campaign's battles").
-- INERT unless the control file flyer_bench_cmd.txt exists in the game directory (campaign_check.py writes it for one
-- run and removes it). Every status line is opened, appended and closed. / 战役检查（只进测试包）：只观察、不点任何东西。

local CMD_FILE = "flyer_bench_cmd.txt"
local STATUS_FILE = "flyer_bench_status.txt"
local WATCH_S = 90

local function present(path)
    local f = io.open(path, "r")
    if f then f:close() return true end
    return false
end

if not present(CMD_FILE) then return end

local function status(line)
    local f = io.open(STATUS_FILE, "a")
    if f then
        local stamp = "?"
        pcall(function() stamp = os.date("%H:%M:%S") end)
        f:write(stamp .. " " .. line .. "\n")
        f:close()
    end
end

local function mrp_children()
    local ids = {}
    local root = core:get_ui_root()
    for i = 0, root:ChildCount() - 1 do
        local child = UIComponent(root:Find(i))
        local id = child and child:Id() or ""
        if (string.find_lua or string.find)(id, "^mrp_") then ids[#ids + 1] = id end
    end
    table.sort(ids)
    return table.concat(ids, ",")
end

local started, last, ticks = false, nil, 0
local function watch()
    ticks = ticks + 1
    local ok, ids = pcall(mrp_children)
    local cell = ok and (ids == "" and "none" or ids) or ("read failed: " .. tostring(ids))
    if cell ~= last then
        last = cell
        status("mrp_dialogs " .. cell)
    end
    if ticks * 5 >= WATCH_S then
        cm:remove_real_callback("flyer_bench_watch")
        status("mrp_dialogs_final " .. cell)
        status("bench_done")
    end
end

local function start()
    if started then return end
    started = true
    local turn, faction = "?", "?"
    pcall(function() turn = tostring(cm:model():turn_number()) end)
    pcall(function() faction = tostring(cm:get_local_faction_name(true)) end)   -- context only; a failed read stays "?"
    status("first_tick turn=" .. turn .. " faction=" .. faction)
    cm:repeat_real_callback(function()
        local ok, err = pcall(watch)
        if not ok then
            cm:remove_real_callback("flyer_bench_watch")
            status("bench_fail watch: " .. tostring(err))
        end
    end, 5000, "flyer_bench_watch")
end

cm:add_first_tick_callback(function()
    local ok, err = pcall(start)
    if not ok then status("bench_fail start: " .. tostring(err)) end
end)
