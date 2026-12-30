# Text Ranges & Pointer Formats

Complete inventory of all text-bearing files and pointer formats on the disc.

## 1. Compiled script `.DAT` files — **verified**

Used across the entire story, maps, world map, shops, quizzes, minigames, staff roll, and developer roundtable:

| Archive | Script `.DAT` files | Notes |
|---|---|---|
| `SYSD.GRP` | 68 `.DAT` files | `MAIN.DAT`, `STAFF.DAT`, `RU01_00–05`, `RU02–04_*`, `RD_0–9_*`, `TI01–05_*`, `TOWN.DAT`, `SHOP.DAT`, `QUIZ.DAT`, `TAIDAN.DAT`, `OUTSTORY.DAT`, `ENDING.DAT`, `CATCH_Y.DAT`, `CATCH_G.DAT`, `CA00_00.DAT`, `SISYA_Y.DAT`, `KAREIRU.DAT`, `BT_ITEM.DAT`, `DEC.DAT`, `DBGMENU.DAT`, `JIKKEN.DAT`, `FUNC*.DAT`, `KYARA.DAT` |
| `DSYSD.GRP` | ~192 `.DAT` files | All 2D field/dungeon map scripts (`MF*.DAT`), `MFLOAD.DAT`, `BT_ITEM.DAT`, `2DENEMY.DAT` (small 16–160 B `.DAT` files like `RUN*.DAT`/`WALK*.DAT`/`GIRL_*.DAT` are sprite animation tables, not scripts) |
| `PACK.GRP` | 190 `MF*.DAT` inside `MF*.PCK` | **100% byte-identical copies** of `DSYSD.GRP` map scripts — must stay in sync |
| `WORLDD.GRP` | 4 `.DAT` files | `KAREIRU.DAT`, `TARTA.DAT`, `SETIMA.DAT`, `IFUREE.DAT` |
| `RUTALK.GRP` | 1 `.DAT` file | `TALK.DAT` (developer roundtable / Zadankai bonus) |
| `CATCH_Y.GRP` | 1 `.DAT` file | `CATCH_Y.DAT` (Vol. 4 Catch teaser script) |
| `ONIDATA.GRP` | 1 `.DAT` file | `ONI.DAT` (minigame script) |

### Binary structure (verified on all 68 `SYSD.GRP` scripts and `DSYSD.GRP/BT_ITEM.DAT`)

- `0x00`: `u32 tail_off` — byte offset to the label table at the end of the file. Always satisfies `(file_size - tail_off - 4) % 32 == 0`.
- `0x04..0x0F`: 12 bytes of uninitialized compiler padding (ignore; preserve on roundtrip).
- `0x10..string_pool_start`: VM bytecode. **Every string reference is opcode `0x03` followed by a little-endian `u32 abs_file_offset`** pointing directly into the string pool (verified 100% coverage on `BT_ITEM.DAT`, e.g. `0x3F64`–`0x4028`).
  - Note: `SYSD.GRP/DEC.DAT` (in-game dictionary descriptions) uses `FF FF 03 <u32 abs_file_offset>` entries and has an empty label table (`tail_off = size - 4`).
- `string_pool_start..tail_off`: NUL-terminated (usually 4-byte `00 00 00 00` padded) Shift-JIS strings mixed with asset path strings (`\RUGRAPH.GRP\...`, `\RUSOUND.GRP\...`, label names) — **never translate asset paths or label names!**
- `tail_off..file_size-4`: label table of 32-byte records (`char name[24]`, `u16 f0`, `u16 f1`, `u32 bytecode_off`), terminated by `u32 0` at EOF.
- **Relocation:** Appending/rebuilding the string pool before `tail_off` and updating `u32[0]` (`tail_off`) + every `0x03 <u32>` pointer gives unlimited text space per script (bounded only by RAM load buffer size — check buffer cap in Phase 5).

## 2. Main executable (`SLPS_026.37`, unpacked `0x80010000..0x80086800`) — **verified**

| RAM Range | Contents | Pointer format |
|---|---|---|
| `0x80010054..0x80010C94` | Character names (`0x80010324..`), default hero name `アルフレッド`/`カタルーシ` (`0x8001045C`/`0x80010450`), system & fatal error messages | Direct `u32` pointers (e.g. `0x80076878` name table) + MIPS `lui`/`addiu` refs |
| `0x80021CC0..0x80021D81` | Short table (`雪のうさぎ`..) | Direct `u32` ptr table at `0x80021C54` |
| `0x800229F7..0x80022EDF` | Convert / Memory Card / system prompts (`はい`, `いいえ`, etc.) | MIPS `lui`/`addiu` refs |
| `0x80022FB8..0x8002CCB3` | **Items, weapons, armor, accessories, skills, spells, monsters & descriptions** (~2,300 strings!) | Self-relocating relative `u32` offset tables (`0x80022FB8`, `0x80027634`, `0x800294C8`, `0x80029BA8`, `0x8002AE28`, `0x8002C764`), converted to RAM pointers at boot by `0x80022EE0` |
| `0x8006C0B2..0x8006C98F` | CD-swap / Music CD synthesis / system UI strings | MIPS `lui`/`addiu` refs |

