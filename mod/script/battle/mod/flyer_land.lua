-- flyer_land.lua — battle entry for the bobbing fix (lib/land.lua)
-- 落地修正的战斗入口
--
-- [PATCH-906 2026-12-08, D75 split proposal] Made from battle/mod/flyer_takeoff.lua: the same start rules
-- (lib/cave_common.lua start_battle: single player and battles outside a campaign install and start; a
-- multiplayer campaign battle follows the campaign's agreement), one BATTLE line, NOW lines every 10 s when the
-- counter changed, one END line at Complete. Lines go to flyer_land.txt next to Warhammer3.exe.
--
-- Chunk scope on purpose: the battle loader loads mod files but never executes a function named after the file.

local LOG_FILE = "flyer_land.txt"

local function log(text)
    if type(ModLog) == "function" then pcall(ModLog, text) end
    if type(out) == "function" then pcall(out, text) end
end

-- record(line): timestamped append to LOG_FILE; one home in lib/cave_common
-- (TEST-REPAIR-1113). Loaded first, before bm / memreader_plus are checked,
-- because it has no dependency; if even it fails, the failure goes to the
-- game log instead. / 记录行函数共用一处；它无依赖，故最先载入。
local common_ok, common = pcall(require, "script/campaign/flyer_dive/lib/cave_common")
local record
if common_ok and type(common) == "table" then
    record = common.recorder(LOG_FILE)
else
    log("[" .. LOG_FILE .. "] ERROR: lib/cave_common did not load: " .. tostring(common))
    record = function() end
end

if not bm then
    record("FAIL bm unavailable at chunk scope")
    return
end

if not _G.memreader_plus then
    local chunk = loadfile("/script/_lib/mod/memreader_plus")
    if chunk then
        if core and type(core.get_env) == "function" then setfenv(chunk, core:get_env()) end
        pcall(chunk)
    end
end

local loaded, land = pcall(require, "script/campaign/flyer_dive/lib/land")
if not loaded or type(land) ~= "table" then
    log("[flyer_land] ERROR: module failed to load: " .. tostring(land))
    record("FAIL module did not load: " .. tostring(land))
    return
end

local mp, from_campaign = false, false
pcall(function() mp = bm:is_multiplayer() and true or false end)
pcall(function() from_campaign = bm:is_from_campaign() and true or false end)

-- The buffer when the rule runs in this battle, else nil.
local buffer, how = nil, nil
local ok, problem = pcall(function()
    buffer, how = common.start_battle(land, log, mp, from_campaign)  -- one home: lib/cave_common
    if buffer then land.arm(buffer) end
end)
if not ok then
    pcall(land.pass_through, buffer)
    buffer, how = nil, "off (error: " .. tostring(problem) .. ")"
end
record(("BATTLE mp=%s campaign=%s %s"):format(tostring(mp), tostring(from_campaign), tostring(how)))

local function counts(c) return ("landings kept %d"):format(c.committed) end

-- Every 10 s, a NOW line when the counter changed (as the take-off and dive entries): a run that ends before the
-- Complete phase still carries it. / 每 10 秒计数有变才记一行。
local NOW_NAME, NOW_MS = "flyer_land_now", 10000
if buffer then
    local last = nil
    pcall(function()
        bm:repeat_callback(function()
            local ok, c = pcall(land.counters, buffer)
            if not ok then
                pcall(function() bm:remove_callback(NOW_NAME) end)
                return
            end
            local line = counts(c)
            if line ~= last then
                last = line
                record("NOW " .. line)
            end
        end, NOW_MS, NOW_NAME)
    end)
end

bm:register_phase_change_callback("Complete", function()
    if not buffer then return end
    pcall(function() bm:remove_callback(NOW_NAME) end)
    pcall(function()
        local c = land.counters(buffer)
        land.pass_through(buffer)
        record("END " .. counts(c))
    end)
end)
