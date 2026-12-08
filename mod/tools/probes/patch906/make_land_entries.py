"""Write battle/mod/flyer_land.lua and campaign/mod/flyer_land.lua from the take-off entries (same start / agreement
path, the land module, its own log file and counters). Run once; the result is reviewed and committed."""
import re
root = 'wt/mod/script/'
b = open(root + 'battle/mod/flyer_takeoff.lua', encoding='utf-8').read()
start = b.index('local LOG_FILE = "flyer_takeoff.txt"')
end = b.index('-- [PATCH-906 2026-12-08] the counts one line carries')
body = b[start:end]
body = body.replace('local LOG_FILE = "flyer_takeoff.txt"', 'local LOG_FILE = "flyer_land.txt"')
body = body.replace('"script/campaign/flyer_dive/lib/takeoff"', '"script/campaign/flyer_dive/lib/land"')
body = body.replace('[flyer_takeoff]', '[flyer_land]').replace('local loaded, takeoff =', 'local loaded, land =')
body = re.sub(r'\btakeoff\b', 'land', body)
w0 = body.index('local windows = buffer and land.layout()')
body = body[:w0] + 'record(("BATTLE mp=%s campaign=%s %s"):format(tostring(mp), tostring(from_campaign), tostring(how)))\n\n'
tail = '''local function counts(c) return ("landings kept %d"):format(c.committed) end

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
'''
head = '''-- flyer_land.lua — battle entry for the bobbing fix (lib/land.lua)
-- 落地修正的战斗入口
--
-- [PATCH-906 2026-12-08, D75 split proposal] Made from battle/mod/flyer_takeoff.lua: the same start rules
-- (lib/cave_common.lua start_battle: single player and battles outside a campaign install and start; a
-- multiplayer campaign battle follows the campaign's agreement), one BATTLE line, NOW lines every 10 s when the
-- counter changed, one END line at Complete. Lines go to flyer_land.txt next to Warhammer3.exe.
--
-- Chunk scope on purpose: the battle loader loads mod files but never executes a function named after the file.

'''
open(root + 'battle/mod/flyer_land.lua', 'w', encoding='utf-8', newline='\n').write(head + body + tail)

c = open(root + 'campaign/mod/flyer_takeoff.lua', encoding='utf-8').read()
cs = c.index('local function log(text)')
cbody = c[cs:]
cbody = cbody.replace('"script/campaign/flyer_dive/lib/takeoff"', '"script/campaign/flyer_dive/lib/land"')
cbody = cbody.replace('[flyer_takeoff]', '[flyer_land]').replace('"flyer_takeoff_first_turn"', '"flyer_land_first_turn"')
cbody = cbody.replace('title = "Flyer Dive: take-off from melee",', 'title = "Flyer Dive: landing of multi-model flyers",')
cbody = cbody.replace('local FEATURE = takeoff.feature() or "takeoff"', 'local FEATURE = land.feature() or "land"')
cbody = re.sub(r'\btakeoff\b', 'land', cbody)
chead = '''-- flyer_land.lua — campaign entry for the bobbing fix: the multiplayer agreement (memreader Plus)
-- 落地修正的战役入口：联机协商
--
-- [PATCH-906 2026-12-08, D75 split proposal] Made from campaign/mod/flyer_takeoff.lua: the same agreement step,
-- for the feature "land" of owner "flyer_land" (lib/land.lua, data/land_site.lua).

'''
open(root + 'campaign/mod/flyer_land.lua', 'w', encoding='utf-8', newline='\n').write(chead + cbody)
print("ok")
