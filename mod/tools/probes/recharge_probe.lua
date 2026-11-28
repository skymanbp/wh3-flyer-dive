-- recharge_probe (never shipped; D72, players' reports 2026-11-25 / 2026-11-28: a flyer that has landed once
-- stutters and cannot approach when it is sent in again). Memory read-only.
-- Every 100 ms for RUN_MS after Deployed, for every unit of alliance 1 that has flight entities (unit +0x184 count /
-- +0x188 array, as pos3_probe.lua), per living flight entity:
--   x (+0x88) : z (+0x90) : scalar speed (+0x1c8) : move state (+0x26c) : layer (+0x104, 0 = on the ground) :
--   flight movement (+0x710, 0 = a ground mover) : engage state (+0x324)
-- offsets as tools/pipelines/dive_cave_asm.py (POS_OFF, SPEED_OFF, STATE_OFF, LAYER_OFF, FLYMODE_OFF, MELEE_OFF).
-- Writes flyer_recharge_probe.txt next to Warhammer3.exe:
--   BATTLE <stamp> / UNIT <uid> <unit key> n=<entities> / P <ms> <uid> <cell> <cell> ... / END | FAIL <why>
-- Report: tools/probes/recharge_report.py.
local LOG_FILE = "flyer_recharge_probe.txt"
local U_ENT_N, U_ENT = 0x184, 0x188
local E_POS, E_SPEED, E_STATE, E_LAYER, E_FLYMODE, E_MELEE = 0x88, 0x1c8, 0x26c, 0x104, 0x710, 0x324
local TICK_MS, RUN_MS = 100, 130000
local fmt = string.format
local lines = {}
local function emit(s) lines[#lines + 1] = s end
local function flush()
    if #lines == 0 then return end
    local f = io.open(LOG_FILE, "a")
    if f then f:write(table.concat(lines, "\n") .. "\n"); f:close() end
    lines = {}
end
local mr = _G.memreader_plus
if not mr then
    local chunk = loadfile("/script/_lib/mod/memreader_plus")
    if chunk then pcall(chunk) end
    mr = _G.memreader_plus
end
local flyers, t0 = {}, 0
local function sample()
    local ms = bm:time_elapsed_ms()
    for _, f in ipairs(flyers) do
        local n = mr.read_int32(f.obj, U_ENT_N)
        if n > 0 and n <= 256 then
            local data = mr.read_pointer(f.obj, U_ENT)
            local cells = {}
            for i = 0, n - 1 do
                local e = mr.read_pointer(data, i * 8)
                if not mr.is_null(e) then
                    cells[#cells + 1] = fmt("%.1f:%.1f:%.1f:%d:%d:%d:%d", mr.read_float(e, E_POS),
                        mr.read_float(e, E_POS + 8), mr.read_float(e, E_SPEED), mr.read_int32(e, E_STATE),
                        mr.read_int32(e, E_LAYER), mr.read_int32(e, E_FLYMODE), mr.read_int32(e, E_MELEE))
                end
            end
            emit(fmt("P %d %s %s", ms, tostring(f.uid), table.concat(cells, " ")))
        end
    end
    if ms - t0 >= RUN_MS then
        bm:remove_callback("flyer_recharge_probe")
        emit("END")
    end
    flush()
end
local function start()
    if not mr then emit("FAIL memreader_plus not loaded"); flush(); return end
    local stamp = "?"
    pcall(function() stamp = os.date("%Y-%m-%d %H:%M:%S") end)
    emit("BATTLE " .. stamp)
    local alliances = bm:alliances()
    local armies = alliances:item(1):armies()
    for j = 1, armies:count() do
        local units = armies:item(j):units()
        for k = 1, units:count() do
            local unit = units:item(k)
            local obj = mr.read_pointer(mr.ud_topointer(unit), 8)
            local n = mr.read_int32(obj, U_ENT_N)
            if n > 0 and n <= 256 then
                flyers[#flyers + 1] = { uid = unit:unique_ui_id(), obj = obj }
                emit(fmt("UNIT %s %s n=%d", tostring(unit:unique_ui_id()), unit:type(), n))
            end
        end
    end
    if #flyers == 0 then emit("FAIL no unit with flight entities in alliance 1") end
    t0 = bm:time_elapsed_ms()
    flush()
    bm:repeat_callback(function()
        local ok, err = pcall(sample)
        if not ok then emit("FAIL sample " .. tostring(err)); flush() end
    end, TICK_MS, "flyer_recharge_probe")
end
if bm and type(bm.register_phase_change_callback) == "function" then
    bm:register_phase_change_callback("Deployed", function()
        local ok, err = pcall(start)
        if not ok then emit("FAIL start " .. tostring(err)); flush() end
    end)
end
