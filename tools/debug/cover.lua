-- Live runtime text-coverage hook for Pandora Max Series Vol. 3: Rubbish Blazon.
-- Logs "TEXT <hex_id>" matching build/strings.tsv whenever TextBox_Init (0x8001781C) or the glyph draw loop
-- (0x80017D80) draws a string from the EXE, an active overlay, or the active VM .DAT script.
-- Requires --debugger.

local mem = PCSX.getMemPtr()
local function r8(a) return mem[a % 0x200000] end
local function r32(a)
  local o = a % 0x200000
  return mem[o] + mem[o+1]*256 + mem[o+2]*65536 + mem[o+3]*16777216
end
local function rstr(a, n)
  local o = a % 0x200000
  local t = {}
  for i = 0, (n or 47) do
    local b = mem[o + i]
    if b == 0 then break end
    t[#t+1] = string.char(b)
  end
  return table.concat(t)
end
local function hex8(a)
  local o = a % 0x200000
  return string.format("%02x%02x%02x%02x%02x%02x%02x%02x",
    mem[o], mem[o+1], mem[o+2], mem[o+3], mem[o+4], mem[o+5], mem[o+6], mem[o+7])
end

local MAP = dofile(ROOT .. "build/file_map.lua")
local seen = {}

local function emit(fidx, off)
  if fidx == nil or off < 0 or off >= 0x100000 then return end
  local key = fidx * 0x100000 + off
  if not seen[key] then
    seen[key] = true
    L.log(string.format("TEXT %08X", key))
  end
end

local function record_ptr(ptr)
  if ptr == nil then return end
  ptr = ptr % 0x100000000
  if ptr >= 0x80010000 and ptr < 0x80086800 then
    emit(0, ptr - 0x80010000)
    return
  end
  if ptr >= 0x801DE4B0 and ptr < 0x801F8000 then
    local fidx = MAP.ovl[hex8(0x801DE4B0)]
    if fidx then emit(fidx, ptr - 0x801DE4B0) end
    return
  end
  if ptr >= 0x8009E4B0 and ptr < 0x801DE4B0 then
    local vm = r32(0x80086540)
    if vm >= 0x80010000 and vm < 0x80200000 then
      local sc = rstr(vm + 0x54, 48):gsub("^\\", ""):gsub("\\", "/"):upper()
      local fidx = MAP.dat[sc]
      if fidx then
        for off = 0, 0x50, 4 do
          local base = r32(vm + off)
          if base >= 0x8009E4B0 and base <= ptr and (ptr - base) < 0x80000 then
            local tail = r32(base)
            if tail >= 0x10 and tail < 0x80000 and (ptr - base) < tail then
              emit(fidx, ptr - base)
              return
            end
          end
        end
      end
    end
  end
end

L.on_exec(0x8001781C, function()
  record_ptr(PCSX.getRegisters().GPR.n.a3)
end)

L.on_exec(0x80017D80, function()
  local s0 = PCSX.getRegisters().GPR.n.s0 % 0x100000000
  if s0 >= 0x80010000 and s0 < 0x80200000 then
    record_ptr(r32(s0 + 12))
  end
end)
