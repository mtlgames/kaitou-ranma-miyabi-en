-- Debug warp (PS1, PCSX-Redux): from a cold boot, land on any scene by name. Scene list: tools/debug/scenes.tsv.
--   emu.py DISC.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='script_300'" --frames 3000 --sheet
--   scene names: script_<n> (any SCENARIO.FAR entry), or a key of SCENES below.
--   --var MASH=40 --var "MASH_KEY='circle'" walks on through dialogue.
--
-- How it works (docs/re/debug.md): the main function at 0x80016F70 calls the title (jal at 0x80017108), then
-- for a new game runs script 0 and script 0xA5 (jals at 0x80017134/48) and the dojo loop. The warp rewrites those
-- instructions in RAM once the EXE is loaded. No disc data is changed.

local ffi = require("ffi")
local ram = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function word(a) return bit.tobit(ram[bit.rshift(bit.band(a, 0x1FFFFF), 2)]) end
local function setword(a, v) ram[bit.rshift(bit.band(a, 0x1FFFFF), 2)] = v end
local function byte(a) return PCSX.getMemPtr()[bit.band(a, 0x1FFFFF)] end

local TITLE_CALL, TITLE_JAL = 0x80017108, 0x0C016152 -- jal 0x80058548
local SCRIPT0_CALL, SCRIPT0_ARG, SCRIPTA5_CALL = 0x80017134, 0x80017138, 0x80017148
local STUB = 0x8000C000 -- below the EXE, unused by the BIOS and the game

-- Presses that get past the memory-card boxes: "no data" (cross), "load clear data?" (no).
local CARD = { { 1200, "-" }, { 6, "cross" }, { 300, "-" }, { 6, "right" }, { 60, "-" }, { 6, "circle" } }
-- With the real title screen: "Push Start" shows about frame 5800.
local TITLE = { { 4500, "-" }, { 6, "start" }, { 300, "-" } }

