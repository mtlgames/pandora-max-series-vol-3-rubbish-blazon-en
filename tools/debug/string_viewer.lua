-- In-game string viewer for Pandora Max Series Vol. 3: Rubbish Blazon.
-- Boots cold into a dialogue scene (ch4_start: SYSD.GRP/RU04_00.DAT), hooks TextBox_Init (0x8001781C) to grab the
-- real dialogue TextBox struct, then injects each string from STRINGS_LUA into scratch RAM (0x801F8000), renders it
-- through the game's real VWF font + control-code renderer (0x80017A3C), logs "TEXT <id>" for textcover.py, and
-- screenshots each page before moving on. Requires emu.py --debugger.
--
-- Usage (via tools/debug/view_strings.py):
--   emu.py build/rubbish_blazon_en.cue --out DIR --debugger --script tools/debug/string_viewer.lua
--          --var "STRINGS_LUA=[[abs/path/to/strings.lua]]" --frames 30000

local mem = PCSX.getMemPtr()
local function r8(a) return mem[a % 0x200000] end
local function w8(a, v) mem[a % 0x200000] = v end
local function r32(a)
  local o = a % 0x200000
  return mem[o] + mem[o+1]*256 + mem[o+2]*65536 + mem[o+3]*16777216
end
local function w32(a, v)
  local o = a % 0x200000
  mem[o] = v % 256
  mem[o+1] = math.floor(v / 256) % 256
  mem[o+2] = math.floor(v / 65536) % 256
  mem[o+3] = math.floor(v / 16777216) % 256
