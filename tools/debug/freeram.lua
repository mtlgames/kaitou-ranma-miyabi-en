-- Free-RAM probe (driven by freeram.py, loaded after warp.lua): fills the candidate ranges with a pattern before the
-- title, then logs every byte range the game wrote by the end of the scene.
local ffi = require("ffi")
local RANGES = { { 0x800F17E8, 0x800F8000 }, { 0x800FEA00, 0x80101000 } }
local FILL, FILL_FRAME = 0xA5, FILL_AT or 700
local function mem() return PCSX.getMemPtr() end

L.on_frame(function(n)
  if n == FILL_FRAME then
    for _, r in ipairs(RANGES) do
      for a = r[1], r[2] - 1 do mem()[bit.band(a, 0x1FFFFF)] = FILL end
    end
    L.log("FREERAM filled")
  elseif n > FILL_FRAME and n % 100 == 0 then
    for _, r in ipairs(RANGES) do
      local lo, hi, count = nil, nil, 0
      for a = r[1], r[2] - 1 do
        if mem()[bit.band(a, 0x1FFFFF)] ~= FILL then lo, hi, count = lo or a, a, count + 1 end
      end
      if lo then L.log(string.format("FREERAM HIT frame %d %s-%s bytes %d", n, bit.tohex(lo), bit.tohex(hi), count)) end
    end
  end
end)
