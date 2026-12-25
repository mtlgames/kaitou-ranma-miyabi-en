-- Fast text-coverage viewer on top of warp.lua (SCENE='script_165').
-- Runs a batch of built English messages through the game's real script interpreter & dialogue renderer
-- (0x8002CB80 / 0x80018E6C) and logs "TEXT <hex>" for every string drawn, without screenshots.
-- Input via --script cov_data.lua:
--   COV = { patch = "<raw bytes>", addrs = { 0x..., ... }, starts = { off, ... }, lens = { len, ... } }

local BUF, FIRST = 0x800F8000, 0x72
local ffi = require("ffi")
local function mem() return PCSX.getMemPtr() end
local function ip() return bit.tobit(ffi.cast("uint32_t*", mem() + 0x9CCFC)[0]) end
local function at(off) return mem()[(BUF + off) % 0x200000] end

local done, k, entered, pushed = false, 1, nil, 0
local logf = nil
if COV.log then
  logf = assert(io.open(COV.log, "w"))
end
local function emit(a)
  local line = string.format("TEXT %X\n", a)
  if logf then logf:write(line) else L.log(line:sub(1, -2)) end
end
L.on_frame(function(n)
  if not done then
    local here = ip() - bit.tobit(BUF)
    if at(0) == 0x02 and at(FIRST) == 0xFF and here >= 0 and here < FIRST then
      local p = COV.patch
      for i = 1, #p do mem()[(BUF + FIRST + i - 1) % 0x200000] = p:byte(i) end
      done = true
      L.log("COV patched frame " .. n .. " count " .. #COV.addrs)
    end
    return
  end
  if k > #COV.addrs then
    if logf then logf:close(); logf = nil end
    L.log("COV_DONE " .. (k - 1))
    L.stop()
    return
  end
  local here = ip() - bit.tobit(BUF)
  if here == COV.starts[k] then
    if not entered then
      entered, pushed = n, 0
      emit(COV.addrs[k])
    end
    local age = n - entered
    -- First press skips typewriter / advances page; repeat gently until ip moves on.
    if age >= 8 and age % 12 == 8 then
      L.press("circle", 4)
      pushed = pushed + 1
      if pushed > 30 then
        if logf then logf:close(); logf = nil end
        L.log(string.format("COV_STUCK %X frame %d", COV.addrs[k], n))
        L.fail("stuck at " .. string.format("%X", COV.addrs[k]))
      end
    end
  elseif here > COV.starts[k] then
    while k <= #COV.addrs and here > COV.starts[k] do
      k = k + 1
    end
    entered, pushed = nil, 0
  end
end)