end
local function rstr(a, n)
  local o = a % 0x200000
  local t = {}
  for i = 0, (n or 31) do
    local b = mem[o + i]
    if b == 0 then break end
    t[#t+1] = string.char(b)
  end
  return table.concat(t)
end
local function wstr(a, s)
  local o = a % 0x200000
  for i = 1, #s do mem[o + i - 1] = s:byte(i) end
  mem[o + #s] = 0
end

local function r16(a)
  local o = a % 0x200000
  return mem[o] + mem[o+1]*256
end
local STRINGS = dofile(STRINGS_LUA or error("string_viewer.lua: pass --var STRINGS_LUA=..."))
local SCRATCH = 0x801F8000 -- 20 KB safe RAM between max overlay end (0x801F4858) and stack (0x801FFF00)
local BOX_ADDR = nil
local BOX_READY_FRAME = nil
local warped = false
local warp_frame = 0
local seen_main = 0

-- Hook TextBox_Init(a0=box, a1=w, a2=h, a3=str_ptr) when running under --debugger;
-- without --debugger (fast bulk mode), locate the open 289x70 dialogue TextBox directly in heap RAM.
if DEBUGGER then
  L.on_exec(0x8001781C, function()
    if not warped or BOX_ADDR then return end
    local g = PCSX.getRegisters().GPR.n
    local w = g.a1 % 65536
    local h = g.a2 % 65536
    if w >= 200 and h >= 40 then
      BOX_ADDR = g.a0 % 0x100000000
      BOX_READY_FRAME = L.frame + 35
      L.log(string.format("VIEWER_BOX addr=0x%08X w=%d h=%d frame=%d", BOX_ADDR, w, h, L.frame))
    end
  end)
end

-- Split a raw byte string on page-clear control codes (01 06 = wait+clear, 01 08 = clear) so every page renders cleanly
-- and ends with 01 06 00 (parks TextBox_Update in state 0x84 so ADVMAIN never closes the dialogue box).
local function split_pages(raw)
  local pages = {}
  local cur = {}
  local i, len = 1, #raw
  while i <= len do
    local b = raw:byte(i)
    if b == 0 then
      break
    elseif b >= 1 and (b < 0x20 or (b == 0x20 and not LATIN)) then
      local clen = b + 1
      local sub = (i + 1 <= len) and raw:byte(i + 1) or 0
      -- Treat wait+newline as a page boundary in stills. The running
      -- game scrolls after the wait, hiding the first line in a final shot.
      if b == 1 and (sub == 0x05 or sub == 0x06 or sub == 0x08) then
        if #cur > 0 then
          pages[#pages + 1] = table.concat(cur)
          cur = {}
        end
      elseif b == 1 and (sub == 0x09 or sub == 0x0B) then
        -- Skip timing-only waits.
      elseif b == 2 and sub == 0x0E then
        -- strip text-speed changes in viewer so every page draws immediately
      elseif NO_SHOTS and ((b == 1 and sub == 0x1F) or (b == 3 and sub == 0x24)) then
        -- {str} / {dynamic} dereference caller-supplied pointers/tables unavailable in standalone viewer
        cur[#cur + 1] = "Test"
      else
        cur[#cur + 1] = raw:sub(i, math.min(len, i + clen - 1))
      end
      i = i + clen
    elseif LATIN and b < 0x80 then
      cur[#cur + 1] = raw:sub(i, i)
      i = i + 1
    else
      cur[#cur + 1] = raw:sub(i, math.min(len, i + 1))
      i = i + 2
    end
  end
  if #cur > 0 then pages[#pages + 1] = table.concat(cur) end
  if #pages == 0 then pages[1] = "" end
  return pages
end

local idx = 1
local cur_pages = nil
local page_idx = 1
local state = "boot" -- boot -> load -> wait -> present -> done
local start_frame = 0
local present_frame = 0

local SCRATCH_ARGS = 0x801FB800 -- 64 bytes of zeroed safe args for {num}/{argname}
local CLEAN_BOX = nil

local function inject_page(page_bytes)
  local bo = BOX_ADDR % 0x200000
  if not CLEAN_BOX then
    CLEAN_BOX = {}
    for i = 0x20, 0x7F do CLEAN_BOX[i] = mem[bo + i] end
  elseif NO_SHOTS then
    -- Restore clean TextBox layout/font/spacing/indent/color state before every string in bulk mode
    for i = 0x20, 0x7F do mem[bo + i] = CLEAN_BOX[i] end
  end
  -- Prepend 01 08 (clear box + reset cursor) and 01 0A (instant draw), append 01 06 00 (wait+clear -> parks at 0x84)
  local payload = "\x01\x08\x01\x0a" .. page_bytes .. "\x01\x06\x00"
  local o = SCRATCH % 0x200000
  for i = 1, #payload do mem[o + i - 1] = payload:byte(i) end
  local ao = SCRATCH_ARGS % 0x200000
  for i = 0, 63 do mem[ao + i] = 0 end
  w32(BOX_ADDR + 0x0C, SCRATCH)      -- start ptr
  w32(BOX_ADDR + 0x10, SCRATCH)      -- current ptr
  w32(BOX_ADDR + 0x18, SCRATCH_ARGS) -- arg-list ptr (reset every page so {num}/{argname} never walks off RAM)
  w32(BOX_ADDR + 0x1C, 0)            -- sub-string return ptr
  w8(BOX_ADDR + 0x42, 0)        -- indent depth
  w8(BOX_ADDR + 0x43, 0)        -- kinsoku suppress
  w8(BOX_ADDR + 0x55, 0)        -- scroll delta
  w8(BOX_ADDR + 0x56, 0)        -- speed delay counter
  w8(BOX_ADDR + 0x5B, 0)        -- text speed = 0 (fastest)
  w8(BOX_ADDR + 0x62, 0)        -- default text speed = 0
  w8(BOX_ADDR + 0x54, 0xC1)     -- active (0x80) | instant (0x40) | typing (0x01)
end

L.on_frame(function(n)
  -- Step 1: cold-boot warp into RU04_00.DAT (opens a clean framed dialogue box immediately)
  if not warped then
    local mode = r8(0x80086455)
    local vm = r32(0x80086540)
    local sdata = r32(0x80087400)
    if mode == 0 and vm >= 0x80010000 and vm < 0x80200000 and sdata >= 0x80010000 and sdata < 0x80200000 then
      local sc = rstr(vm + 0x54, 31)
      if sc:upper():find("MAIN.DAT", 1, true) then
        seen_main = seen_main + 1
        if seen_main == 2 then
          wstr(0x80076C68, "\\SYSD.GRP\\MAIN.DAT")
          wstr(0x80076C88, "\x82\x53\x8f\xcd") -- ４章 -> RU04_00.DAT
          w8(sdata + 0x977, 0)
          w8(0x8008654D, 1)
          w8(vm + 0x194, 0)
          warped = true
          warp_frame = n
          L.log("VIEWER_WARP f=" .. n)
        end
      end
    end
    return
  end

  if not BOX_ADDR and not DEBUGGER and n >= warp_frame + 350 and (n % 15 == 0) then
    for a = 0x800A0000, 0x80180000, 4 do
      if r16(a + 0x74) == 289 and r16(a + 0x76) == 70 and r16(a + 0x34) == 296 and r16(a + 0x36) == 70 and r8(a + 0x63) == 1 and r8(a + 0x64) == 2 then
        local st = r8(a + 0x54)
        if st >= 0x80 then
          BOX_ADDR = a
          BOX_READY_FRAME = n + 10
          L.log(string.format("VIEWER_BOX_SCAN addr=0x%08X st=0x%02X frame=%d", BOX_ADDR, st, n))
          break
        end
      end
    end
  end

  if not BOX_ADDR or n < BOX_READY_FRAME then return end

  if state == "boot" then
    state = "load"
  end

  local function load_next(n)
    if idx > #STRINGS then
      L.log(string.format("VIEWER_DONE count=%d frame=%d", #STRINGS, n))
      state = "done"
      L.stop()
      return
    end
    local entry = STRINGS[idx]
    if not cur_pages then
      cur_pages = split_pages(entry.raw)
      page_idx = 1
      L.log("TEXT " .. (entry.hex or entry.id))
    end
    inject_page(cur_pages[page_idx])
    start_frame = n
    state = "wait"
  end

  if state == "load" then
    load_next(n)
  elseif state == "wait" then
    local st = r8(BOX_ADDR + 0x54)
    local low = st % 16
    local min_wait = NO_SHOTS and 1 or 2
    if (n >= start_frame + min_wait and low ~= 1) or n >= start_frame + 180 then
      if NO_SHOTS then
        local entry = STRINGS[idx]
        if n >= start_frame + 180 then
          L.log(string.format("TIMEOUT %s %d", entry.id, page_idx))
        end
        page_idx = page_idx + 1
        if page_idx > #cur_pages then
          cur_pages = nil
          idx = idx + 1
        end
        load_next(n)
      else
        present_frame = n + 2
        state = "present"
      end
    end
  elseif state == "present" and n >= present_frame then
    local entry = STRINGS[idx]
    local safe = entry.id:gsub("[^%w_%-]", "_")
    L.shot(string.format("s%04d_%s_p%02d.png", idx, safe, page_idx))
    L.log(string.format("CURSOR %s %d %d %d %d", safe, page_idx, r32(BOX_ADDR+0x50)%65536,
      r32(BOX_ADDR+0x52)%65536, r8(BOX_ADDR+0x63)))
    page_idx = page_idx + 1
    if page_idx > #cur_pages then
      cur_pages = nil
      idx = idx + 1
    end
    state = "load"
  end
end)
