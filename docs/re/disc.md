# Disc

*Pandora Max Series Vol. 3: Rubbish Blazon* (`パンドラMAXシリーズVOL.3 ラビッシュブレイズン`), Sony PlayStation (NTSC-J), SLPS-02637.
- **Developer / Publisher:** Pandora Box
- **Release date:** 2000-04-27 (PS1 original); 2009-09-24 (Game Archives).
- **Prior fan translations / community RE:** None found (web searches across Romhacking.net, GitHub, and PS1 translation archives found no English patch or public Pandora Box `.GRP`/LZ tooling).
- **Redump match:** **verified** (`Pandora Max Series Vol. 3 - Rubbish Blazon (Japan)`, SLPS-02637; `.bin` `518,830,032` bytes, CRC-32 `63f80217`, MD5 `35f8f896a3ae6dd0c88d3cad89100023`, SHA-1 `04ec209d2cf6bddea46553bb8ade154843ec6af2`).

One Mode 2 data track. Boot file `SLPS_026.37` (`217,088` bytes, `STACK = 801fff00` in `SYSTEM.CNF`); everything else is in `RUBBISH/`.

- **verified** (`tests/test_build.py`): `dumpsxiso` + `mkpsxiso` 2.30 with no edits gives the dump back byte for byte, and an edited file reaches the image.
- **verified** (`work/qa/re_boot`, `work/re/str_check/RBOP_sheet.png`): boot timeline — black to ~frame 1000; memory card check (`SYSG.GRP/AP91*.DIV`) at 1000–1200; `PANDORA.STR` logo at 1320–1600; `RBOP.STR` opening movie from ~1700 with **hard-burned** Japanese lyric subtitles (`『好き好き勇者さま』`, `あなたはもう気づいているはず`, etc.); pressing Start reaches the Title Screen (`LBST.BIN/TITLESET.SFL`), and selecting New Game (`はじめから`) enters the Data Convert screen (`CONVERT`).

## File map (`RUBBISH/`) — **verified**

