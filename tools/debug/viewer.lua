-- String viewer half that runs in the emulator (view.py writes the data and calls emu.py). Loaded after warp.lua
-- (SCENE='script_165'). VIEW = { patch = "<instructions>", ids = { "id", ... }, starts = { offset, ... } } comes in
-- through --script view_data.lua.
-- Script 165 is waiting at its first message (offset 0x72) when the buffer is replaced from there on. Each message is
-- shot once its text has been drawn (ip stays on the message while it waits), then circle moves on.

local BUF, FIRST = 0x800F8000, 0x72
local ffi = require("ffi")
local function mem() return PCSX.getMemPtr() end
local function ip() return bit.tobit(ffi.cast("uint32_t*", mem() + 0x9CCFC)[0]) end
local function at(off) return mem()[(BUF + off) % 0x200000] end

local done, k, since, pages = false, 1, nil, 0
L.on_frame(function(n)
  if not done then
    -- script 165 is loaded and the interpreter is still in its header: the first message is patched before its
    -- handler (0x8002CB80) has prepared its glyphs
    local here = ip() - bit.tobit(BUF)
    if at(0) == 0x02 and at(FIRST) == 0xFF and here >= 0 and here < FIRST then
      local p = VIEW.patch
      for i = 1, #p do mem()[(BUF + FIRST + i - 1) % 0x200000] = p:byte(i) end
      done = true
      L.log("VIEW patched frame " .. n)
    end
    return
  end
  if k > #VIEW.ids then L.stop() return end
  local here = ip() - bit.tobit(BUF)
  if here == VIEW.starts[k] then
    if not since then since, pages = n, 0 end
    local age = n - since
    if age == 300 then
      pages = pages + 1
      L.shot(string.format("%04d_%d.png", k, pages))
      L.press("circle", 6)
    elseif age == 360 then
      since = n -- still on the same message: it had another page
      if pages >= 4 then L.fail("message " .. VIEW.ids[k] .. " never ends") end
    end
  elseif here > VIEW.starts[k] then
    L.log("SHOWN " .. VIEW.ids[k] .. " pages " .. pages)
    k, since = k + 1, nil
  end
end)
