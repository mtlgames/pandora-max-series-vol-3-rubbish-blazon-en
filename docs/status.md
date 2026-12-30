# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insertion works and the English disc boots; the open parts are under Next.
- **Done:**
  - **Phase 0:** repo wired (hooks, `rom.sha1`, build, check), tools fetched, emulator selfcheck passes, identity build (`tools/build.py --identity`, `tests/test_build.py`) passes byte-for-byte.
  - **Phase 1 (Research and recon):** all subsystems reverse-engineered and verified in `docs/re/`:
    - Redump match confirmed (`SLPS-02637`, 2000-04-27, Pandora Box; no prior English fan translation exists).
    - Archive formats (`ROTENTRY.BIN`, `.GRP`/`.BIN`, `DATALINKER_V1.00` `.PCK`) and full cross-archive duplicate map (`docs/re/archives.md`).
    - Custom 3-stream Pandora Box LZSS format (`docs/re/compression.md`), verified on `SLPS_026.37` (self-extracting stub `0x80133DE4` -> `0x80010000..0x80086800`), `LBSM_O.LZ`, `.SFL`, `.Z32`, `.DIV`.
    - Native proportional 2bpp VWF font format (`FONT.GRP/*.BIN`, `0x80016DC0`, verified live in PCSX-Redux on the Convert screen) and `Krom2RawAdd` audit (fatal-error-only) (`docs/re/font.md`).
    - Text engine, Shift-JIS encoding, all 37 self-framing control codes (`0x00`–`0x24`), memory/overlay map (`0x801DE4B0`), and free-space candidates (`docs/re/text-engine.md`).
    - All text ranges & pointer formats (`.DAT` bytecode `03 <u32>`, EXE self-relocating offset tables `0x80022FB8`–`0x8002CCB3`, 21 overlays, `TITLE.TXT`/`ENEMYDAT.TXT`/`SL_NAME2.BIN`/`SUKI2.BIN`/`ED.BIN`, `LBSO`/`LBSS`) plus retail `SYSD.GRP/DBGMENU.DAT` (`docs/re/text-ranges.md`).
    - Graphics-text survey (`docs/re/graphics.md`): 1,091 UI/menu/title/world-map/minigame/gallery/omake/teaser PNGs decoded and inspected, official English world-map place names recorded in `glossary.md`, and all 12 `.STR` movies checked.
  - **Phase 2 (Debug tool):**
    - Cold-boot warp tool (`tools/debug/warp.lua`, `tools/debug/scenes.tsv`): warps from `MAIN.DAT` (`0x80076C68`/`0x80076C88` + `0x8008654D`, no `--debugger` needed) to **55 distinct scenes** covering Title, Convert, Name Entry, Save/Load, Prologue–Ch4, World Map, all 3 Towns, Shops & Weapon Synth, 2D Dungeon, Main Menu + all 6 submenus/entries, Battles + 3D command ring, Game Over, all 4 Minigames, Omake Hub/Theater/DKG/Info/Q&A, Sound Test, Concept & CG Galleries, Encyclopedia (Items/Skills 100% unlocked), Roundtable, Side Story, Gochachiru, all 3 game teasers, Staff Roll Credits, and Retail Debug Menu; includes opt-in `GOD`, `NOENC`, and `FAST` cheats.
    - PS1 memory-card save editor (`tools/debug/save.py`, `tools/debug/save_layout.json`, `tests/test_save.py`): decoded full `0x8006C990` PandoraBox950Sys self-describing save schema (`0xAEF` bytes), edits stage/location (`TITLE/FILELIST/LABEL.TXT`), money, party, stats, items, unlocks, custom names, playtime + PS1 MC directory XOR checksums; all 3 edited save cases (`case_tarta_mid`, `case_setima_max`, `case_custom_name`) pass cold-boot Continue load to 2D field (`0x801DE4B0=0x06`).
    - In-game string viewer (`tools/debug/string_viewer.lua`, `tools/debug/view_strings.py`): hooks `TextBox_Init` (`0x8001781C`) to inject arbitrary strings (`.DAT` or TSV) into the real dialogue box via scratch RAM (`0x801F8000`), renders multi-line VWF pages instantly, logs `TEXT <id>` for `textcover.py`, and generates 2× cropped dialogue contact sheets.
    - Full `scene_states.py regen` passed **58/58** (55 cold-boot states + proof shots in `work/states/`, 0 duplicate pictures, 3/3 edited saves) plus 6/6 string-viewer verification.
  - **Phase 3 (Identity build):**
    - `python -X utf8 tools/build.py --identity` rebuilt 34 archives, 208 nested bundles and 8 representative LZ streams, then compared the mastered BIN byte for byte with the dump. SHA-1 `04ec209d2cf6bddea46553bb8ade154843ec6af2`. Cold boot reached the title at frame 2400 (`work/qa/identity/final.png`).
    - The extended `--identity --all-lz` run also passed for all 2,703 known LZ streams (1,783 distinct), including every tile of type 2 DIV files. Type 1 DIV files pass through unchanged. `python -X utf8 tools/check.py` passed all 16 tests.
    - Reuse `tools/archives.py` for sector archives and DATALINKER bundles (index by directory position because names repeat), and `tools/pandora_lz.py` for EXE, overlay and graphics streams. See `docs/re/archives.md` and `docs/re/compression.md`.
  - **Phase 4 (Extract):**
    - `python -X utf8 tools/extract.py --check` passed against the original BIN. 38,457 text rows across 12 UTF-8 TSVs in `script/`, 175,317 data records in `work/extract/data.tsv`, 494 distinct sources at 717 locations. All 213,774 records roundtrip. `python -X utf8 tools/check.py` passed 20 tests.
    - See [extraction notes](re/extraction.md), [copy map](re/text-copies.tsv) and [source coverage](re/text-coverage.tsv). The additional scan of 3,978 distinct assets found only graphics and animation coincidences. No English has been inserted.
    - The TSV viewer now encodes named controls and splits at wait+newline for stills. Cold boot of the identity image displayed six RU01_00 rows in seven shots, inspected in `work/qa/extraction_pages/viewer_sheet.png`.
  - **Phase 5 (Engine spike and marker build):**
    - `python -X utf8 tools/marker.py --check` passed. `build/marker.cue` and BIN built at 03:32 Sydney time on 2026-12-31. BIN SHA-1 `1ec2c065c7407a06e639e5fe1be771516ec57380`. Title smoke passed at frame 2400. `python -X utf8 tools/check.py` passed 25 tests.
    - Single-byte printable ASCII uses the native VWF and all 21 external font copies. The fixed keyboard font is embedded in the EXE. Tested all printable glyphs, double spaces, the heart, input, two four-line pages and the live Convert slot number. The measured disc has no English translation yet.
    - 38,443 markers after excluding 14 layout records, 41,884 display contexts, 73 width groups. `boxes.py` found zero problems. 71 cold-boot routes including the real Q&A browser. See [marker notes](re/marker.md), [window budgets](boxes.tsv) and `work/qa/marker/` for the index, traces and shots. 55 groups link to native frames and 18 to in-game viewer measurements. The Japanese scan covers marked slots only.
  - **Phase 6 (Translate):**
    - All 38,457 rows are in English or kept as layout (`tools/batches.py check`: 0 problems). Every batch had a Codex review. After the harness's review of this phase, the 16 chapters were exported again with their branches marked (`tools/flow.py`) and reviewed as they read now: no Critical or Important finding is open, and every Minor one is applied or turned down with a reason in `docs/polish.md`. Any later change to a line makes its chapter's verdict stale: run `tools/review.py story` again. Each round finds new Minor wording points, some undoing the last round's, so none of the last round's 61 was applied. 16 of them are worth taking when their chapter is next edited: `grep "worth taking" docs/polish.md`.
    - Three lines where the original has a slip follow a corrected source (`AMENDED` in `tools/tlform.py`): two printed the hero's default name after a rename, one printed the hero's thought in Phorkyas's box. Checked in the game with a renamed hero (`tools/debug/warp.lua`, `HERO`/`NICK`/`FILE`/`LABEL`). The game never shows the ending's `SYSD_SUKI2_004E6`: no entry of the song's timing table points to it.
    - 589 redrawn pictures in `gfx/*.tsv` pass `tools/gfx.py check`, the 58 gallery sketches with handwriting included (`gfx/gallery.tsv`); 24 more rows are kept, already English or too small to read. Added to that are 15 copies in other formats (`tbl/gfx_copies.tsv`). The first survey had missed the `.ANI` and battle `.BIN` containers; see section E of [graphics](re/graphics.md).
    - The movie text is translated and timed in `tbl/*_subs.tsv` but not drawn yet (D9).
  - **Phase 7, already working:** `tools/build.py` inserts everything (`tools/insert.py` text, `tools/patches.py` files and pictures, `tools/latin.py` fonts, `tools/pandora_lz.py` optimal packing; the EXE has 4,320 bytes to spare). The build of 2026-12-31 has BIN SHA-1 `34073ec43d54d627bbae2e2685ea1053cee63006`; the title smoke and `tools/check.py` pass on it. 18 scenes were cold-booted and looked at on earlier builds, the other states in `work/states_en/` come from an earlier build.
