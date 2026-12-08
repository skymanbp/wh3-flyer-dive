-- land.lua — the bobbing fix: the follower models of a multi-model flyer near their landing height land
-- 落地修正：多兵模飞兽的跟随兵模接近落地高度时落地，不再被重新寻路拉起（经 memreader_plus 装一个代码洞）
--
-- [PATCH-906 2026-12-08, D75 split proposal; the cave since AIR-DIVE-BRACE-W1 round 4] One code cave (source,
-- emulator check and site: tools/pipelines/land_commit_asm.py, reusing dive_cave_asm's dv_commit; the site table
-- data/land_site.lua is generated from it). Made from lib/dive.lua (the same search / install / find over the
-- shared cave path, lib/cave_common.lua) with the dive's slide table, skip speed and brace words left out.
-- The cave stays in the game for the session (memreader Plus never removes a cave), so "off" is mode 0. Buffer
-- +allowed_at holds "allowed", written by the campaign's agreement step and read by its battles.
-- / 洞装上后整个会话都在；"关"＝模式 0。
--
-- Pure module: no core/cm/bm calls (required modules compile in the bare _G).

local M = {}
local cave = require("script/campaign/flyer_dive/lib/cave_common")  -- shared installed() scan (TEST-REPAIR-1113)

local site, sites = nil, nil
local tried, tried_why = false, nil
local state = { status = "not_started", why = nil }
local log = function() end

local function say(text) pcall(log, "[flyer_land] " .. text) end
local function mr_() return _G.memreader_plus end

local function failed(why)
    state.status, state.why = "failed", tostring(why)
    say("ERROR: " .. state.why)
    return nil, state.why
end

-- [PATCH-906 2026-12-08, D77] The full mod (Flying Charge Overhaul, flyer_dive_takeoff.pack) contains this fix as its
-- dive cave dv_commit, on the same engine site. With both mods enabled the full mod acts and this feature stands
-- down before anything is searched or allocated: the full mod is present when its dive site table loads. Returns
-- the reason, or nil. / 完整模组已含此修正（同一位点）：两者都开时本功能在查找位点之前就不装。
local FULL_MOD_SITE = "script/campaign/flyer_dive/data/dive_site"
function M.full_mod_present()
    local ok, t = pcall(require, FULL_MOD_SITE)
    if ok and type(t) == "table" and t.feature == "dive" then
        return "standing down: Flying Charge Overhaul is loaded and already contains this fix"
    end
    return nil
end

local function search()
    local standing_down = M.full_mod_present()
    if standing_down then return nil, standing_down end
    local mr = mr_()
    if not mr then
        return nil, "memreader_plus did not load (" .. tostring(_G.memreader_plus_load_error or "no reason given") .. ")"
    end
    if type(mr.patcher) ~= "function" then return nil, "memreader_plus has no patcher (too old)" end
    if not site then
        local ok, data = pcall(require, "script/campaign/flyer_dive/data/land_site")
        if not ok or type(data) ~= "table" or type(data.entries) ~= "table" or type(data.layout) ~= "table" then
            return nil, "site table did not load: " .. tostring(data)
        end
        site = data
    end
    local h, refused = mr.patcher(site.owner)
    if not h then return nil, "patcher refused: " .. tostring(refused) end
    if type(h.sites) ~= "function" then return nil, "memreader_plus has no site loader (too old)" end
    local ok, found = pcall(function() return h:sites(site.entries, function(t) say(t) end) end)
    if not ok or not found then return nil, "site search failed: " .. tostring(found) end
    for _, entry in ipairs(site.entries) do
        if not found.found(entry.name) then
            return nil, ("%s not usable: %s"):format(entry.name, tostring(found.why(entry.name)))
        end
    end
    return found
end

-- Find the sites (once per Lua state). Returns the site-loader api, or nil and why.
function M.prepare(log_fn)
    if type(log_fn) == "function" then log = log_fn end
    if not tried then
        tried = true
        sites, tried_why = search()
    end
    return sites, tried_why
end

function M.sites() return sites end
function M.owner() return site and site.owner end
function M.feature() return site and site.feature end
function M.format() return site and site.format end
function M.layout() return site and site.layout end

local function put_u32(buf, off, v) mr_().write(buf, off, mr_().uint32(v)) end
local function u32(buf, off)
    local a, b, c, d = mr_().read(buf, off, 4):byte(1, 4)
    return a + b * 256 + c * 65536 + d * 16777216
end

