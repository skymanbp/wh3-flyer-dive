"""Write lib/land.lua from lib/dive.lua: the same search / install / find (the shared cave path), the land site table,
and arm / counters / no brace words for the one cave. Run once; the result is reviewed and committed."""
src = open('wt/mod/script/campaign/flyer_dive/lib/dive.lua', encoding='utf-8').read().replace('\r\n', '\n')
head_end = src.index('local M = {}')
body = src[head_end:]
body = body.replace('"[flyer_dive] "', '"[flyer_land] "')
body = body.replace('"script/campaign/flyer_dive/data/dive_site"', '"script/campaign/flyer_dive/data/land_site"')
# arm .. set_brace: replaced by the one-cave arm
a = body.index('-- Start the dive for a battle: counters cleared, then the mode last.')
b = body.index('-- Mode 0: every call passes through (vanilla).')
body = body[:a] + '''-- Start for a battle: the counter cleared, then the mode last. / 清零计数后开启。
function M.arm(buf)
    local l = site.layout
    put_u32(buf, l.mode_at, 0)
    put_u32(buf, l.committed_at, 0)
    put_u32(buf, l.mode_at, 1)
end

''' + body[b:]
a = body.index('-- {mode, skipped, throughs')
b = body.index('-- Off for this session')
body = body[:a] + '''-- {mode, committed}: landings kept (a follower near its landing height answered "no re-plan").
function M.counters(buf)
    local l = site.layout
    return { mode = u32(buf, l.mode_at), committed = u32(buf, l.committed_at) }
end

''' + body[b:]
# install: no skip speed in this buffer
body = body.replace('''            -- F32 bits generated from the cave source (game Lua numbers are float32)
            put_u32(have, layout.skip_speed_at, site.skip_speed_bits)
''', '')
body = body.replace('''            -- [AIR-DIVE-BRACE-W1 round 3] the slide table is claimed with lock cmpxchg16b: 16-byte aligned
            if sub(mr.tostring(have), -1) ~= "0" then return nil, "buffer not 16-byte aligned" end
''', '')
assert 'skip_speed' not in body and 'brace' not in body.lower().replace('braces', ''), [l for l in body.splitlines() if 'brace' in l.lower() or 'skip_speed' in l]
head = '''-- land.lua — the bobbing fix: the follower models of a multi-model flyer near their landing height land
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

'''
open('wt/mod/script/campaign/flyer_dive/lib/land.lua', 'w', encoding='utf-8', newline='\n').write(head + body)
print("ok")
