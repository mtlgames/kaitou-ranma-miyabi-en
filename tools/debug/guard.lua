-- Loaded after warp.lua on a patched build: the font and string pool (GRAPH.FAR entry 5 at 0x800F0000, POOL_SIZE
-- bytes) must never change once loaded. Logs "POOL_OK <frame>" once and "POOL_CHANGED <frame> <address>" on a change.
local ffi = require("ffi")
local ram = ffi.cast("uint32_t*", PCSX.getMemPtr())
local base, words = 0xF0000 / 4, math.floor(POOL_SIZE / 4)
local copy = ffi.new("uint32_t[?]", words)
local taken, bad

L.on_frame(function(n)
  if n < 1300 or n % 50 ~= 0 or bad then return end
  if not taken then
    ffi.copy(copy, ram + base, words * 4)
    taken = true
    L.log("POOL_OK " .. n)
    return
  end
  for i = 0, words - 1 do
    if ram[base + i] ~= copy[i] then
      L.log(string.format("POOL_CHANGED %d %08X", n, 0x800F0000 + 4 * i))
      bad = true
      return
    end
  end
end)
