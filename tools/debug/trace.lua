-- Loaded after warp.lua: log where the script interpreter is whenever it moves on, "IP <frame> <offset> op <opcode>".
--   emu.py <cue> --out DIR --script tools/debug/warp.lua --script tools/debug/trace.lua --var "SCENE='script_290'" ...
local mem = PCSX.getMemPtr()
local ffi = require("ffi")
local u32 = ffi.cast("uint32_t*", mem)
local last
L.on_frame(function(n)
  local ip = u32[0x9CCFC / 4]
  if ip ~= last and ip >= 0x800F8000 and ip < 0x80100000 then
    L.log(string.format("IP %d %x op %02x", n, ip - 0x800F8000, mem[ip % 0x200000]))
  end
  last = ip
end)