## 3. Code overlays (`OVERLAY.GRP`, loaded at `0x801DE4B0`) — **verified**

| Overlay | Size | Text range (file off) | Contents |
|---|---:|---|---|
| `BATTLE.BIN` | `0x118C4` | `0x08CD4..0x0F800` | Battle messages (~97 strings) |
| `DIC.BIN` | `0x13540` | `0x000DD..0x06A96` | Dictionary/encyclopedia UI headers (~17 strings) |
| `DKGD_O.BIN` | `0x0A1F0` | `0x00060..0x00EFE` | Vol. 1 bonus / Kurumada dialogue (~59 strings) |
| `KNGM_0.BIN` | `0x05C24` | `0x00234..0x00CD0` | King's minigame UI & prompts (~50 strings) |
| `LBSD_O.BIN` | `0x02F3C` | `0x0024C` | Dictionary error (`そんな辞書はありません！`) |
| `LBSE_O.BIN` | `0x060F4` | `0x006AC..0x007B0` | World map menu/labels (~12 strings) |
| `LBSG_O.BIN` | `0x0CDD4` | `0x004BC..0x03D40` | Gallery UI & character labels (~40 strings) |
| `LBSM_O.LZ` (also in `BOOT.PCK`) | `0x163A8` dec | `0x00004..0x119E0` | Main Menu (Status, Magic, Item, Equip, Skill, Option; ~43 strings) |
| `LBSO_O.BIN` | `0x0CB28` | `0x001F0..0x06014` | Omake / Extras / Illustration Contest Notice (~475 strings) |
| `NAME.BIN` | `0x012D0` | `0x00D9C..0x00FC7` | Name entry screen & character grid (~12 strings) |
| `MOVE2D.BIN`, `RECALL.BIN` | `0x95C4`, `0x5474` | `0x00020`, `0x0044C` | Error messages (1 string each) |

## 4. Other text files — **verified**

- `SYSD.GRP/TITLE.TXT` (`2,447` B, copy in `DATA.GRP/TABLE.PCK`): CRLF-delimited Shift-JIS chapter/event titles (137 lines, used for save/recall list).
- `SYSD.GRP/LABEL.TXT` (`1,931` B, copy in `DATA.GRP/TABLE.PCK`): internal script jump labels (keep labels intact, verify if any Japanese label names are displayed or only used for lookup!).
- `SYSD.GRP/ENEMYDAT.TXT` (`2,452` B): CSV `id,ShiftJIS_name,params...` (78 monsters, loaded by `DIC.BIN`).
- `SYSDATA.GRP/SL_NAME2.BIN` (`1,428` B): `u32 size`, `u32` offset table at `0x10..` -> NUL-terminated Shift-JIS save-slot chapter/location names (35 strings, note: Vol. 2 / Shisha save labels for Convert screen!).
- `SYSD.GRP/SUKI2.BIN` (`302,391` B) & `SYSD.GRP/ED.BIN` (`301,877` B): timed karaoke/lyrics files (`u32 xa_name_off` at `0x00`, timestamp/offset header at `0x04..0x170`/`0x1C0`, Shift-JIS lyrics with `01 08`/`01 07`/`02 0D` control codes; references `ending.xad\sukifull.xa` and `ending.xad\edfull.xa`).
- `LBSO.BIN`: `Q01–Q50.DAT` & `A01–A50.DAT` (single-string `APS_TEXT` / `u32 end_off` + `u32 str_off=0x14` Q&A files loaded by `LBSO_O.BIN`), plus `QDAT.DAT` (50 × 50 B fixed) and `ADAT.DAT` (50 × 230 B fixed).
- `LBSS.BIN`: `DKG01–30.DAT`, `RB01–68.DAT`, `YAKATA01–18.DAT` (single-string `APS_TEXT` gallery commentary files), plus `DDAT.DAT` (30 × 350 B), `SDAT.DAT` (18 × 350 B), `RDAT.DAT` (68 × 350 B).

## 5. Built-in debug menu (head start for Phase 2) — **verified**

`SYSD.GRP/DBGMENU.DAT` (`24,204` bytes, 153 labels, 254 strings) is a full developer debug menu still on the retail disc! It includes:
- `デバックジャンプ` (chapter/scene jump to `RU01_00–05`, `RD_1_11`, `RD_1_12`, etc. across Chapters 1–4);
- `いろいろフラグ立て` (story flag toggles);
- `街に行こう` (town warps);
- `プロアクションリプレイ` (cheat/stat editor);
- `実験` (`\SYSD.GRP\JIKKEN.DAT`).
Phase 2 can either hook/jump straight into `DBGMENU.DAT` or invoke the script loader (`MAIN.DAT` / `ADVMain.bin`) directly to warp to any script + label from `FILELIST.TXT`/`LABEL.TXT`!
