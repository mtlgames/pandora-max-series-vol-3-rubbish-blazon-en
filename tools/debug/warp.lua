-- Debug warp for Pandora Max Series Vol. 3: Rubbish Blazon (PS1, SLPS-02637).
-- From a cold boot, waits for MAIN.DAT to enter ADVMain.bin (mode 0, ~frame 976), writes optional game-state setup
-- (party/stats/items/unlocks) and triggers any scene, mode, menu, submenu, battle, minigame, gallery, or credits.
--   python -X utf8 tools/skill.py emu.py build/rubbish_blazon_en.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='town_ifuree'" --frames 1600 --sheet
--   options, each --var NAME=1: GOD (pin party HP/MP), NOENC (disable random encounters), FAST (instant text, max stats/money)
--   HERO='Zack' NICK='Zak' rename the hero
--   scene_states.py regen also passes SCENE_FLAG/SCENE_VAL (the RAM byte proving the scene is reached): this logs
--   "SCENE_OK <scene>" / "SCENE_FAIL <scene>" each time that check flips, and the last line must be SCENE_OK.

local mem = PCSX.getMemPtr()
local function peek(a) return mem[a % 0x200000] end
local function poke(a, v) mem[a % 0x200000] = v end
local function peek32(a)
  local o = a % 0x200000
  return mem[o] + mem[o+1]*256 + mem[o+2]*65536 + mem[o+3]*16777216
end
local function poke16(a, v)
  local o = a % 0x200000
  mem[o] = v % 256
  mem[o+1] = math.floor(v / 256) % 256
end
local function poke32(a, v)
  local o = a % 0x200000
  mem[o] = v % 256
  mem[o+1] = math.floor(v / 256) % 256
  mem[o+2] = math.floor(v / 65536) % 256
  mem[o+3] = math.floor(v / 16777216) % 256