| File(s) in `RUBBISH/` | Size | Verified role |
|---|---:|---|
| `SLPS_026.37` (root) | 217,088 | Self-extracting PS-X EXE (Pandora Box LZ stub at `0x80133DE4` unpacks `0x76800`-byte main EXE to `0x80010000`, entry `0x8001446C`) |
| `ROTENTRY.BIN` | 1,284 | Master table of 49 `.GRP`/`.BIN`/`.STR`/`.XAD` entries with header sizes / sector counts (`docs/re/archives.md`) |
| `OVERLAY.GRP` | 550,912 | 21 code overlays loaded at `0x801DE4B0` (`LBSM_O.LZ` is LZ-compressed; rest raw) |
| `FONT.GRP` | 563,200 | 7 proportional 2bpp VWF Shift-JIS fonts (`RBFONT`, `DKGFONT`, `CHILLFNT`, `CTFONT`, `YKTFONT0/1`, `ROLLFONT`) |
| `SYSD.GRP` | 5,070,848 | 88 files: 68 story/system/staff/debug `.DAT` scripts, `FILELIST/LABEL/TITLE/ENEMYDAT.TXT`, `SUKI2.BIN`/`ED.BIN` karaoke lyrics, `BOOT/ENDING/SHOP/ROUTE/SISYA00–02.PCK` |
| `DSYSD.GRP` | 14,684,160 | 585 files: ~192 2D map/field `.DAT` scripts (`MF*.DAT`, `BT_ITEM.DAT`, `2DENEMY.DAT`, `MFLOAD.DAT`) + sprite animation `.DAT`s |
| `PACK.GRP` | 44,267,520 | 194 `DATALINKER_V1.00` `.PCK` map bundles (contain byte-identical copies of `DSYSD.GRP/MF*.DAT` + map `.DIV`/`.MSK`) |
| `DATA.GRP` | 118,784 | 54 files: `.LBL` label lists, small anim `.DAT`s, `DEFANI.DAT`, and `TABLE.PCK` (copy of `FILELIST/LABEL/TITLE.TXT`) |
| `SYSDATA.GRP` | 229,376 | 5 files: `SYSSE.VAB`, `WINDOW06.TIM`, `YKTFONT0.BIN`, `SL_NAME2.BIN` (save-slot location names), `LO080.TIM` |
| `WORLDD.GRP` | 890,880 | 21 files: 4 world/town `.PCK` bundles + 4 `.DAT` scripts (`KAREIRU/TARTA/SETIMA/IFUREE.DAT`) + `.INI`/anim `.DAT`s |
| `RUTALK.GRP` | 2,912,256 | 63 files: developer roundtable script `TALK.DAT`, portraits (`OKA_*`, `WAD_*`, `TG*`), `ZAHELP.TIM` |
| `DIC.GRP` | 1,058,816 | 82 monster `.TIM` sprites for the in-game encyclopedia (dictionary text is in `SYSD.GRP/DEC.DAT` + `ENEMYDAT.TXT` + `OVERLAY.GRP/DIC.BIN`) |
| `SYSG.GRP`, `RUWGRAPH.GRP` | 591,872 / 442,368 | Core UI/shop/menu/loading/world-map `.DIV`/`.TIM` graphics (`docs/re/graphics.md`) |
| `RUGRAPH.GRP`, `RUDGRAPH.GRP`, `TGRAPH.GRP` | 20.2 / 23.9 / 3.9 MB | Event CGs, backgrounds, portraits, map tiles, and sprite sheets (`.DIV`/`.MSK`/`.ANI`) |
| `BBG.GRP`, `BDAT.GRP`, `BEF.GRP`, `BEG.GRP` | 5.4 / 4.1 / 7.8 / 2.3 MB | Battle backgrounds, battle audio/data, effects, and enemy graphics |
| `RUSOUND.GRP`, `SYSSOUND.GRP`, `SISOUNDY.GRP` | 26.1 / 0.08 / 0.20 MB | Music and SFX (`.SEQ`/`.VAB`) |
| `LBST.BIN`, `LBSM.BIN`, `LBSE.BIN`, `LBSG.BIN`, `LBSC.BIN`, `LBSO.BIN`, `LBSS.BIN` | 0.8–5.5 MB each | `.GRP`-format archives for Title (`LBST`), Menu (`LBSM`), World Map (`LBSE`), Gallery CGs (`LBSG`), Minigames (`LBSC`), Omake/Info (`LBSO`), Concept Art Gallery (`LBSS`) — each includes font copies and `.TIM`/`.SFL`/`.FUS`/`.Z32` UI graphics |
| `KINGM.BIN` | 2,621,440 | `.GRP`-format archive for 15-Puzzle / Shuffle minigames (UI `.TIM`s + font copies) |
| `DKGD.BIN` | 8,042,496 | `.GRP`-format archive for Vol. 1 *DKG* / Vol. 4 *Catch!* / Vol. 5 *Risutora* / *Yami no Sanagi* bonus trailers & teaser cards |
| `SIGRAPHY.GRP`, `CATCH_Y.GRP`, `ONIDATA.GRP` | 0.64 / 2.53 / 0.95 MB | Teaser previews for Vol. 2 *Shisha no Yobu Yakata*, Vol. 4 *Catch!*, and *ONI Zero* (each with its own `.DAT` script + `.DIV` teaser cards) |
| `PANDORA.STR`, `RBOP.STR`, `MV00–07.STR`, `DKG.STR`, `RISUTORA.STR` | 1.9–89.9 MB | FMVs (`PANDORA` = logo, `MV00–07` = battle VFX, `RBOP` = opening song with burned-in JP subs, `DKG`/`RISUTORA` = trailers with burned-in JP text) |
| `ENDING.XAD` | 95,815,712 | XA audio streams (`sukifull.xa`, `edfull.xa`, etc.) |