-- title = keep the title screen; extra = the clear-data menu (album, minigames) instead of the title;
-- mode = skip the story and enter the dojo loop in this state (gp+0xBF4); keys = presses once there.
local SCENES = {
  title_menu = { title = true },
  title_load = { title = true, keys = { { 6, "down" }, { 30, "-" }, { 6, "circle" } } },
  title_config = { title = true, keys = { { 6, "down" }, { 20, "-" }, { 6, "down" }, { 30, "-" }, { 6, "circle" } } },
  dojo = { mode = 1 },
  town = { mode = 2 },
  map = { mode = 3 },
  endings = { mode = 11 },
  tournament = { script = 308, wait = 1800, recruit = true, keys = { { 6, "circle" }, { 300, "-" }, { 6, "right" }, { 60, "-" }, { 6, "circle" }, { 300, "-" },
      { 6, "circle" }, { 300, "-" }, { 6, "left" }, { 60, "-" }, { 6, "circle" }, { 900, "-" }, { 6, "circle" },
      { 600, "-" }, { 6, "left" }, { 90, "-" }, { 6, "circle" } } },
  staff_roll ={ call = 0x8005C57C }, -- credits (GRAPH 934)
  extra_menu = { extra = true },
  yabusame = { extra = true, sub = 0, keys = { { 6, "circle" } } },
  kenjutsu = { extra = true, sub = 1, keys = { { 6, "circle" } } },
  album = { extra = true, sub = 2, keys = { { 6, "circle" } } },
  album_full = { extra = true, sub = 2, unlock = true, keys = { { 6, "circle" } } },
  extra_full = { extra = true, unlock = true, keys = { { 6, "left" }, { 120, "-" }, { 6, "down" }, { 120, "-" },
    { 6, "left" }, { 120, "-" }, { 6, "right" }, { 120, "-" }, { 6, "right" }, { 120, "-" }, { 6, "down" } } },
  dojo_train = { mode = 1, keys = { { 6, "circle" } } },
  dojo_requests = { mode = 1, keys = { { 6, "right" }, { 20, "-" }, { 6, "circle" } } },
  town_move = { mode = 2, keys = { { 6, "circle" } } },
  town_items = { mode = 2, keys = { { 6, "right" }, { 20, "-" }, { 6, "circle" } } },
  town_bag = { mode = 2, items = 0, keys = { { 6, "right" }, { 20, "-" }, { 6, "circle" } } }, -- town_items, full
  dojo_week = { mode = 1, ticker = true, mash = 120, -- give both members orders, end the turn: the week runs
    keys = { { 6, "circle" }, { 90, "-" }, { 6, "circle" }, { 90, "-" }, { 6, "circle" }, { 240, "-" },
      { 6, "circle" }, { 90, "-" }, { 6, "circle" }, { 90, "-" }, { 6, "down" },
      { 40, "-" }, { 6, "circle" }, { 240, "-" }, { 6, "right" }, { 40, "-" }, { 6, "right" }, { 40, "-" },
      { 6, "circle" } } },
  dojo_end = { mode = 1, keys = { { 6, "right" }, { 20, "-" }, { 6, "right" }, { 20, "-" }, { 6, "circle" } } },
  dojo_stats = { mode = 1, keys = { { 6, "square" } } },
  dojo_sidestats = { mode = 1, keys = { { 6, "r1" } } },
  dojo_menu = { mode = 1, keys = { { 6, "start" } } }, -- 記録 / 呼出 / 設定
  dojo_save = { mode = 1, keys = { { 6, "start" }, { 60, "-" }, { 6, "circle" } } },
  dojo_load = { mode = 1, keys = { { 6, "start" }, { 60, "-" }, { 6, "down" }, { 20, "-" }, { 6, "circle" } } },
  dojo_config = { mode = 1, keys = { { 6, "start" }, { 60, "-" }, { 6, "down" }, { 20, "-" }, { 6, "down" }, { 20, "-" },
                                     { 6, "circle" } } },
  gameover = { script = 157, mash = 200 }, -- a script that ends in the game-over card (GRAPH 374/375)
  -- the minigames' own title menu: 開始 (play), 説明 (help)
  yabusame_help = { extra = true, sub = 0, keys = { { 6, "circle" }, { 900, "-" }, { 6, "down" }, { 30, "-" }, { 6, "circle" } } },
  yabusame_play = { extra = true, sub = 0, keys = { { 6, "circle" }, { 900, "-" }, { 6, "circle" } } },
  kenjutsu_help = { extra = true, sub = 1, keys = { { 6, "circle" }, { 900, "-" }, { 6, "down" }, { 30, "-" }, { 6, "circle" } } },
  kenjutsu_play = { extra = true, sub = 1, keys = { { 6, "circle" }, { 900, "-" }, { 6, "circle" } } },
}

local scene = SCENE and SCENE ~= "" and SCENE or nil
local conf = scene and (SCENES[scene] or (scene:match("^script_%d+$") and { script = tonumber(scene:match("%d+")) }))
if scene and not conf then error("warp.lua: no scene " .. scene) end

local function patch()
  if not conf.title then
    setword(TITLE_CALL, conf.extra and 0x0C0174B7 or 0) -- jal 0x8005D2DC, or nop
  end
  if conf.sub then
    -- The extra menu's loop (0x8005D2DC) calls the menu (0x801201D8, arg: {state, sub}) and runs what it
    -- returns: 2 = sub-screen {0 yabusame, 1 kenjutsu, 2 album}. The minigames are locked without clear data,
    -- so a stub runs the menu (it loads the shared graphics; the route picks its one entry), then loads the
    -- sub-screen's code (MG.FAR entry sub+1) as the menu would and returns {2, sub}.
    local stub = {
      0x27BDFFE8, 0xAFBF0010, 0x0C048076, 0xAFA40014, -- frame; jal 0x801201D8; delay: save a0
      0x24040003, 0x0C017513, 0x24050001 + conf.sub,  -- jal 0x8005D44C(3, sub+1): into 0x80140000
      0x0C005DBE, 0, 0x87820BF6, 0x2403FFFF, 0x1443FFFB, 0, -- until gp+0xBF6 == -1: step the CD queue
      0x8FA40014, 0x24020000 + conf.sub, 0xA4820002,  -- sh sub, 2(a0)
      0x8FBF0010, 0x24020002, 0x03E00008, 0x27BD0018,
    }
    for i, w in ipairs(stub) do setword(STUB + 4 * (i - 1), bit.tobit(w)) end
    setword(0x8005D38C, 0x0C000000 + (STUB % 0x10000000) / 4) -- jal STUB
  end
  if conf.ticker then -- every trained member has news: message 0 when the week brought none (0x80035894)
    setword(0x800359A0, 0x24020000) -- addiu v0, zero, 0
  end
  if conf.unlock then -- the clear-data flag test at 0x8005614C always answers yes (all album pictures)
    setword(0x80056180, 0x10000002) -- b 0x8005618C
  end
  if conf.call then -- call a function in place of the new game's two scripts
    setword(SCRIPT0_CALL, 0x0C000000 + (conf.call % 0x10000000) / 4)
    setword(SCRIPTA5_CALL, 0)
  elseif conf.script then
    setword(SCRIPT0_ARG, 0x24040000 + conf.script) -- addiu a0, zero, n
  elseif conf.mode then
    setword(SCRIPT0_CALL, 0x24020000 + conf.mode) -- addiu v0, zero, mode
    setword(SCRIPT0_ARG, bit.tobit(0xA7820BF4)) -- sh v0, 0xbf4(gp)
    setword(SCRIPTA5_CALL, 0)
  end