end
local function peekstr(a, n)
  local o = a % 0x200000
  local t = {}
  for i = 0, (n or 31) do
    local b = mem[o + i]
    if b == 0 then break end
    t[#t+1] = string.char(b)
  end
  return table.concat(t)
end
local function pokestr(a, s)
  local o = a % 0x200000
  for i = 1, #s do mem[o + i - 1] = s:byte(i) end
  mem[o + #s] = 0
end

-- PROJECT 1: Safe-screen detection (MAIN.DAT active inside ADVMain.bin, mode 0, VM & save data allocated)
local MODE_ADDR = 0x80086455
local VM_PTR_ADDR = 0x80086540
local SDATA_PTR_ADDR = 0x80087400
local CHAR_BASES = { 0x0A44, 0x0A5F, 0x0A7A, 0x0A95, 0x0AB0 }

local function setup_party(sdata, unlock)
  poke32(sdata + 0x002A, 50000) -- 50,000 Dawa
  poke(sdata + 0x002E, 0)       -- Alfred
  poke(sdata + 0x002F, 1)       -- Elisha
  poke(sdata + 0x0030, 2)       -- Folcuas
  poke(sdata + 0x0031, 3)       -- Kadokawa Taro
  for i = 1, 60 do poke(sdata + 0x0032 + i, 5) end
  for _, b in ipairs(CHAR_BASES) do
    poke(sdata + b + 0, 25)       -- Level 25
    poke32(sdata + b + 1, 25000)  -- EXP
    poke16(sdata + b + 5, 350)    -- Max HP
    poke16(sdata + b + 7, 350)    -- Cur HP
    poke16(sdata + b + 9, 180)    -- Max MP
    poke16(sdata + b + 11, 180)   -- Cur MP
    poke16(sdata + b + 13, 85)    -- STR
    poke16(sdata + b + 15, 85)    -- DEF
    poke16(sdata + b + 17, 85)    -- INT
    poke16(sdata + b + 19, 85)    -- AGI
  end
  if unlock then
    for i = 0, 127 do poke(sdata + 0x04B2 + i, 0xFF) end -- story/omake unlock flags
    for i = 0, 124 do poke(sdata + 0x0534 + i, 0xFF) end -- seen items (221 items)
    for i = 0, 127 do poke(sdata + 0x05B1 + i, 0xFF) end -- gallery CG flags
    for i = 0, 63 do poke(sdata + 0x0631 + i, 0xFF) end  -- monster encyclopedia flags
  end
end

-- Shift-JIS label constants (raw bytes so Lua stays 7-bit ASCII)
local L_IFUREE   = "\x83\x43\x83\x74\x83\x8c\x81\x5b\x91\xba\x82\xc9\x8d\x73\x82\xad" -- イフレー村に行く
local L_TARTA    = "\x83\x5e\x81\x5b\x83\x5e\x82\xcc\x8a\x58\x82\xc9\x8d\x73\x82\xad" -- タータの街に行く
local L_SETIMA   = "\x83\x5a\x83\x65\x83\x42\x83\x7d\x82\xcc\x8a\x58\x82\xc9\x8d\x73\x82\xad" -- セティマの街に行く
local L_WORLD    = "\x83\x4a\x83\x4f\x83\x89\x83\x93\x83\x65\x83\x58\x91\x53\x90\x7d\x91\x4f\x8f\x80\x94\xf5" -- カグランテス全図前準備
local L_NEWGAME  = "\x83\x6a\x83\x85\x81\x5b\x83\x51\x81\x5b\x83\x80" -- ニューゲーム
local L_LOAD     = "\x83\x8d\x81\x5b\x83\x68" -- ロード
local L_NAME     = "\x96\xbc\x91\x4f\x93\xfc\x97\xcd\x83\x89\x83\x78\x83\x8b" -- 名前入力ラベル
local L_PROLOGUE = "\x8f\x98\x8f\xcd" -- 序章
local L_CH1      = "\x82\x50\x8f\xcd\x82\xcd\x82\xb6\x82\xdc\x82\xe8" -- １章はじまり
local L_CH1_MID  = "\x82\x50\x8f\xcd\x83\x54\x83\x6e\x83\x4d\x83\x93\x8e\xe8\x91\x4f" -- １章サハギン手前
local L_CH2      = "\x82\x51\x8f\xcd" -- ２章
local L_CH3      = "\x82\x52\x8f\xcd" -- ３章
local L_CH4      = "\x82\x53\x8f\xcd" -- ４章
local L_ISYNTH   = "\x83\x41\x83\x43\x83\x65\x83\x80\x90\xb6\x90\xac" -- アイテム生成
local L_WSYNTH   = "\x95\x90\x8a\xed\x8d\x87\x90\xac" -- 武器合成
local L_SHOP_GEN = "\x96\x9c\x89\xae" -- 万屋
local L_SHOP_WPN = "\x83\x5e\x95\x90\x8a\xed\x89\xae" -- タ武器屋
local L_SAHAGIN  = "\x83\x54\x83\x6e\x83\x4d\x83\x93\x81\x46\x93\xfc\x8c\xfb" -- サハギン：入口
local L_MANSION  = "\x83\x94\x83\x42\x83\x4e\x83\x67\x81\x5b\x83\x8b\x93\x40\x81\x46\x82\x50\x82\x65" -- ヴィクトール邸：１Ｆ
local L_BATTLE   = "\x94\x43\x88\xd3\x90\xed\x93\xac\x82\xd6" -- 任意戦闘へ
local L_SHUFFLE  = "\x83\x56\x83\x83\x83\x62\x83\x74\x83\x8b\x83\x7e\x83\x6a\x83\x51\x81\x5b\x83\x80" -- シャッフルミニゲーム
local L_PUZZLE15 = "\x82\x50\x82\x54\x83\x70\x83\x59\x83\x8b" -- １５パズル
local L_ESCAPE   = "\x92\x45\x8f\x6f\x83\x51\x81\x5b\x83\x80" -- 脱出ゲーム
local L_TAIDAN   = "\x91\xce\x92\x6b" -- 対談
local L_OUTSTORY = "\x8a\x4f\x93\x60" -- 外伝
local L_GOCHA    = "\x82\xb2\x82\xbf\x82\xe1\x82\xbf\x82\xe9" -- ごちゃちる
local L_SHISHA   = "\x8e\x80\x8e\xd2\x82\xcc\x8c\xc4\x82\xd4\x8a\xd9" -- 死者の呼ぶ館
local L_CATCH    = "\x83\x4c\x83\x83\x83\x62\x83\x60" -- キャッチ
local L_ONI      = "\x83\x49\x83\x6a" -- オニ
local L_STAFF    = "\x83\x58\x83\x5e\x83\x62\x83\x74\x83\x8d\x81\x5b\x83\x8b" -- スタッフロール
local L_DBGMENU  = "\x96\x7b\x95\xd2\x83\x81\x83\x6a\x83\x85\x81\x5b" -- 本編メニュー

local MAIN = "\\SYSD.GRP\\MAIN.DAT"

-- PROJECT 2: Scene recipes (every chapter, town, dungeon, shop, menu, submenu, battle, minigame, omake, gallery, credits)
local SCENES = {
  -- Boot / Title / System
  title            = { mode = 5, s2 = 1 },
  convert          = { file = MAIN, label = L_NEWGAME },
  name_entry       = { file = MAIN, label = L_NAME, setup = "party", keys = { {360,"-"}, {8,"circle"}, {180,"-"} } },
  save_screen      = { file = "\\SYSD.GRP\\KYARA.DAT", label = "SAVE", setup = "party" },
  load_screen      = { file = MAIN, label = L_LOAD },

  -- Chapters & Story
  prologue         = { file = MAIN, label = L_PROLOGUE },
  ch1_start        = { file = MAIN, label = L_CH1, setup = "party" },
  ch1_sahagin      = { file = MAIN, label = L_CH1_MID, setup = "party" },
  ch2_start        = { file = MAIN, label = L_CH2, setup = "party" },
  ch3_start        = { file = MAIN, label = L_CH3, setup = "party" },
  ch4_start        = { file = MAIN, label = L_CH4, setup = "party" },
  ch4_climax       = { file = MAIN, label = L_ISYNTH, setup = "party" },

  -- World Map, Towns, Shops & Dungeons
  world_map        = { file = MAIN, label = L_WORLD, setup = "full" },
  town_ifuree      = { file = MAIN, label = L_IFUREE, setup = "party" },
  town_tarta       = { file = MAIN, label = L_TARTA, setup = "party" },
  town_setima      = { file = MAIN, label = L_SETIMA, setup = "party" },
  shop_general     = { file = "\\SYSD.GRP\\TOWN.DAT", label = L_SHOP_GEN, setup = "party" },
  shop_weapon      = { file = "\\SYSD.GRP\\TOWN.DAT", label = L_SHOP_WPN, setup = "party" },
  shop_smith       = { file = MAIN, label = L_WSYNTH, setup = "party" },
  dungeon_cave     = { file = MAIN, label = L_SAHAGIN, setup = "party" },

  -- Main Menu & ALL Submenus + List Entries (opened from Ifuree Village via Triangle)
  menu_main        = { file = MAIN, label = L_IFUREE, setup = "full",
                       keys = { {420,"-"}, {8,"triangle"}, {120,"-"} } },
  menu_item        = { file = MAIN, label = L_IFUREE, setup = "full",
                       keys = { {420,"-"}, {8,"triangle"}, {120,"-"}, {8,"circle"}, {60,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {90,"-"} } },
  menu_magic       = { file = MAIN, label = L_IFUREE, setup = "full",
                       keys = { {420,"-"}, {8,"triangle"}, {120,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {60,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {90,"-"} } },
  menu_equip       = { file = MAIN, label = L_IFUREE, setup = "full",
                       keys = { {420,"-"}, {8,"triangle"}, {120,"-"}, {8,"down"}, {30,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {60,"-"}, {8,"circle"}, {90,"-"} } },
  menu_status      = { file = MAIN, label = L_IFUREE, setup = "full",
                       keys = { {420,"-"}, {8,"triangle"}, {120,"-"}, {8,"down"}, {30,"-"}, {8,"down"}, {30,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {60,"-"}, {8,"circle"}, {90,"-"} } },
  options          = { mode = 5, s2 = 3, setup = "party" },
  menu_dic_skills  = { file = MAIN, label = L_IFUREE, setup = "full",
                       keys = { {420,"-"}, {8,"triangle"}, {120,"-"}, {8,"up"}, {30,"-"}, {8,"circle"}, {150,"-"}, {8,"circle"}, {90,"-"} } },

  -- Battles & Game Over
  battle_field     = { file = MAIN, label = L_BATTLE, setup = "party" },
  battle_mansion   = { file = MAIN, label = L_MANSION, setup = "party" },
  battle_cmd_item  = { file = MAIN, label = L_BATTLE, setup = "party",
                       keys = { {500,"-"}, {8,"circle"}, {60,"-"}, {8,"left"}, {45,"-"}, {8,"circle"}, {90,"-"} } },
  battle_cmd_atk   = { file = MAIN, label = L_BATTLE, setup = "party",
                       keys = { {500,"-"}, {8,"circle"}, {90,"-"} } },
  gameover         = { file = "\\SYSD.GRP\\ENDING.DAT", label = "GAMEOVER", setup = "party" },

  -- Minigames
  minigame_hub     = { mode = 5, s2 = 2, s3 = 4, setup = "full" },
  minigame_shuffle = { file = MAIN, label = L_SHUFFLE, setup = "party" },
  minigame_15puzzle= { file = MAIN, label = L_PUZZLE15, setup = "party" },
  minigame_escape  = { file = MAIN, label = L_ESCAPE, setup = "party" },

  -- Omake, Galleries, Encyclopedia, Sound Test, Bonus Modes & Teasers
  omake_hub        = { mode = 5, s2 = 2, s3 = 0xFFFFFFFF, setup = "full" },
  omake_theater    = { mode = 5, s2 = 2, s3 = 1, setup = "full" },
  omake_dkg        = { mode = 5, s2 = 2, s3 = 1, setup = "full",
                       keys = { {460,"-"}, {8,"circle"}, {180,"-"} } },
  omake_info       = { mode = 5, s2 = 2, s3 = 2, setup = "full" },
  omake_qa_entry   = { mode = 5, s2 = 2, s3 = 2, setup = "full",
                       keys = { {460,"-"}, {8,"circle"}, {120,"-"}, {8,"circle"}, {120,"-"} } },
  sound_test       = { mode = 5, s2 = 2, s3 = 3, setup = "full" },
  gallery_concept  = { mode = 5, s2 = 2, s3 = 5, setup = "full" },
  gallery_cg_help  = { mode = 5, s2 = 2, s3 = 8, setup = "full" },
  gallery_cg_entry = { mode = 5, s2 = 2, s3 = 8, setup = "full",
                       keys = { {460,"-"}, {8,"circle"}, {140,"-"} } },
  dic_hub          = { mode = 5, s2 = 2, s3 = 6, setup = "full" },
  dic_items_entry  = { mode = 5, s2 = 2, s3 = 6, setup = "full",
                       keys = { {460,"-"}, {8,"right"}, {30,"-"}, {8,"circle"}, {140,"-"} } },
  roundtable       = { file = MAIN, label = L_TAIDAN, setup = "full" },
  outstory         = { file = MAIN, label = L_OUTSTORY, setup = "full" },
  gochachiru       = { file = MAIN, label = L_GOCHA, setup = "full" },
  teaser_shisha    = { file = MAIN, label = L_SHISHA, setup = "full" },
  teaser_catch     = { file = MAIN, label = L_CATCH, setup = "full" },
  teaser_oni       = { file = MAIN, label = L_ONI, setup = "full" },

  -- Credits & Retail Debug Menu
  credits          = { file = MAIN, label = L_STAFF },
  dbg_menu         = { file = MAIN, label = L_DBGMENU, setup = "full" },
}

-- SCENE='script' with FILE and LABEL: any label of any story script, such as FILE='RD_0_11.DAT' LABEL='LA1111Z2'
if FILE then SCENES.script = { file = "\\SYSD.GRP\\" .. FILE, label = LABEL, setup = "party" } end

-- PROJECT 3: Trigger the scene load inside the main loop (0x80014170)
local function trigger(s, vm, sdata)
  if s.setup == "party" then setup_party(sdata, false)
  elseif s.setup == "full" then setup_party(sdata, true) end
  if s.raw then
    for a, v in pairs(s.raw) do poke(a, v) end
  end
  if s.mode then
    if s.s2 then poke32(0x80076D28 + 0x34 * 4, s.s2) end
    if s.s3 then poke32(0x80076D28 + 0x38 * 4, s.s3) end
    poke(sdata + 0x0977, s.mode) -- var(-1, 0xE6, 0)
  else
    pokestr(0x80076C68, s.file)
    pokestr(0x80076C88, s.label or "")
    poke(sdata + 0x0977, 0)      -- mode 0: ADVMain -> LoadAndJumpScript(0, 0x80076C68, 0x80076C88)
  end
  poke(0x8008654D, 1)            -- exit current ADVMain frame -> main loop executes transition
  poke(vm + 0x194, 0)
  if s.keys then
    for _, step in ipairs(s.keys) do
      L.press(step[2], step[1])
    end
  end
end

-- PROJECT 4: Opt-in cheats, applied every frame once save data buffer is allocated
local function cheats()
  local sdata = peek32(SDATA_PTR_ADDR)
  if sdata < 0x80010000 or sdata >= 0x80200000 then return end
  if HERO then
    pokestr(sdata + 0x09FD, HERO)
    poke32(0x80076878, sdata + 0x09FD) -- as 0x80019E68 does after name entry and on loading a save
  end
  if NICK then pokestr(sdata + 0x0A21, NICK) end
  if GOD then
    for _, b in ipairs(CHAR_BASES) do
      poke16(sdata + b + 5, 999)
      poke16(sdata + b + 7, 999)
      poke16(sdata + b + 9, 999)
      poke16(sdata + b + 11, 999)
    end
  end
  if NOENC then
    -- Story flags 797..799 (byte sdata+0x0515): clear bits 5,6 and set bit 7 (matches MAIN.DAT エンカウントなし)
    local f = peek(sdata + 0x0515)
    poke(sdata + 0x0515, (f - (f % 32) + (f % 32)) % 32 + 0x80)
  end
  if FAST then
    poke(0x80087190, 0)           -- instant text speed
    poke32(sdata + 0x002A, 9999999)
    for _, b in ipairs(CHAR_BASES) do
      poke(sdata + b + 0, 99)
      poke16(sdata + b + 13, 500)
      poke16(sdata + b + 15, 500)
      poke16(sdata + b + 17, 500)
      poke16(sdata + b + 19, 500)
    end
  end
end

local warped = SCENE == nil or SCENE == "" -- no SCENE: only cheats and flag check (scene_states.py --sav-cases)
if not warped and not SCENES[SCENE] then error("warp.lua: no scene " .. tostring(SCENE)) end
local seen_main = 0
local warp_frame = 0
local last

L.on_frame(function(n)
  cheats()
  if not warped then
    local mode = peek(MODE_ADDR)
    local vm = peek32(VM_PTR_ADDR)
    local sdata = peek32(SDATA_PTR_ADDR)
    if mode == 0 and vm >= 0x80010000 and vm < 0x80200000 and sdata >= 0x80010000 and sdata < 0x80200000 then
      local sc = peekstr(vm + 0x54, 31)
      if sc:upper():find("MAIN.DAT", 1, true) then
        seen_main = seen_main + 1
        if seen_main == 2 then
          trigger(SCENES[SCENE], vm, sdata)
          warped = true
          warp_frame = n
          L.log("WARP " .. SCENE .. " frame " .. n)
        end
      end
    end
  end
  if SCENE_FLAG then
    local ready = warped and (SCENE == nil or SCENE == "" or (n >= warp_frame + 120 and L.route_done()))
    local ok = ready and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
