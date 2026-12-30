# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [disc.md](disc.md) | disc files, Redump metadata, prior-work check, rebuild | **verified** (all files opened and mapped; identity rebuild verified) |
| [archives.md](archives.md) | `ROTENTRY.BIN`, `.GRP`/`.BIN`, `DATALINKER_V1.00` `.PCK`, duplicate-file map | **verified** (byte-identical rebuild of 34 archives and 208 bundles) |
| [compression.md](compression.md) | Pandora Box 3-stream LZSS format | **verified** (disassembled from `0x80133DE4` and recompressed EXE, `LBSM_O.LZ`, `.SFL`, `.Z32`, `.DIV` byte for byte) |
| [font.md](font.md) | `FONT.GRP/*.BIN` proportional 2bpp VWF format, all font copies, `Krom2RawAdd` audit | **verified** (disassembled `0x80016DC0`, 100% lead-size match, live PCSX-Redux breakpoint hit) |
| [text-engine.md](text-engine.md) | Shift-JIS reader, VWF layout, all 37 control codes (`0x00`–`0x24`), RAM/overlay/free-space map | **verified** (disassembled `0x8001446C`, `0x80017204`–`0x80017F70`, `0x8001E874`) |
| [text-ranges.md](text-ranges.md) | all text files, pointer formats (`.DAT` `03 <u32>`, EXE reloc tables, overlays, aux), `DBGMENU.DAT` | **verified** (100% string-pointer coverage checked on `BT_ITEM.DAT`, EXE tables & all 68 `SYSD.GRP` `.DAT`s) |
| [extraction.md](extraction.md) | Phase 4 inventories, exclusions, interior pointers and corrected counts | **verified** by `python -X utf8 tools/extract.py --check` on the original BIN |
| [marker.md](marker.md) | Phase 5 ASCII, embedded font, fixed slot writes and [window budgets](../boxes.tsv) | In-game ruler and native trace coverage documented separately |
| [graphics.md](graphics.md) | `.TIM`/`.FUS`/`.SFL`/`.Z32`/`.DIV` formats, static graphics-text survey, `.STR` FMV audit | **verified** (1,091 UI/bonus PNGs decoded & inspected; all 12 `.STR` files checked) |