-- The buffer the installed caves share and how many are installed: nil, 0 when
-- none is; nil, -1 when they disagree or the buffer is not ours.
-- (one home: lib/cave_common.lua)
local function installed() return cave.installed(mr_(), site, sites) end

-- Install the caves, or find the ones an earlier battle / the campaign of this
-- session installed. Returns the buffer (a new one is off), or nil and why.
-- Never throws. / 装洞或找到本会话已装的洞；返回缓冲区。
function M.install(log_fn)
    if type(log_fn) == "function" then log = log_fn end
    local standing_down = M.full_mod_present()           -- [D77] not an error: the full mod does this itself
    if standing_down then
        state.status, state.why = "off", standing_down
        say(standing_down)
        return nil, standing_down
    end
    local api, why = M.prepare()
    if not api then return failed("not installed: " .. tostring(why)) end
    local ok, buf, reason = pcall(function()
        local mr, layout = mr_(), site.layout
        local have, count = installed()
        if count < 0 then return nil, "caves of another layout hold the sites" end
        if have and count == #site.caves then return have end
        if not have then
            have = mr.game_alloc(layout.bytes)
            if not have then return nil, "game_alloc failed" end
            mr.write(have, 0, string.rep("\0", layout.bytes))
            mr.write(have, layout.magic_at, layout.magic)
        end
        local given = {}
        for _, name in ipairs(site.caves) do
            given[name] = { buf = have }
            local off = site.resume_at[name]
            if off then
                local at = api.address(name)
                if not at then return nil, name .. " has no address" end
                given[name].resume = mr.add(at, off)
            end
        end
        -- a table with distances (none for this one cave): the found addresses must be that far apart
        for _, d in ipairs(site.distances or {}) do
            local a, b = api.address(d.from), api.address(d.to)
            if not a or not b then return nil, "no address for " .. tostring(d.from) .. " / " .. tostring(d.to) end
            if mr.tostring(mr.add(a, d.bytes)) ~= mr.tostring(b) then
                return nil, d.to .. " is not " .. tostring(d.bytes) .. " bytes after " .. d.from .. " (game patched?)"
            end
        end
        local done, problem = api.install_feature(site.feature, given)
        if not done then return nil, tostring(problem) end
        local now, placed = installed()
        if not now or placed ~= #site.caves then return nil, "not every cave is in place after the install" end
        say(("installed %d caves (built for %s), buffer %s"):format(placed, tostring(site.build), mr.tostring(now)))
        return now
    end)
    if not ok then return failed("not installed: " .. tostring(buf)) end
    if not buf then return failed("not installed: " .. tostring(reason)) end
    state.status, state.why = "installed", nil
    return buf
end

-- The buffer of caves already in the game, without installing any. Returns
-- buffer, complete; nil when there is none. Never throws.
function M.find(log_fn)
    if type(log_fn) == "function" then log = log_fn end
    if not M.prepare() then return nil, false end
    local ok, buf, count = pcall(installed)
    if not ok or not buf then return nil, false end
    return buf, count == #site.caves
end

-- Start for a battle: the counter cleared, then the mode last. / 清零计数后开启。
function M.arm(buf)
    local l = site.layout
    put_u32(buf, l.mode_at, 0)
    put_u32(buf, l.committed_at, 0)
    put_u32(buf, l.mode_at, 1)
end

-- Mode 0: every call passes through (vanilla). / 回到原版行为。
function M.pass_through(buf)
    if buf then put_u32(buf, site.layout.mode_at, 0) end
end

function M.set_allowed(buf, on) put_u32(buf, site.layout.allowed_at, on and 1 or 0) end
function M.allowed(buf) return mr_().read(buf, site.layout.allowed_at, 4) == "\1\0\0\0" end

-- {mode, committed}: landings kept (a follower near its landing height answered "no re-plan").
function M.counters(buf)
    local l = site.layout
    return { mode = u32(buf, l.mode_at), committed = u32(buf, l.committed_at) }
end

-- Off for this session's later battles too (the agreement said no or has not
-- answered yet). / 关闭并撤销"允许"。
function M.forbid(why, log_fn)
    if type(log_fn) == "function" then log = log_fn end
    local buf = M.find()
    if buf then
        pcall(function()
            M.pass_through(buf)
            M.set_allowed(buf, false)
        end)
    end
    state.status, state.why = "off", tostring(why)
    say("off: " .. tostring(why))
    return true
end

function M.state() return { status = state.status, why = state.why } end

return M
