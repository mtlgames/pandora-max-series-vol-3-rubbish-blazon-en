# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon: not started. Last build: unpatched, equal to the dump (2026-12-31).
- **Done:** phase 0: repo wired (hooks, `rom.sha1`, build, check), tools fetched, emulator selfcheck passes on the
  original disc (boot, scripted input, Lua), guard hook blocks the canary in-session. Disc unpack + repack is already
  byte-identical (`tools/build.py --identity`, `tests/test_build.py`).
- **Next:** phase 1. Start from `docs/re/disc.md`: decode `ROTENTRY.BIN` against the archives, then find the text
  encoding and `FONT.GRP` layout; check the Vol. 1 sibling repo's `docs/re/` for shared engine findings. Look for earlier
  English patches properly: one web search found none. Release date and publisher still need a source.
- **Open bugs:** none.
- **Not verified:** keyboard input in the PCSX-Redux window (unattended run; the test needs the desktop's focus; scripted
  input works); the dump's hash against Redump (.bin: 518830032 bytes, CRC-32 63f80217,
  MD5 35f8f896a3ae6dd0c88d3cad89100023).
- **Waiting on the user:** nothing blocking. When convenient: open `tools/pcsx/pcsx-redux.exe`, load the disc and check the
  keyboard moves the menus.
