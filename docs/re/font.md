# Font & Glyph Format

The game uses a **native proportional (VWF) 2bpp font format** with per-glyph pixel widths and advance widths, loaded into up to 8 font slots at `0x8006C054` (array of 8 `void*` pointers in `SLPS_026.37`).

## Custom `.BIN` font format — **verified**

- **How verified:**
  1. Disassembled the glyph lookup routine `0x80016DC0` and character advance routine `0x80017D44–0x80017E8C` in unpacked `SLPS_026.37`.
  2. Verified `sum(4 * w)` matches the bitmap section length across **100% of lead-byte blocks** in `RBFONT.BIN` (37/37), `YKTFONT1.BIN` (7/7), and `ROLLFONT.BIN` (21/21).
  3. Rendered sample glyphs (`0x2121` = `!!` in `RBFONT.BIN`) directly to ASCII art from the 2bpp pixel data.
  4. Verified live in PCSX-Redux (`work/qa/re_boot/log.txt`): breakpoint at `0x80016DC0` hit with `font=0x8010142C`, `slot=0`, codes `0x8352 0x8393 0x836F 0x815B 0x8367` (`コンバート`) on the Convert screen.

### Binary layout

1. **Lead-byte table** (starting at offset `0x00`, 8 bytes per entry, terminated by `00 00 00 00 00 00 00 00`):
   - `u32 word0`: low byte = `lead_byte` (e.g. `0x21`, `0x4C`, `0x52`, `0x5F`, `0x81`–`0x9F`, `0xE0`–`0xEA`); upper 24 bits (`word0 >> 8`) = `index_table_offset` from start of font file.
   - `u32 bitmap_base_offset`: byte offset from start of font file to the first glyph's bitmap for this lead byte.
2. **Trail-byte / metric table** (at `index_table_offset`, 4 bytes per glyph, terminated by `00 00 00 00`):
   - `u8 trail_byte`: second byte of the 2-byte character code.
   - `u8 bmp_width`: stored glyph width in pixels (1..16). **Bitmap byte size = `bmp_width * 4` bytes** (`sll $t1, $t1, 2` at `0x80016E24`).
   - `u8 advance_width`: horizontal cursor advance in pixels (`lbu $t0, 2($s2)` at `0x80017DE4`), added to `char_spacing` (`0x63($s0)`).
   - `u8 height_minus_1`: glyph height minus 1 (`15` -> `16` pixels tall; `addiu $t0, 1` at `0x80017E3C`).
3. **Glyph bitmaps** (sequentially packed at `bitmap_base_offset`, advancing by `bmp_width * 4` bytes per glyph):
   - `bmp_width` pixels wide × `16` rows tall × 2 bits per pixel = `bmp_width * 32` bits = `bmp_width * 4` bytes.
   - Row-major bit-packed LSB-first (no per-row byte padding; read via bit-stream helper `0x80017190`):
     - `00` = transparent
     - `01` = outline / shadow
     - `10` = mid / anti-alias
     - `11` = fill (white/main ink)
   - If a code is missing in `font_slot`, `0x80017F70` retries `font_slot - 1` down to slot 0, and slot 0 falls back to a built-in glyph at `0x8006A90C`.

## Font files on disc — **verified**

| File | Primary location | Glyphs | Extra copies on disc | Role |
|---|---|---:|---|---|
| `RBFONT.BIN` | `FONT.GRP` (120,228 B) | 1,927 | `LBSC/LBSE/LBSG/LBSM/LBSO/LBSS.BIN` (119,240 B each) | Main game font (dialogue, menus, convert, battle, gallery, omake) |
| `DKGFONT.BIN` | `FONT.GRP` (124,936 B) | 2,001 | `DKGD.BIN` (124,520 B), `KINGM.BIN` (124,776 B) | Vol. 1 / bonus minigame font |
| `CHILLFNT.BIN` | `FONT.GRP` (77,008 B) | 1,260 | `LBSO.BIN` (76,308 B) | Stylized / omake / teaser font |
| `CTFONT.BIN` | `FONT.GRP` (68,884 B) | 1,120 | — | Catch teaser / alternate font |
| `YKTFONT0.BIN` | `FONT.GRP` (132,828 B) | 2,139 | `SYSDATA.GRP` (identical), `KINGM.BIN` (130,364 B) | Vol. 2 / system / minigame font |
| `YKTFONT1.BIN` | `FONT.GRP` (14,572 B) | 289 | `KINGM.BIN` (14,444 B) | Small kana/symbol font |
| `YKTFONT2.BIN` | `KINGM.BIN` (34,280 B) | — | — | King's minigame font |
| `ROLLFONT.BIN` | `FONT.GRP` (14,532 B) | 223 | — | Staff roll / credits font (all glyphs 15px wide) |
| `FONT.BIN` | `DKGD.BIN` (208,080 B) | — | — | Vol. 1 bonus demo font |

Note: `LBSE.BIN/WMFONT.TIM`, `LBSE.BIN/AREAFONT.TIM`, `LBSS.BIN/ESTFONT.TIM`, and `DKGD.BIN/LIFONT*.FUS` / `LAFONT.FUS` are TIM-based bitmap graphic fonts/labels (covered in `docs/re/graphics.md`).

## BIOS kanji font (`Krom2RawAdd`, `B0:51`) — **verified**

- Present in `SLPS_026.37` at `0x8004CACC` (standard PSX SDK `KanjiFntOpen`/`KanjiFntPrint` wrapper at `0x8004BBCC` -> `0x8004C298` -> `0x800490E0`).
- **Not used for normal gameplay.** Every caller of `0x800490E0` (`0x800142E0`, `0x80033D2C`, `0x80043798`, `0x80048DD0`, etc.) is a fatal disc/overlay/memory error handler (e.g. `0x80010264` `'よめませんでした'`). None of the 21 overlays call `Krom2RawAdd` or `KanjiFntPrint`.
- Still translate those fatal-error strings in the EXE (using ASCII or fullwidth Shift-JIS) so no Japanese remains in the binary.
