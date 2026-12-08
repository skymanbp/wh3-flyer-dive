-- [PATCH-906 2026-12-08, report S9] lane-only probe, never shipped: did each flyer's order reach its unit, stay, and run?
-- Per unit of alliance 1 (the flyers), every 100 ms from the Deployed phase for 20 s (the charge orders come 3 s after
-- Deployed; 10 s after them is covered): the unit's order-queue count (unit +0x2f88, u32: the count the script's
-- is_idle reads; take-off anchor pin_layout_queue, found on 9.0.6.0 by every take-off install), and the script API's
-- is_moving / is_currently_flying. A line only when a unit's tuple changes. Memory read-only, no cave.
-- Not recorded (would need a cave, left out on purpose): calls of the clear-all-orders function 0x143025d14 per unit,
-- and whether a unit is under script control (no battle_unit query exists for it).
-- Writes flyer_orders906.txt next to Warhammer3.exe:
--   BATTLE <stamp> / UNIT <uid> <alliance> <unit key> / O <ms> <uid> <queue> <moving> <flying> / END | FAIL <why>
local LOG_FILE = "flyer_orders906.txt"
local U_QUEUE = 0x2f88
local TICK_MS, RUN_MS = 100, 20000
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
local units, t0 = {}, 0
local function sample()
    local ms = bm:time_elapsed_ms()
    for _, u in ipairs(units) do
        local q = mr.read_int32(u.obj, U_QUEUE)
        local moving, flying = "?", "?"
        pcall(function() moving = tostring(u.unit:is_moving()) end)
        pcall(function() flying = tostring(u.unit:is_currently_flying()) end)
        local cell = fmt("%d %s %s", q, moving, flying)
        if cell ~= u.last then
            u.last = cell
            emit(fmt("O %d %s %s", ms, tostring(u.uid), cell))
        end
    end
    if ms - t0 >= RUN_MS then
        bm:remove_callback("flyer_orders906")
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
        local list = armies:item(j):units()
        for k = 1, list:count() do
            local unit = list:item(k)
            local obj = mr.read_pointer(mr.ud_topointer(unit), 8)
            units[#units + 1] = { uid = unit:unique_ui_id(), obj = obj, unit = unit }
            emit(fmt("UNIT %s 1 %s", tostring(unit:unique_ui_id()), unit:type()))
        end
    end
    if #units == 0 then emit("FAIL no unit in alliance 1") end
    t0 = bm:time_elapsed_ms()
    flush()
    bm:repeat_callback(function()
        local ok, err = pcall(sample)
        if not ok then emit("FAIL sample " .. tostring(err)); flush() end
    end, TICK_MS, "flyer_orders906")
end
if bm and type(bm.register_phase_change_callback) == "function" then
    bm:register_phase_change_callback("Deployed", function()
        local ok, err = pcall(start)
        if not ok then emit("FAIL start " .. tostring(err)); flush() end
    end)
end
