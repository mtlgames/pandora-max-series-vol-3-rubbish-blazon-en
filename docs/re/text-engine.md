# Text Engine, Encoding, Control Codes & Memory Map

## Executable & RAM memory map — **verified**

- **Boot file:** `SLPS_026.37` (`217,088` bytes = `0x800` PS-X EXE header + `0x34800` payload loaded at `0x80100000`).
- **Self-extracting stub:** `PC0 = 0x80133DE4` decompresses `0x80100000..0x80133DE4` (`0x33DE4` bytes) to `0x8000FFF8..0x80086800` (`0x76808` bytes), then jumps to `*(0x8000FFFC) = 0x8001446C`.
- **Unpacked main EXE (`0x80010000..0x80086800`):**
  - Entry `0x8001446C`: clears BSS `0x80086610..0x8009E4AF`, sets `$gp = 0x80086430`, calls `main` at `0x80011F90`.
  - Global font slot array (`void* fonts[8]`): `0x8006C054`.
  - Character name pointer table (used by control codes `0x1B`–`0x1E`): `0x80076878`.
  - Heap / dynamic allocations (`malloc` `0x8001954C`, `free` `0x80019808`): starts at `0x8009E4B0` (confirmed by `0x8001E6F0` and live font load at `0x8010142C`).
  - **Overlay load address:** `0x801DE4B0` (uncompressed loader `0x8001E874`, LZ loader `0x8001E8B4`; largest unpacked overlay is `LBSM_O.LZ` = `0x163A8` bytes -> `0x801DE4B0..0x801F4858`).
  - Stack: `0x801FFF00` (`SYSTEM.CNF`).
- **Free space candidates (for Phase 5):**
  - In-EXE zero tail: `0x80086606..0x80086800` (`506` bytes; overlaps BSS clear start at `0x80086610` — verify before use!).
  - **Best option for code hooks / relocated EXE strings:** because `SLPS_026.37` is decompressed at boot, we can extend the unpacked EXE slightly past `0x80086800` only if we shift BSS/heap, OR — much safer — reuse space vacated by shrunk/relocated Japanese tables or unused debug error/kanji SDK routines (e.g. `0x8004FA4C`–`0x8004FF58` is unreferenced `KanjiFnt` helper code, >1 KB!), or place hooks in an unused region verified with `watch.lua` across the full tour.

## Text encoding — **verified**

- **Standard Shift-JIS (CP932)** everywhere on the disc (EXE, overlays, `.DAT` scripts, `SL_NAME2.BIN`, `TITLE.TXT`, `SUKI2.BIN`, `ED.BIN`, `LBSO`/`LBSS` files).
- **2-byte reader at `0x80017B70`–`0x80017D50`:**
  - `byte == 0x00`: end of string (pops sub-string return pointer `0x1C($s0)` if active, else ends text).
  - `0x01 <= byte <= 0x20`: **self-framing control code**! First byte `N` = payload length after it (total code length = `N + 1` bytes, verified in lookahead loop `0x80017CD8`–`0x80017CE4`). Dispatched by `0x80017204` on second byte `sub_op = byte[1]`.
  - `byte > 0x20`: **always reads 2 bytes** (`addiu $s1, $s1, 2` at `0x80017D50` and `0x80017CF8`) and looks up `(b0 << 8) | b1` in the font (`0x80016DC0`).
- **Implication for Phase 5 (Engine Spike):**
  - The renderer **already does full pixel-proportional VWF** (`advance = glyph[2] + char_spacing`) and pixel-based auto-wrapping (`0x80017D80`–`0x80017DA8`)!
  - Out of the box, 2-byte fullwidth Latin (`82 60`..`82 9A`, `82 4F`..`82 58`, `81 40`..) works with **zero code patches** simply by putting proportional English glyphs and narrow `bmp_width`/`advance_width` into `FONT.GRP/*.BIN` (and its copies).
  - **Recommended Phase 5 upgrade (single-byte ASCII hook):** hooking `0x80017B80` (main draw), `0x80017CC4` (kinsoku lookahead), and `0x80017F80` (glyph fetch) to treat `0x20..0x7E` as 1-byte ASCII (e.g. looked up as `(0x00 << 8) | ch` or mapped to `82xx`) halves English byte length, allowing in-place EXE/overlay strings and fixed-length name/save buffers to hold twice as many characters! Evaluate both options in Phase 5.

## Text control codes (37 sub-ops `0x00`–`0x24`) — **verified**

Disassembled directly from jump table `0x8001723C` (return-action jump table at `0x80017BCC`):

