-- Stress fixture on top of warp.lua: fills the bag with the 20 widest item names (66-76 px).
-- Usage: emu.py DISC.cue --out DIR --script tools/debug/warp.lua --script tools/debug/stress.lua --var "SCENE='town_items'" --frames 3000
local ffi = require("ffi")
local ram = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function word(a) return bit.tobit(ram[bit.rshift(bit.band(a, 0x1FFFFF), 2)]) end
local function setword(a, v) ram[bit.rshift(bit.band(a, 0x1FFFFF), 2)] = v end

-- 0-based item IDs (matching SLPS_018.25 table starting at Lip Rouge = 0):
-- Dutch Lexicon, Shizuka Blade, Foreign Chest, Western Cake, Shigaraki Cup, Takeuchi File,
-- Foreign Clock, Kitchen Knife, Moronobu Art, Miso Dengaku, Training Hall, Green Dragon,
-- Nagasaki Art, Sage's Stone, Kaiseki Meal, Glass Mirror, Nishijin Silk, Comic Novel,
-- Sharaku Art, Lacquer Box
local WIDEST = { 28, 42, 50, 35, 51, 52, 56, 40, 6, 32, 10, 43, 45, 57, 16, 46, 55, 23, 29, 54 }
local done = false

L.on_frame(function(n)
  if n >= 1700 and n <= 3000 and n % 20 == 0 then
    local p = word(0x8009CAF0)
    if bit.band(p, 0x1FFFFF) > 0x10000 then
      for k = 0, 9 do
        local a = WIDEST[2 * k + 1]
        local b = WIDEST[2 * k + 2]
        setword(p + 0xC + 4 * k, b * 0x10000 + a)
      end
      if not done then
        done = true
        L.log("STRESS_BAG filled frame " .. n)
      end
    end
  end
end)
