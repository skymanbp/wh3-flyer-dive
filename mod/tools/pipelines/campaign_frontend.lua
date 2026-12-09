-- campaign_frontend.lua -- campaign test bench, frontend side (test pack only:
-- script/_lib/mod/flyer_bench_frontend.lua). Drives the frontend UI into a new
-- campaign from the steps in the control file, so pipelines/campaign_check.py
-- can test in the campaign.
--
-- [PATCH-906 2026-12-08, report S12] Copied from the owner's wh3-hero-as-reinforcement repository
-- (mod/tools/pipelines/campaign_frontend.lua, commit 3fa6a7e, itself a copy of wh3-reto's); only the
-- file names changed (har_bench_* -> flyer_bench_*). / 测试台的前端一半：按控制文件点界面进新战役（只进测试包）。
--
-- Copied from the owner's wh3-reto repository
-- (mod/modules/dev/script/_lib/mod/reto_autotest_frontend.lua, commit 7e009f50d);
-- only the file names, the listener/timer names and this header changed
-- (docs/CREDITS.md). Its notes, kept:
--
-- Loading path: script/_lib/mod/ loads in ALL contexts; guarded to frontend only.
-- INERT unless the control file flyer_bench_cmd.txt exists in the game directory
-- (campaign_test.py writes it for one run and removes it).
-- All timing is tick-counted off the 500 ms driver callback.
--
-- Control file line format (one directive per line, '#' comments):
--   dump [depth]             -- dump the frontend UIC tree (Id, [hidden], label)
--   click a>b>c              -- find_uicomponent(root, "a","b","c") and click it
--   click_id some_id         -- breadth-first search for component Id, click it
--   click_lord faction_key   -- click the lord_button under CcoFrontendFactionLeader<faction_key><digits>
--   wait_screen sp_grand_campaign  -- wait until FrontendScreenTransition fires
--   wait_ms 2000             -- pause the sequence
-- Clicks are SimulateLClick on the component, as CA's autorun.lua drives its frontend.
-- NO start_campaign verb: in the 9.0 client every script call to
-- frontend.start_campaign crashed the game (wh3-reto AUTOSTART-W1, four runs).
-- Lines whose first word is not one of these verbs belong to the campaign side
-- (campaign_bench.lua) and are skipped here.
-- Status is appended to flyer_bench_status.txt (read by campaign_test.py).

local CMD_FILE = "flyer_bench_cmd.txt"
local STATUS_FILE = "flyer_bench_status.txt"

local TICK_MS = 500                  -- driver callback interval
local STEP_TIMEOUT_TICKS = 90        -- 45s at 500ms/tick
local tick_count = 0                 -- monotonic driver tick counter

local function status(line)
    local f = io.open(STATUS_FILE, "a")
    if f then
        -- tick stamp (0.5s resolution) replaces os.clock: deterministic-gate
        -- clean and still orders/paces events for auto_test.py.
        f:write("t" .. tick_count .. " " .. line .. "\n")
        f:close()
    end
end

local FRONTEND_VERBS = {
    dump = true, wait_ms = true, wait_screen = true,
    click = true, click_id = true, click_lord = true,
}

local function read_commands()
    local f = io.open(CMD_FILE, "r")
    if not f then return nil end
    local steps = {}
    local skipped = 0
    for line in f:lines() do
        line = line:gsub("^%s+", ""):gsub("%s+$", "")
        if line ~= "" and (string.sub_lua or string.sub)(line, 1, 1) ~= "#" then
            if FRONTEND_VERBS[line:match("^(%S+)")] then
                steps[#steps + 1] = line
            else
                skipped = skipped + 1
            end
        end
    end
    f:close()
    return steps, skipped
end

-- The intro movie plays before the frontend hands control to scripts; CA's
-- frontend_start.lua reads this flag ("can be set by autotest scripts"). Set at
-- load time, only when a control file is present. / 有控制文件时跳过开场动画。
if core and core:is_frontend() then
    local probe = io.open(CMD_FILE, "r")
    if probe then
        probe:close()
        _G.suppress_intro_movie = true
    end
end

-- Breadth-first search for a component whose Id() equals target.
-- 广度优先按 Id 找组件（校准后备通道）。
local function bfs_find(root, target, max_nodes)
    local queue = { root }
    local seen = 0
    while #queue > 0 and seen < (max_nodes or 4000) do
        local uic = table.remove(queue, 1)
        seen = seen + 1
        if uic:Id() == target then return uic end
        for i = 0, uic:ChildCount() - 1 do
            queue[#queue + 1] = UIComponent(uic:Find(i))
        end
    end
    return nil
end

-- [smoke-coverage-w1 2026-10-23] The frontend lord entry of a faction: Id is
-- "CcoFrontendFactionLeader" .. faction_key .. <digits>. Matching the digits
-- instead of copying them lets a batch pick any faction without a dump per
-- lord; "digits only" keeps wh_main_emp_empire from matching
-- wh_main_emp_empire_separatists. Unverified for factions other than the
-- Empire until a run reaches them: a lord the screen has not built yet is not
-- found, and the step then times out (step_timeout fails the smoke).
-- / 按「前缀 + 纯数字」找派系的前端领主入口；未生成的入口找不到，步骤超时即失败。
local LORD_PREFIX = "CcoFrontendFactionLeader"

local function find_lord(root, faction_key, max_nodes)
    local prefix = LORD_PREFIX .. faction_key
    local sub = string.sub_lua or string.sub
    local queue = { root }
    local seen = 0
    while #queue > 0 and seen < (max_nodes or 8000) do
        local uic = table.remove(queue, 1)
        seen = seen + 1
        local id = uic:Id()
        if sub(id, 1, #prefix) == prefix then
            local rest = sub(id, #prefix + 1)
            if rest ~= "" and not (string.find_lua or string.find)(rest, "%D") then
                return uic
            end
        end
        for i = 0, uic:ChildCount() - 1 do
            queue[#queue + 1] = UIComponent(uic:Find(i))
        end
    end
    return nil
end

-- [batch3 2026-11-07] The lord list only holds the selected race's lords (a
-- dump of the lord screen shows the six Empire leaders and no other), so a
-- faction of another race needs its race picked first. The race buttons are
-- CcoCultureRecord<culture_key>>race_button inside the hidden race popup; the
-- culture key and the faction key share their third segment (dwf, skv, hef,
-- ...), unique across all 25 culture records of that dump.
-- / 领主列表只含当前种族；先按派系键第三段（dwf、skv…）找到同代号的种族按钮。
local CULTURE_PREFIX = "CcoCultureRecord"

local function find_race(root, faction_key)
    local code = faction_key:match("^[^_]+_[^_]+_([^_]+)_")
    if not code then return nil end
    local queue = { root }
    local seen = 0
    while #queue > 0 and seen < 8000 do
        local uic = table.remove(queue, 1)
        seen = seen + 1
        local rest = uic:Id():match("^" .. CULTURE_PREFIX .. "[^_]+_[^_]+_([^_]+)_")
        if rest == code then return uic end
        for i = 0, uic:ChildCount() - 1 do
            queue[#queue + 1] = UIComponent(uic:Find(i))
        end
    end
    return nil
end

-- CA's own autorun.lua makes a button fully opaque before SimulateLClick:
-- "Button clicks require the component to be visible." / 先置不透明再模拟点击。
local function press(uic)
    uic:SetOpacity(255, true)
    uic:SimulateLClick()
end

local function dump_tree(root, depth, max_depth, out_lines)
    if depth > max_depth then return end
    for i = 0, root:ChildCount() - 1 do
        local child = UIComponent(root:Find(i))
        -- The label shows which of several same-Id entries is which (two
        -- campaigns are both `button_campaign_entry`). / 附上文字以区分同名组件。
        local ok, text = pcall(function() return child:GetStateText() end)
        out_lines[#out_lines + 1] = string.rep("  ", depth) .. child:Id()
            .. (child:Visible() and "" or " [hidden]")
            .. ((ok and text and text ~= "") and (" \"" .. text .. "\"") or "")
        dump_tree(child, depth + 1, max_depth, out_lines)
    end
end

local function flyer_bench_frontend_start()
    if not core:is_frontend() then return end
    local steps, skipped = read_commands()
    if not steps then return end   -- no control file -> completely inert

    status("frontend_loaded steps=" .. #steps .. " campaign_side_lines=" .. skipped)

    local screen_seen = {}
    core:add_listener(
        "flyer_bench_screen_watch",
        "FrontendScreenTransition",
        true,
        function(context)
            screen_seen[context.string] = true
            status("screen_transition " .. tostring(context.string))
        end,
        true
    )

    local step_idx = 1

    local step_started_tick = 0
    local wait_until_tick = nil
    local race_stage = 0   -- click_lord: 0 popup closed, 1 popup opened, 2 race pressed

    local tm = core:get_tm()
    tm:repeat_callback(function()
        tick_count = tick_count + 1
        if step_idx > #steps then
            status("frontend_sequence_done")
            tm:remove_callback("flyer_bench_driver")
            return
        end
        local step = steps[step_idx]
        local function advance()
            status("step_ok " .. step)
            step_idx = step_idx + 1
            step_started_tick = tick_count
            wait_until_tick = nil
        end

        if tick_count - step_started_tick > STEP_TIMEOUT_TICKS then
            -- PLAY-1129 (RETO): a step that failed brings the screen's UI tree in the same run
            local lines = {}
            dump_tree(core:get_ui_root(), 0, 6, lines)
            status("dump_begin")
            local f = io.open(STATUS_FILE, "a")
            if f then
                f:write(table.concat(lines, "\n") .. "\n")
                f:close()
            end
            status("dump_end nodes=" .. #lines)
            status("step_timeout " .. step)
            tm:remove_callback("flyer_bench_driver")
            return
        end

        if wait_until_tick then
            if tick_count >= wait_until_tick then advance() end
            return
        end

        local verb, arg = step:match("^(%S+)%s*(.*)$")
        if verb == "dump" then
            local lines = {}
            dump_tree(core:get_ui_root(), 0, tonumber(arg) or 6, lines)  -- `dump N` = depth N
            status("dump_begin")
            local f = io.open(STATUS_FILE, "a")
            if f then
                f:write(table.concat(lines, "\n") .. "\n")
                f:close()
            end
            status("dump_end nodes=" .. #lines)
            advance()
        elseif verb == "wait_ms" then
            local ms = tonumber(arg) or 1000
            wait_until_tick = tick_count + math.ceil(ms / TICK_MS)
        elseif verb == "wait_screen" then
            if screen_seen[arg] then advance() end
        elseif verb == "click" then
            local parts = {}
            for seg in arg:gmatch("[^>]+") do parts[#parts + 1] = seg end
            local uic = find_uicomponent(core:get_ui_root(), unpack(parts))
            if uic then
                press(uic)
                advance()
            end
        elseif verb == "click_id" then
            local uic = bfs_find(core:get_ui_root(), arg)
            if uic then
                press(uic)
                advance()
            end
        elseif verb == "click_lord" then
            local entry = find_lord(core:get_ui_root(), arg)
            local button = entry and find_uicomponent(entry, "lord_button")
            if button then
                status("lord_entry " .. entry:Id())
                press(button)
                race_stage = 0
                advance()
            elseif race_stage == 0 then
                -- open the race popup first: its buttons are hidden until then
                -- / 先打开种族下拉框
                local opener = bfs_find(core:get_ui_root(), "button_select_race")
                if opener then press(opener) end
                race_stage = 1
            elseif race_stage == 1 then
                local race = find_race(core:get_ui_root(), arg)
                local race_button = race and find_uicomponent(race, "race_button")
                if race_button then
                    status("race_entry " .. race:Id())
                    press(race_button)
                end
                race_stage = 2   -- then keep looking for the lord / 之后继续找领主
            end
        else
            status("step_unknown " .. step)
            advance()
        end
    end, TICK_MS, "flyer_bench_driver")
end

if core and core:is_frontend() then
    core:add_ui_created_callback(function()
        local ok, err = pcall(flyer_bench_frontend_start)
        if not ok then status("frontend_error " .. tostring(err)) end
    end)
end
