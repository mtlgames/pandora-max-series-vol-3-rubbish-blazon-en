# Archives & Container Formats

Every asset archive under `RUBBISH/` uses one of three clean, uncompressed directory formats.

## 1. `ROTENTRY.BIN` — **verified**

Master directory table (`1,284` bytes, `0x31` = 49 entries) mapping top-level `.GRP`, `.BIN`, `.STR`, and `.XAD` files in `RUBBISH/`.

- `0x00`: `u32 count` (`49`).
- `0x04 + i * 16`:
  - `u16 name_off` — offset to NUL-terminated ASCII filename in `ROTENTRY.BIN`.
  - `u16 flags` — `0x0000` for `.GRP`/`.BIN` archives; `0x0001` for `ENDING.XAD`; `0x0102`/`0x0103` for `.STR` streams.
  - `u32 lba_slot` — `0` on disc (filled at boot by the CD directory scan).
  - `u32 hdr_sz_or_sectors` — for `.GRP`/`.BIN` archives, equals the archive's `u32 hdr_size` field at offset 0 (used to read the directory header in one CD read); for `.STR`/`.XAD`, equals the file length in sectors (e.g. `PANDORA.STR` = `0x450` sectors × 2336 = `2,578,944` bytes).
  - `u32 ptr_slot` — `0` on disc (runtime pointer to cached header).
- Entries 0–33 are the 34 `.GRP` and `.BIN` archives; entries 34–47 are `ENDING.XAD` and the `.STR` movies (`ZAD.STR` and entry 48 `CAGRAPH.GRP` are leftover references not present on disc).
- **Important for builds:** Whenever an archive's directory header size changes (not needed if filenames stay the same), `ROTENTRY.BIN`'s `hdr_sz` must match.

## 2. `.GRP` and `LBS*.BIN` / `DKGD.BIN` / `KINGM.BIN` — **verified**

All 25 `.GRP` files and all 9 non-ROTENTRY `.BIN` archives (`DKGD.BIN`, `KINGM.BIN`, `LBSC.BIN`, `LBSE.BIN`, `LBSG.BIN`, `LBSM.BIN`, `LBSO.BIN`, `LBSS.BIN`, `LBST.BIN`) share the exact same sector-aligned archive format:

- `0x00`: `u32 hdr_size` — total byte length of the header (directory + string table).
- `0x04`: `u32 count` — number of member files.
- `0x08 + i * 12`:
  - `u16 name_off` — offset from file start to NUL-terminated ASCII filename.
  - `u16 hash_or_id` — 16-bit tag/checksum (verify if checked by loader; preserve unchanged when repacking).
  - `u32 size` — exact byte length of member file.
  - `u32 offset` — byte offset from archive start, always aligned to 2048-byte (`0x800`) CD sectors.
- `0x08 + count * 12 .. hdr_size`: NUL-terminated CP932 filenames. Most are ASCII, with exceptions such as `RUDGRAPH.GRP/MF158ｃ.DIV`.
- Payloads start at `align_up(hdr_size, 0x800)` and each file is padded to `0x800` bytes.

The phase 3 identity build reparses all 5,050 entries. Preserve header and sector padding byte for byte on unchanged sizes. The gaps often contain nonzero data. `tools/archives.py` uses directory indices because names repeat within `RUDGRAPH.GRP`, `RUGRAPH.GRP` and `SYSG.GRP`. Its `Archive.repack({index: payload})` updates sizes and offsets in directory order, keeping names, tags and header lengths intact.

## 3. `DATALINKER_V1.00` (`.PCK` bundles) — **verified**

Preload bundle container used in `PACK.GRP` (`194` map packs), `SYSD.GRP` (`BOOT.PCK`, `ENDING.PCK`, `SHOP.PCK`, `ROUTE.PCK`, `SISYA00–02.PCK`), `DATA.GRP` (`TABLE.PCK`), `WORLDD.GRP` (`KAREIRU/TARTA/SETIMA/IFUREE.PCK`), and `ONIDATA.GRP` (`ONI.PCK`).

