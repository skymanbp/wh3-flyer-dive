-- campaign_check_bench.lua -- campaign check, campaign side (test pack only: script/campaign/mod/flyer_bench.lua).
-- [PATCH-906 2026-12-08, report S12] One launch: a new campaign loads with the flyer mod's campaign entries
-- (campaign/mod/flyer_takeoff.lua, flyer_dive.lua) and memreader Plus's agreement, then ONE battle started from that
-- campaign is fought (not autoresolved) far enough to show the battle entries on. This half:
--   * "first_tick" when the campaign's first tick runs;
--   * every 5 s of real time for WATCH_S, the ids of every child of the UI root whose id starts with "mrp_" (memreader
--     Plus shows its agreement notice as a dialog named "mrp_<owner>_message", agree.lua show_dialog / schedule_popup),
--     one line per change, so the ABSENCE of the "off for everyone" notice is a recorded observation, not a silence;
--     then "mrp_dialogs_final <ids|none>" and "watch_done";
--   * the scene: a new army of the player's (a general, SCENE.ours: one flying unit and one foot unit) beside the
--     faction leader and a small greenskin army beside it; the new army attacks with the ordinary order cm:attack,
--     repeated every 5 s with its action points given back until the PendingBattle is its own (the order and the
--     repeat are the HAR bench's field mode, campaign_fight.lua battle_at_place, HAR 3fa6a7e); the pre-battle panel's
--     fight button popup_pre_battle > button_attack is clicked once (campaign_fight.lua MANUAL_IDS / PANELS). Lines:
--     "scene ours cqi=<n> units=<n>", "scene enemy cqi=<n>", "scene pending_battle", "scene click button_attack".
-- Nothing ends, resumes or kills anything: the battle half (campaign_check_battle.lua) watches the battle and the
-- driver (campaign_check.py) closes the game. SCENE_LIMIT_S without the click = "bench_fail scene_timeout".
-- INERT unless the control file flyer_bench_cmd.txt exists in the game directory (campaign_check.py writes it for one
-- run and removes it). Every status line is opened, appended and closed; every step runs under pcall.
-- / 战役检查（只进测试包）：先看 90 秒协商弹窗，再由自建的一支军队对旁边的绿皮军队手动开战，点「进攻」进战斗。

local CMD_FILE = "flyer_bench_cmd.txt"
local STATUS_FILE = "flyer_bench_status.txt"
local WATCH_S = 90
local SCENE_LIMIT_S = 180
-- keys checked against the game's data by tests/test_campaign_check.py (main_units / factions of the Assembly Kit);
-- the flying unit is Bretonnia's Pegasus Knights, made in the Empire's army by create_force (any main_units key)
local SCENE = {
    player = "wh_main_emp_empire",
    enemy = "wh_main_grn_greenskins",
    ours = "wh_main_brt_cav_pegasus_knights,wh_main_emp_inf_swordsmen",
    enemy_units = "wh_main_grn_inf_orc_boyz,wh_main_grn_inf_orc_boyz",
}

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

local function guarded(name, fn)
    return function(...)
        local ok, err = pcall(fn, ...)
        if not ok then status("bench_fail " .. name .. ": " .. tostring(err)) end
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

-- the first visible component with this id under uic (depth-limited walk; campaign_fight.lua find_visible)
local function find_visible(uic, id, depth)
    if depth > 12 then return nil end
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

local function spawn_point(leader, distance)
    local x, y = cm:find_valid_spawn_location_for_character_from_character(
        SCENE.player, cm:char_lookup_str(leader), true, distance)
    if not x or x < 0 then error("no spawn location " .. tostring(distance) .. " from the leader") end
    return x, y
end

local function scene()
    local player = cm:get_faction(SCENE.player)
    if not player then error("no faction " .. SCENE.player) end
    local leader = player:faction_leader()
    local region = leader:region():name()
    cm:force_declare_war(SCENE.enemy, SCENE.player, false, false, true)
    local attacker, clicked, done = nil, false, false
    local function stop()
        done = true
        cm:remove_real_callback("flyer_bench_order")
        cm:remove_real_callback("flyer_bench_click")
        cm:remove_real_callback("flyer_bench_limit")
    end
    core:add_listener("flyer_bench_pending", "PendingBattle", true, guarded("pending", function(context)
        local pb = context:pending_battle()
        if attacker == nil or not pb:has_attacker() or pb:attacker():command_queue_index() ~= attacker then return end
        core:remove_listener("flyer_bench_pending")
        cm:remove_real_callback("flyer_bench_order")
        status("scene pending_battle")
    end), true)
    cm:repeat_real_callback(guarded("click", function()
        if clicked then return end
        local panel = find_visible(core:get_ui_root(), "popup_pre_battle", 0)
        local button = panel and find_visible(panel, "button_attack", 0)
        if not button then return end
        clicked = true
        status("scene click button_attack")
        stop()
        button:SimulateLClick()
    end), 1000, "flyer_bench_click")
    cm:real_callback(guarded("limit", function()
        if not done then stop(); status("bench_fail scene_timeout") end
    end), SCENE_LIMIT_S * 1000, "flyer_bench_limit")
    local x, y = spawn_point(leader, 2)
    cm:create_force(SCENE.player, SCENE.ours, region, x, y, true, guarded("ours", function(cqi)
        local ours = cm:get_character_by_cqi(cqi)
        attacker = ours:command_queue_index()
        status(string.format("scene ours cqi=%d units=%d x=%d y=%d", attacker,
            ours:military_force():unit_list():num_items(), ours:logical_position_x(), ours:logical_position_y()))
        local ex, ey = spawn_point(ours, 2)
        cm:create_force(SCENE.enemy, SCENE.enemy_units, region, ex, ey, true, guarded("enemy", function(enemy_cqi)
            status(string.format("scene enemy cqi=%d x=%d y=%d", enemy_cqi, ex, ey))
            local orders = 0
            cm:repeat_real_callback(guarded("order", function()
                if done then return end
                local lookup = cm:char_lookup_str(cm:get_character_by_cqi(attacker))
                local enemy_now = cm:get_character_by_cqi(enemy_cqi)
                if not enemy_now then stop(); return status("bench_fail scene_enemy_gone") end
                orders = orders + 1
                status("scene attack_order " .. orders)
                cm:zero_action_points(cm:char_lookup_str(enemy_now))
                cm:enable_movement_for_character(lookup)
                cm:replenish_action_points(lookup)
                cm:attack(lookup, cm:char_lookup_str(enemy_now), false, true)
            end), 5000, "flyer_bench_order")
        end))
    end))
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
        status("watch_done")
        guarded("scene", scene)()
    end
end

local function start()
    if started then return end
    started = true
    local turn, faction = "?", "?"
    pcall(function() turn = tostring(cm:model():turn_number()) end)
    pcall(function() faction = tostring(cm:get_local_faction_name(true)) end)   -- context only; a failed read stays "?"
    status("first_tick turn=" .. turn .. " faction=" .. faction)
    -- advice off with the game's own call, so no advice intervention locks the UI (HAR campaign_bench.lua HEAL-1202 q4)
    status("advice_off ok=" .. tostring(pcall(function() cm:set_advice_enabled(false) end)))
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
