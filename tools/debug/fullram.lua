-- Write all 2 MB of RAM to DUMP at frame AT, or at every frame in AT = {..} to DUMP .. frame .. ".bin"
-- (DUMP is an absolute path). tools/debug/prims.py lists the sprites in it.
local ffi = require("ffi")
local ram = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function write(path)
  local f = assert(io.open(path, "wb"))
  f:write(ffi.string(ram, 0x200000))
  f:close()
end
L.on_frame(function(n)
  if type(AT) == "table" then
    for _, at in ipairs(AT) do
      if n == at then write(DUMP .. n .. ".bin") end
    end
  elseif n == AT then
    write(DUMP)
  end
end)