end

-- --var WMASH=40: press circle every 40 frames once the scene's presses are done (walks dialogue).
local mash = WMASH or (conf and conf.mash)
-- Queued here: the library reads its own MASH before this file runs. The gap varies, so it can't stay out of phase.
local presses = 0
if mash then
  L.on_frame(function()
    if L.route_done() then
      presses = presses + 1
      L.press("-", mash + presses % 4)
      if WDOWN then -- --var WDOWN=1: move down first, so choices take another answer
        L.press("down", 6)
        L.press("-", 6)
      end
      L.press("circle", 6)
    end
  end)
end

if conf then
  local steps = {}
  local function add(t) for _, s in ipairs(t or {}) do steps[#steps + 1] = s end end
  add(CARD)
  if conf.title then add(TITLE) end
  if conf.keys then
    if not conf.title then add({ { conf.wait or 900, "-" } }) end
    add(conf.keys)
  end
  for _, s in ipairs(steps) do L.press(s[2], s[1]) end
end

-- What proves the scene: SCENE_FLAG (address) equals SCENE_VAL. A byte value compares one byte; a larger one is
-- an opcode hash of the script at that address (tools/debug/scene_table.py writes it).
local function ophash(addr)
  local h, p = 0, addr
  for _ = 1, 64 do
    local op, len = byte(p), byte(p + 1)
    if len < 2 then break end
    h = (h * 31 + op + 1) % 2147483647
    p = p + len
  end
  return h
end

-- The BIOS loads the EXE over several frames, so patch a little after its start appears (main still spends
-- hundreds of frames on the card check before it reaches anything patched here).
local patched, seen, last = false, nil, nil
L.on_frame(function(n)
  if not seen and word(TITLE_CALL) == TITLE_JAL then seen = n end
  if conf and not patched and seen and n >= seen + 60 then
    patch()
    patched = true
    L.log("WARP " .. scene .. " frame " .. n)
  end
  -- conf.recruit: fill the empty member records (6 records of 0x3C bytes at *0x8009CBBC, id at +0, -1 =
  -- not recruited) so a fight has enough members.
  if conf and conf.recruit and patched and n >= 1700 and n <= 3000 and n % 20 == 0 then
    local m, p = PCSX.getMemPtr(), word(0x8009CBBC)
    for k = 2, 5 do
      local a = bit.band(p + 0x3C * k, 0x1FFFFF)
      if m[a] == 0xFF and m[a + 1] == 0xFF then m[a], m[a + 1] = k, 0 end
    end
  end
  -- conf.items (or --var WITEMS=<first item id>): 20 items in the bag, halfword ids at *0x8009CAF0 + 0xC.
  local items = WITEMS or (conf and conf.items)
  if items and patched and n >= 1700 and n <= 3000 and n % 20 == 0 then
    local p = word(0x8009CAF0)
    if bit.band(p, 0x1FFFFF) > 0x10000 then
      for k = 0, 9 do setword(p + 0xC + 4 * k, (items + 2 * k + 1) * 0x10000 + items + 2 * k) end
    end
  end
  if SCENE_FLAG and n % 10 == 0 then
    local v
    if SCENE_VAL <= 0xFF then v = byte(SCENE_FLAG) else v = ophash(SCENE_FLAG) end
    local ok = (patched or not conf) and v == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (scene or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