- **Next (phase 7):**
  1. Fix the open bugs below.
  2. Name entry: `NAME.BIN` still has the kana grid, and its cells now show as hatched boxes. Give it a full Latin keyboard, upper and lower case.
  3. Draw the English over the three movies from `tbl/*_subs.tsv` (D9). `../pandora-max-series-vol-1-dragon-knights-glorious-en/docs/re/fmv.md` has the design for the same engine. The opening's burnt-in logo is Japanese too.
  4. Widen the time card to 128 px at x 96 (`docs/boxes.tsv`, `time-card`): the English is already wrapped for 124 px, the game still draws 64. Confirm the quiz question window (`quiz`, 240 px) in the game.
  5. Recheck the 18 layouts that were only measured in the viewer, with their real English.
  6. Add `tools/batches.py lint`, `tools/gfx.py check` and a check for bytes changed outside the known text and picture ranges to `tools/check.py`, then set the phase's `check` in `docs/status.json`.
- **Open bugs:**
  - Items menu: the first line reads "e Morlots" instead of "Use Items" (`OVERLAY_LBSM_O_005B4`, loaded at 91A8+91AC; state `work/states_en/menu_item.sstate`). It is the tail of another string, so something still reads an address that `tools/insert.py` gave away. Cause not confirmed: look for a second loader the extractor missed, then sweep all overlays for the same form.
  - Status screen: the left arrow covers the start of "Arts" at the bottom, and "To Next" touches the number's column (`menu_status.sstate`). Compare with the Japanese before moving anything.
- **Not verified:** keyboard input in the PCSX-Redux window (unattended run; scripted input works).
- **Waiting on the user:** nothing blocking.
  - When convenient: open `tools/pcsx/pcsx-redux.exe`, load the disc and check the keyboard moves the menus.
  - Handwriting: seven small fan drawings, the tagline of one 60x88 picture and the lettering in five backgrounds keep their Japanese because it is too small to read, even enlarged.
  - Movies (D9, an agent default you can change): the opening song and the two trailers keep their burnt-in Japanese, with English drawn over the picture. Replacing the video itself would put more than 16 MB of game footage in the patch.
