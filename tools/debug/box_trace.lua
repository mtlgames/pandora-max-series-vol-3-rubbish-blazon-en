-- Record the actual wrap and backing widths when a glyph is about to draw.
local mem = PCSX.getMemPtr()
local function b(a) return mem[a % 0x200000] end
local function h(a) return b(a) + b(a+1)*256 end
local function w(a) return h(a) + h(a+2)*65536 end
local seen = {}
-- QA-only route into the otherwise unlinked Q&A browser. The info warp
-- loads the correct overlay and fonts before calling the entry point.
if QUESTIONS then
  L.on_frame(function(n)
    if n == 970 then
      local call = 0x0c000000 + (0x1de4b0 + 0xb85c) / 4
      for i=0,3 do mem[0x13570+i] = math.floor(call/256^i)%256 end
    end
  end)
end
if BOX_KEYS then
  L.on_frame(function(n)
    if n == 1000 then
      for key in BOX_KEYS:gmatch("%S+") do
        local delay = tonumber(key)
        if delay then L.press("-", delay)
        else L.press(key, 8) L.press("-", 30) end
      end
    end
  end)
end
if GLYPHS then
  L.on_exec(0x80016dc0, function()
    local g = PCSX.getRegisters().GPR.n
    local key = string.format("GLYPH %08X %04X %d %08X %08X",g.a0,g.a1,g.a2,w(g.a0),g.s1)
    if not seen[key] then L.log(key) seen[key] = true end
  end)
end
L.on_exec(0x80017D80, function()
  local g = PCSX.getRegisters().GPR.n
  local a = g.s0
  local ptr = w(a+12)
  local id = ""
  for i = 0, 19 do
    local v = b(ptr+i)
    id = id .. (v >= 32 and v <= 126 and string.char(v) or ".")
  end
  local detail = string.format("%08X %dx%d %dx%d sp=%d ld=%d %08X %s", a,
    h(a+0x74),h(a+0x76),h(a+0x34),h(a+0x36),b(a+0x63),b(a+0x64),ptr,id)
  if not seen[detail] then
    L.log("BOX " .. L.frame .. " " .. detail)
    seen[detail] = true
  end
end)