| Hex pattern | Sub-op | Args | Meaning |
|---|---:|---:|---|
| `01 00` | `0x00` | 0 | Suppress next kinsoku check (`0x43($s0) = 1`) |
| `02 01 N` | `0x01` | 1 | **Kinsoku / word-wrap lookahead (`N+1` glyphs)**: wraps early if next `N+1` glyphs exceed box width |
| `01 02` | `0x02` | 0 | Kinsoku lookahead (2 glyphs, equivalent to `02 01 01`) |
| `01 03` | `0x03` | 0 | **Push left-margin indent** to current X (used after `「`/`『` so wrapped lines align) |
| `01 04` | `0x04` | 0 | **Pop left-margin indent** (used after `」`/`』`) |
| `01 05` | `0x05` | 0 | Wait for button press + newline (`0x54($s0) = 0x83`) |
| `01 06` | `0x06` | 0 | Wait for button press + clear box (`0x54($s0) = 0x84`) |
| `01 07` | `0x07` | 0 | **Newline** (`\n`) |
| `01 08` | `0x08` | 0 | **Clear box** & reset cursor to `(left_margin, 0)` |
| `01 09` | `0x09` | 0 | Pause / wait (`0x54($s0) = 0x82`) |
| `01 0A` | `0x0A` | 0 | Set skip/instant flag `0x40` on `0x54($s0)` |
| `01 0B` | `0x0B` | 0 | Pause 1 text-speed beat |
| `02 0C C` | `0x0C` | 1 | Set text color/CLUT `C` (`0x7F` = restore default) |
| `02 0D F` | `0x0D` | 1 | Set font slot `F` (`0x7F` = restore default; `0xFF` = fallback) |
| `02 0E S` | `0x0E` | 1 | Set text speed `S` (`0x7F` = restore default) |
| `02 0F X` | `0x0F` | 1 | Set char spacing `X` px (`0x7F` = restore default) |
| `02 10 Y` | `0x10` | 1 | Set line spacing `Y` px (`0x7F` = restore default) |
| `01 11` / `01 12` | `0x11`/`0x12` | 0 | Style flag bit 0 ON / OFF (`0x4C($s0)`) |
| `01 13` / `01 14` | `0x13`/`0x14` | 0 | Style flag bit 2 ON / OFF |
| `01 15` / `01 16` | `0x15`/`0x16` | 0 | Style flag bit 3 ON / OFF |
| `02 17 W` | `0x17` | 1 | Print integer arg as space-padded `W`-digit fullwidth decimal |
| `02 18 W` | `0x18` | 1 | Print integer arg as zero-padded `W`-digit fullwidth decimal |
| `03 19 X Y` | `0x19` | 2 | Set cursor `(u8 X, u8 Y)` |
| `05 1A X16 Y16` | `0x1A` | 4 | Set cursor `(u16 X, u16 Y)` |
| `02 1B N` | `0x1B` | 1 | Insert character/player name `name_table[2*N]` (`0x80076878`; `N=0` = hero, default `アルフレッド`) |
| `01 1C` | `0x1C` | 0 | Insert character name `name_table[2*arg]` from arg list |
| `02 1D N` | `0x1D` | 1 | Insert character surname/variant `name_table[2*N+1]` (`N=0` = `カタルーシ`) |
| `01 1E` | `0x1E` | 0 | Insert character surname/variant `name_table[2*arg+1]` |
| `01 1F` | `0x1F` | 0 | Insert sub-string pointer from arg list (`*(0x18($s0))++`) |
| `02 20 DX` | `0x20` | 1 | Shift cursor X by signed `s8 DX` pixels |
| `02 21 DY` | `0x21` | 1 | Scroll text box Y by signed `s8 DY` pixels |
| `02 22 ??` | `0x22` | 1 | Auto-width decimal integer print (overwrites arg byte in RAM with digit count, then runs `0x17`) |
| `02 23 W` | `0x23` | 1 | Print integer arg as `W`-digit fullwidth hex |
| `03 24 A B` | `0x24` | 2 | Insert dynamic string from `0x8001A160(A, B, 0) + 1` |

Insertions (`0x1B`-`0x1F`, `0x24`) nest one level only: each stores its return address in `0x1C($s0)`, and `0x80017EA4` clears it. A name inside a string that itself came through `0x1F` returns to that string, and the outer message ends with it, its `{waitpage}` lost. Put the outer message's tail into the inner string (`SYSD_RD_0_11_12558`, verified with a renamed hero in `work/qa/rename_hp/`).

`0x80019E68(person, field)` points `name_table` at the typed name after name entry and on loading a save; before that it holds the defaults.

## Phase 7 overlay findings — **verified**

- **Writable `LBSM_O.LZ` runtime name buffers** (verified via PCSX-Redux write watchpoint on `0x801F4800` / `LBSM_O+0x0FD8` and live Items/Status screen check): `OVERLAY.GRP/LBSM_O.LZ` pools `0x1142C..0x11565` and `0x118E0..0x11A19` (`names` group, including the two `0x30`-byte full-name slots at `0x1155C..0x1158C` and `0x11A10..0x11A40`) are overwritten in RAM via `memcpy` at `LBSM_O+0x0FD8` when assembling party full names. They must stay in place and never release trailing zero slack to the string pool (`writable()` in `tools/insert.py`). Four `0x81 0x45` (`・`) joiner immediates sit at `0x0E74`/`0x0E90`, `0x0F04`/`0x0F20`, `0x0F94`/`0x0FB0`, and `0x1024`/`0x1040`; the Arts-tab `Details` X offset sits at `0x5E80`.
- **`NAME.BIN` name-entry routines** (loaded at `0x801DE4B0`; verified in `tools/name.asm`, live PCSX-Redux name-entry checks and `tests/test_patch_ranges.py`):
  - `0x801DF24C..0x801DF378` (file `0xD9C..0xEC8`): 6×24 two-byte character grid (`0x81 0x40` = skipped blank, `0x80 xx` = 9 px fixed ASCII cell, `0x01 0x07` row break).
  - `0x801DEB40` (file `0x690..0x6E4`): `trim(a0=buf)` — strips leading/trailing `81 40`, maps interior `81 40` to ASCII space, and packs `80 xx` cells to 1-byte ASCII before validation/`strcmp`.
  - `0x801DEE34` (file `0x984..0x9BC`): `non_empty(a0=buf)` — returns `1` if non-empty after `trim`, `-1` if empty.
  - `0x801DF0F0` (file `0xC40..0xC98`): `load(a0=src, a1=dst)` — expands NUL-terminated 1-byte ASCII (≤8 chars) into 8 two-byte edit cells (`0x80 xx` / `0x81 0x40` + `00 00`).
  - `0x801DF148` (file `0xC98..0xCD0`): `untrim(a0=buf)` — expands trimmed 1-byte ASCII back into 8 two-byte edit cells in place when the player chooses "No" to re-edit.
