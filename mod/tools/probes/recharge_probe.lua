-- recharge_probe (never shipped; D72, players' reports 2026-11-25 / 2026-11-28: a flyer that has landed once
-- stutters and cannot approach when it is sent in again). Memory read-only.
-- Every 100 ms for RUN_MS after Deployed, for every unit of alliance 1 that has entities (unit +0x184 count /
-- +0x188 array, as pos3_probe.lua), per living entity:
--   x (+0x88) : z (+0x90) : scalar speed (+0x1c8) : move state (+0x26c) : layer (+0x104, 0 = on the ground) :
--   flight movement (+0x710, 0 = a ground mover) : engage state (+0x324)
-- offsets as tools/pipelines/dive_cave_asm.py (POS_OFF, SPEED_OFF, STATE_OFF, LAYER_OFF, FLYMODE_OFF, MELEE_OFF).
-- When the dive caves are in the game (lib/dive.lua find(); a vanilla run has none: line "SLIDE none"), three
-- more fields per entity, read from the caves' slide table (layout of data/dive_site.lua: slide_slots x 16 bytes
-- at slide_at -- the model's pointer with its marks in the low two bits, then F32 x, z of its first hold; the
-- slot's lowest speed at slide_v_at):
--   : entry (- none, H held, R released, O over, X released and over) : the slot's lowest speed :
--   metres from the entry's first-hold point (0 without an entry)
-- and one line per sample with the table's totals and the caves' counters:
--   S <ms> held=<n> released=<n> over=<n> over_released=<n> tomb=<n> ended=<n> capped=<n> glided=<n> sped=<n>
-- Writes flyer_recharge_probe.txt next to Warhammer3.exe:
--   BATTLE <stamp> / SLIDE <on, magic | none, why> / UNIT <uid> <unit key> n=<entities> /
--   P <ms> <uid> <cell> <cell> ... / S ... / END | FAIL <why>
-- Report: tools/probes/recharge_report.py.
local LOG_FILE = "flyer_recharge_probe.txt"
local U_ENT_N, U_ENT = 0x184, 0x188
local E_POS, E_SPEED, E_STATE, E_LAYER, E_FLYMODE, E_MELEE = 0x88, 0x1c8, 0x26c, 0x104, 0x710, 0x324
local TICK_MS, RUN_MS = 100, 130000
local MARKS = { [0] = "H", [1] = "R", [2] = "O", [3] = "X" }
local ZERO8 = string.rep("\0", 8)
local fmt = string.format
local function ssub(s, i, j) return (string.sub_lua or string.sub)(s, i, j) end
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
local dive_ok, dive = pcall(require, "script/campaign/flyer_dive/lib/dive")
local flyers, t0 = {}, 0
local buf, lay, slide_said, slide_tries, slide_off = nil, nil, false, 0, false

-- an error in the slide columns ends them (one line), never the movement record
local function slide_error(where, err)
    emit("SLIDE error " .. where .. ": " .. tostring(err))
    buf, slide_off = nil, true
end

-- the caves' buffer, looked for again on each sample of the first seconds (the mod arms it on its own callback)
local function find_buffer()
    if buf or slide_off then return end
    slide_tries = slide_tries + 1
    local said = tostring(dive)             -- require's error lists every path it tried: its first line only
    local nl = (string.find_lua or string.find)(said, "\n")
    local why = "lib/dive.lua not in this game (" .. (nl and ssub(said, 1, nl - 1) or said) .. ")"
    if dive_ok and type(dive) == "table" and type(dive.find) == "function" then
        local ok, b = pcall(dive.find)
        local l = ok and b and dive.layout()
        if l and l.slide_at and l.slide_slots and l.slide_v_at then
            buf, lay = b, l
            emit(fmt("SLIDE on %s slots=%d", tostring(l.magic), l.slide_slots))
            slide_said = true
            return
        end
        why = "no caves found (" .. tostring(b) .. ")"
    end
    if not slide_said and slide_tries >= 30 then
        emit("SLIDE none " .. why)
        slide_said = true
    end
