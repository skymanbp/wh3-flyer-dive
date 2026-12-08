-- flyer_land.lua — campaign entry for the bobbing fix: the multiplayer agreement (memreader Plus)
-- 落地修正的战役入口：联机协商
--
-- [PATCH-906 2026-12-08, D75 split proposal] Made from campaign/mod/flyer_takeoff.lua: the same agreement step,
-- for the feature "land" of owner "flyer_land" (lib/land.lua, data/land_site.lua).

local function log(text)
    if type(ModLog) == "function" then pcall(ModLog, text) end
    if type(out) == "function" then pcall(out, text) end
end

local loaded, land = pcall(require, "script/campaign/flyer_dive/lib/land")
if not loaded or type(land) ~= "table" then
    log("[flyer_land] ERROR: module failed to load: " .. tostring(land))
    return
end

if not _G.memreader_plus then
    local chunk = loadfile("/script/_lib/mod/memreader_plus")
    if chunk then
        setfenv(chunk, core:get_env())
        pcall(chunk)
    end
end

-- The sites are searched at load; their loader object is the agreement's
-- `sites` (without sites the agreement turns every feature off, agree.lua
-- feature_state). / 位点在加载时查找，作为协商的 sites。
local prepared, prepare_why = land.prepare(log)
if not prepared then log("[flyer_land] sites not ready: " .. tostring(prepare_why)) end
local FEATURE = land.feature() or "land"
-- What an earlier campaign of this game session decided does not carry over:
-- off until this campaign's agreement answers. / 上一个战役的结论不沿用。
land.forbid("waiting for this campaign's agreement", log)
local agreed = false

local function apply_on()
    local buffer, why = land.install(log)
    if not buffer then return why or "not installed" end
    land.set_allowed(buffer, true)
    log("[flyer_land] allowed for this campaign's battles")
    return nil
end

local function agree()
    if agreed then return end
    agreed = true
    if not prepared then
        land.forbid("sites not ready: " .. tostring(prepare_why), log)
        return
    end
    local agree_fn = _G.memreader_plus_agree
    if type(agree_fn) ~= "function" then
        -- Without the agreement step a multiplayer game cannot be kept in step:
        -- apply only in single player. / 无协商步骤时只在单机生效。
        if cm:is_multiplayer() then
            land.forbid("memreader_plus agreement step missing (update memreader_plus)", log)
        else
            local why = apply_on()
            if why then land.forbid(why, log) end
        end
        return
    end
    local ok, done, problem = pcall(agree_fn, land.owner(), {
        features = { [FEATURE] = "same" },
        sites = land.sites(),
        format = land.format(),
        title = "Flyer Dive: landing of multi-model flyers",
        apply = function(_, on, why)
            if not on[FEATURE] then
                land.forbid(("%s off: %s"):format(FEATURE, tostring(why and why[FEATURE])), log)
                return { [FEATURE] = "off" }
            end
            local problem_here = apply_on()
            if problem_here then
                land.forbid(problem_here, log)
                return { [FEATURE] = problem_here }
            end
            return nil
        end,
    })
    if not ok or not done then
        land.forbid("agreement did not start: " .. tostring(ok and problem or done), log)
    end
end

-- First tick, with the first FactionTurnStart as a fallback (project memory:
-- first tick is not always reliable). / 首帧，另以首个回合开始兜底。
cm:add_first_tick_callback(function() agree() end)
core:add_listener("flyer_land_first_turn", "FactionTurnStart", function() return not agreed end,
    function() agree() end, false)
