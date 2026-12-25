-- The Sword Lesson with a chosen rank card, on top of warp.lua: lose every round and the result screen shows it.
--   emu.py DISC.cue --out work/qa/rank --script tools/debug/warp.lua --script tools/debug/rank.lua --var "SCENE='kenjutsu_play'"
--     --var RANK=15 --mash 61 --mash-key cross --frames 6200 --shot-every 60 --sheet
--   RANK: 0 = 8th Kyu .. 7 = 1st Kyu, 8 = 1st Dan .. 14 = 7th Dan, 15 = Full Mastery (picture: MG2.FAR slot 14 + RANK)
-- The minigame's code (MG.FAR entry 2, at 0x80120000) works the rank out up to 0x801236A8, where it caps it at 15:
-- "bnez v0" at 0x801236A0 goes and the cap becomes RANK.
local ffi = require("ffi")
local code = ffi.cast("uint32_t*", PCSX.getMemPtr() + 0x1236A0)
local done = false
L.on_frame(function(n)
  if not done and code[2] == 0x2408000F and code[1] == 0x24040006 then
    code[0], code[2] = 0, 0x24080000 + RANK
    done = true
    L.log("RANK " .. RANK .. " frame " .. n)
  end
end)
