# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `references/platform-ps1.md`: `emu.py --smoke --frames 900` can fail on a good PS1 disc: with the real BIOS this game stays black to about frame 1000. Shoot a timeline of the original (`--shot-every 100 --sheet`) and set the smoke frame from it.
- `references/pipeline.md` §Identity — Rubbish Blazon uses nonzero CD sector padding and repeated archive names. Preserve the padding on unchanged sizes and key edits by directory index.
- `references/pipeline.md` §Identity — the Pandora Box LZ encoder switches to long matches at distance 256 despite the decoder accepting a short match there. Greedy nearest with a 255-byte short window reproduces the EXE.
- `references/pipeline.md` §Extract — Pandora Box VM opcode 03 also targets shared code after the last label in 13 maps. Split out those branches and allow 24-byte label names with no NUL.
- `references/pipeline.md` §Extract — an EXE offset array can retain offsets from a stripped 16-byte header. Check that the first target meets the pointer terminator and the others meet every four-zero string boundary.
- `references/emulator-qa.md` §Debug tool — replacing wait-and-scroll with a newline hid the top of long dialogue in stills. Take another viewer shot at the wait.
- `references/platform-ps1.md` — trace signed font slots as well as external fonts. Slot -1 has its own fixed 9px font in SLPS_026.37. Updating every archive font still left striped fallback cells on the keyboard.
- `references/emulator-qa.md` — `KEYS` is reserved by the driver. Use `BOX_KEYS` for extra inputs queued after a warp. An overlay flag alone also cannot distinguish the letters page from the Q&A screen.
- `references/platform-ps1.md` — watch for stores to the second byte of a Shift-JIS digit in text. Convert writes 50/51 at byte 9 in seven messages. A marker there changed to a literal P instead of slot 1.
- `references/graphics.md` §Survey — list every file extension on the disc and open one of each before calling the survey complete. This one read `.TIM` and `.DIV` only and missed the logo shine, the battle commands and 19 sound effects in `.ANI` and LZ-block `.BIN` files.
- `references/graphics.md` §Edit and re-import — a build that finds pictures by their bytes misses the same picture stored in another container (TIM against DIV). Compare the decoded pixels to list those copies.
- `references/pipeline.md` §Insert — zeros behind a string can be a variable, not padding: the pause menu keeps a debug-meter switch there, and text written over it drew garbage at the top of every menu. Use only the padding up to the next word.
- `references/platform-ps1.md` — a self-extracting EXE packed by a greedy LZ encoder leaves room: an optimal parse made the English EXE 4 KB smaller than the original stream, with no change to the stub.
- `references/platform-ps1.md` — overlay strings with `lui`/`addiu` refs can be writable runtime buffers (`LBSM_O` `memcpy`s full names into `0x1142C..0x11565`); pooling them as movable literals let a longer name overwrite the next menu label. Also scan `lui`+`addiu` pairs up to 40 instructions apart (`LBSG_O` splits two pairs by 13 and 33 instructions).
- `references/platform-ps1.md` — 2-byte cell name-entry overlays (`NAME.BIN`) need their loader to expand 1-byte ASCII defaults/saved names into 2-byte cells (`0x80 xx`/`0x81 0x40`) and their trim routine to pack cells back to 1-byte ASCII so `strcmp` checks and save data stay consistent.
