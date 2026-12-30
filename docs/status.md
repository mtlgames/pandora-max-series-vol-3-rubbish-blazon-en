# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool: not started. Last build: unpatched, equal to the dump (2026-12-31).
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
- **Next:** phase 2 (Debug tool). Use `SYSD.GRP/DBGMENU.DAT` (retail debug menu with chapter/event warps and flag editor) and/or the script/overlay dispatcher (`0x80014410`, `0x8006986C`, `FILELIST.TXT`/`LABEL.TXT`) to build `tools/debug/warp.lua`, `tools/debug/scenes.tsv`, the string viewer, and a memory-card save editor, then run `scene_states.py regen` to exit 0.
- **Open bugs:** none.
- **Not verified:** keyboard input in the PCSX-Redux window (unattended run; scripted input works).
- **Waiting on the user:** nothing blocking.
  - When convenient: open `tools/pcsx/pcsx-redux.exe`, load the disc and check the keyboard moves the menus.
  - For phases 6–7 (non-blocking): `RBOP.STR` (32 MB opening song), `DKG.STR` (90 MB Vol. 1 trailer), and `RISUTORA.STR` (34 MB Vol. 5 trailer) have hard-burned Japanese text in video frames; full STR re-encoding would exceed `patchaudit.py`'s 16 MB `MAX_CARRY_MB` cap unless handled via runtime subtitle overlays or macroblock-only patching (or an owner waiver).
