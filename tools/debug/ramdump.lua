-- Loaded after warp.lua: write the EXE's data (0x80090000-0x8009FFFF) at three late frames, for flags.py.
-- DUMP = path prefix; LAST = the run's last frame.
local ffi = require("ffi")
local ram = ffi.cast("uint8_t*", PCSX.getMemPtr())
L.on_frame(function(n)
  local k = (LAST - n) / 50
  if k == 0 or k == 1 or k == 2 then
    local f = assert(io.open(DUMP .. "_" .. k .. ".bin", "wb"))
    f:write(ffi.string(ram + 0x90000, 0x10000))
    f:close()
  end
end)