end

local function u32(off)
    local a, b, c, d = mr.read(buf, off, 4):byte(1, 4)
    return a + b * 256 + c * 65536 + d * 16777216
end

-- {the key's 8 bytes without its marks = {marks, slot}}, totals by marks, tombstones
local function slide_map()
    local map, totals, tomb = {}, { [0] = 0, [1] = 0, [2] = 0, [3] = 0 }, 0
    local blob = mr.read(buf, lay.slide_at, lay.slide_slots * 16)
    for i = 0, lay.slide_slots - 1 do
        local k = ssub(blob, i * 16 + 1, i * 16 + 8)
        if k ~= ZERO8 then
            local b0 = k:byte(1)
            local marks = b0 % 4
            local base = string.char(b0 - marks) .. ssub(k, 2, 8)
            if base == ZERO8 then
                tomb = tomb + 1
            else
                map[base] = { marks, i }
                totals[marks] = totals[marks] + 1
            end
        end
    end
    return map, totals, tomb
end

local function sample()
    local ms = bm:time_elapsed_ms()
    find_buffer()
    local map, totals, tomb
    if buf then
        local ok, a, b, c = pcall(slide_map)
        if ok then map, totals, tomb = a, b, c else slide_error("table", a) end
    end
    for _, f in ipairs(flyers) do
        local n = mr.read_int32(f.obj, U_ENT_N)
        if n > 0 and n <= 256 then
            local data = mr.read_pointer(f.obj, U_ENT)
            local cells = {}
            for i = 0, n - 1 do
                local e = mr.read_pointer(data, i * 8)
                if not mr.is_null(e) then
                    local x, z = mr.read_float(e, E_POS), mr.read_float(e, E_POS + 8)
                    local cell = fmt("%.1f:%.1f:%.1f:%d:%d:%d:%d", x, z, mr.read_float(e, E_SPEED),
                        mr.read_int32(e, E_STATE), mr.read_int32(e, E_LAYER), mr.read_int32(e, E_FLYMODE),
                        mr.read_int32(e, E_MELEE))
                    if map then
                        local ok, more = pcall(function()
                            local hit = map[mr.read(data, i * 8, 8)]
                            if not hit then return ":-:0.0:0.0" end
                            local at = lay.slide_at + hit[2] * 16
                            local dx, dz = x - mr.read_float(buf, at + 8), z - mr.read_float(buf, at + 12)
                            return fmt(":%s:%.1f:%.1f", MARKS[hit[1]],
                                mr.read_float(buf, lay.slide_v_at + hit[2] * 4), math.sqrt(dx * dx + dz * dz))
                        end)
                        if ok then
                            cell = cell .. more
                        else
                            slide_error("entity", more)
                            map = nil
                        end
                    end
                    cells[#cells + 1] = cell
                end
            end
            emit(fmt("P %d %s %s", ms, tostring(f.uid), table.concat(cells, " ")))
        end
    end
    if buf and map then
        local ok, err = pcall(function()
            emit(fmt("S %d held=%d released=%d over=%d over_released=%d tomb=%d ended=%d capped=%d glided=%d sped=%d",
                ms, totals[0], totals[1], totals[2], totals[3], tomb, lay.ended_at and u32(lay.ended_at) or -1,
                lay.capped_at and u32(lay.capped_at) or -1, lay.glided_at and u32(lay.glided_at) or -1,
                lay.sped_at and u32(lay.sped_at) or -1))
        end)
        if not ok then slide_error("counters", err) end
    end
    if ms - t0 >= RUN_MS then
        bm:remove_callback("flyer_recharge_probe")
        if not slide_said then emit("SLIDE none (the run ended before the caves were looked for 30 times)") end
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
    if #flyers == 0 then emit("FAIL no unit with entities in alliance 1") end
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