- `0x00..0x0F`: ASCII magic `"DATALINKER_V1.00"`.
- `0x10`: `u32 count`.
- `0x14 + i * 12`:
  - `u32 name_off` — offset to NUL-terminated ASCII filename.
  - `u32 size` — exact byte length of member.
  - `u32 offset` — byte offset of member within the `.PCK` (packed tightly, not sector-aligned).
- `DATA.GRP/DEFANI.DAT` also uses `DATALINKER_V1.00`. Detect bundles by magic. The 208 bundles have 12,312 members, including 16 zero-length entries.

## 4. Duplicate files across archives — **verified**

The engine bundles preloaded copies of scripts, overlays, fonts, and UI textures inside `.PCK` and `LBS*.BIN` archives for faster CD reads. **Every patch step MUST update all copies** or stale Japanese will appear in-game:

| File | Copies on disc | Identical? |
|---|---|---|
| `MF*.DAT` (190 map scripts) | `DSYSD.GRP` and `PACK.GRP/MF*.PCK` | **100% identical** (0 differ) |
| `LBSM_O.LZ` (main menu overlay) | `OVERLAY.GRP` and `SYSD.GRP/BOOT.PCK` | **100% identical** |
| `MAIN.DAT` | `SYSD.GRP` and `SYSD.GRP/BOOT.PCK` | **100% identical** |
| `filelist.txt`, `label.txt`, `title.txt` | `SYSD.GRP` and `DATA.GRP/TABLE.PCK` | **100% identical** |
| `CATCH_Y.DAT` | `SYSD.GRP` and `CATCH_Y.GRP` | Same size `0x7D38` but 1,052 differing bytes. Patch separately. |
| `BT_ITEM.DAT` | `SYSD.GRP` (`0x5414`) and `DSYSD.GRP` (`0x54A8`) | **Differs** — patch both |
| `KAREIRU.DAT` | `SYSD.GRP` (`0x8244`) and `WORLDD.GRP` (`0x8314`) | **Differs** — patch both |
| `RBFONT.BIN` | `FONT.GRP` (`120,228` B) and `LBSC/LBSE/LBSG/LBSM/LBSO/LBSS.BIN` (`119,240` B each) | **Differs** between `FONT.GRP` and `LBS*.BIN` (the 6 `LBS*` copies are identical to each other) — patch all 7 |
| `DKGFONT.BIN` | `FONT.GRP` (`124,936`), `DKGD.BIN` (`124,520`), `KINGM.BIN` (`124,776`) | **Differs** — patch all 3 |
| `CHILLFNT.BIN` | `FONT.GRP` (`77,008`), `LBSO.BIN` (`76,308`) | **Differs** — patch both |
| `YKTFONT0.BIN` | `FONT.GRP` (`132,828`), `SYSDATA.GRP` (`132,828`, identical), `KINGM.BIN` (`130,364`) | Patch all 3 |
| `YKTFONT1.BIN` | `FONT.GRP` (`14,572`), `KINGM.BIN` (`14,444`) | Patch both |
| `TITLESET.SFL` / `TITLESET.FUS` | `LBST.BIN` | Same TIM set (compressed vs uncompressed) — patch both |
| `Window04/05/07.DIV`, `ber01/02.DIV` | `SYSG.GRP` and `SYSD.GRP/SHOP.PCK` | Patch both |
| `WMWIN00–10.DIV`, `WMISTART.DIV` | `RUWGRAPH.GRP` and `WORLDD.GRP/KAREIRU.PCK` | Patch both |
| `Ymoji00–24.DIV`, `Yyokoku*.DIV`, `sishalg.DIV` | `SYSD.GRP/SISYA00–02.PCK` and `SIGRAPHY.GRP` | Patch both |
| `QDAT.DAT`/`ADAT.DAT` vs `Q01–50.DAT`/`A01–50.DAT` | `LBSO.BIN` | The numbered paths occur in `LBSO_O.BIN`. No literal path for either aggregate. Both formats extracted. |
| `DDAT/SDAT/RDAT.DAT` vs `DKG*/RB*/YAKATA*.DAT` | `LBSS.BIN` | `LBSG_O.BIN` references both sets. See [extraction](extraction.md) before editing either. |
