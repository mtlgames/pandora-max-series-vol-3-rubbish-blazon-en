# Pandora Max Series Vol. 3: Rubbish Blazon English translation

Unofficial English fan translation of **Pandora Max Series Vol. 3: Rubbish Blazon** (PlayStation, Pandora Box, 2000,
SLPS-02637): the source text, redrawn graphics, assembly patches, and tools that build the patch.

This repository holds no game data or pre-patched disc images; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a memory
card save (`.mcd`) or savestate helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue & story (Prologue, Ch. 1–4, Epilogue, Side Story, Gocha Chill, Roundtable, Q&A, Quiz, Previews) | Translated (100% — 38,443 strings verified, 0 leftover Japanese) |
| Menus, items, skills, battle UI, shops, save/load, encyclopedia, Convert | Translated (100%) with native proportional VWF English font & auto word-wrap |
| Name entry | Translated — full Latin keyboard (`A`–`Z`, `a`–`z`, `0`–`9`, punctuation) |
| Graphics with text (title logo, menus, banners, SFX, galleries, teasers) | Translated (589 redrawn pictures + 15 cross-format copies) |
| Opening & trailer movies (`RBOP.STR`, `DKG.STR`, `RISUTORA.STR`) | Runtime English subtitle overlays drawn over the running FMV |
| Ending songs & staff roll credits | Translated (100%) |

Progress and verification details: [docs/status.md](docs/status.md).

## Supported base disc (Redump)

Match your dump against [Redump (`SLPS-02637`)](http://redump.org/discs/quicksearch/SLPS-02637/) before patching:

| File | Size (bytes) | CRC32 | MD5 | SHA-1 |
|---|---:|---|---|---|
| `Pandora Max Series Vol. 3 - Rubbish Blazon (Japan).bin` | `518,830,032` | `63F80217` | `35f8f896a3ae6dd0c88d3cad89100023` | `04ec209d2cf6bddea46553bb8ade154843ec6af2` |
| `Pandora Max Series Vol. 3 - Rubbish Blazon (Japan).cue` | `124` | — | — | `9de137ee8bc0795688afee3c890c20a8d7080aca` |

## Applying a release patch

1. Patch your `.bin` with [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or `xdelta3`:
   ```sh
   xdelta3 -d -s "Pandora Max Series Vol. 3 - Rubbish Blazon (Japan).bin" RubbishBlazon_EN_v1.0.xdelta rubbish_blazon_en.bin
   ```
2. Place a matching `rubbish_blazon_en.cue` beside `rubbish_blazon_en.bin`:
   ```
   FILE "rubbish_blazon_en.bin" BINARY
     TRACK 01 MODE2/2352
       INDEX 01 00:00:00
   ```
3. **Always cold-boot the patched disc.** Do not load savestates taken on the Japanese disc (savestates carry old code,
   pointers, and VRAM).

Tested in **PCSX-Redux** (QA fork) with the Japanese `SCPH-5500` BIOS across an 83-scene headless visual QA tour and
chapter-by-chapter playtesting.

## Known issues

- **Movies (`RBOP.STR`, `DKG.STR`, `RISUTORA.STR`):** English subtitles are rendered dynamically over the running FMVs
  while the burnt-in Japanese lyrics/titles remain underneath, avoiding >16 MB of re-encoded video footage in the patch.
- **Tiny gallery/background handwriting:** seven small fan-art drawings in the Illustration Gallery, the tiny tagline
  under the `Catch!` poster logo, and lettering inside five background scenes keep their original Japanese because it is
  too small to read even enlarged.
- **Numeric counters:** dynamic numbers (HP, EP, money, timers, counters) use the game's original bold fullwidth digits.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `gfx/` | Redrawn graphics tables and source PNGs. |
| `tbl/` | Limits, graphic copy maps, and FMV subtitle timing tables. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain, MIPS assembly hooks (`latin.asm`, `name.asm`, `subs.asm`), lint, QA tour, release builder. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |

## Build your own patched disc

Needs Python 3.12+ with `pytest` and `Pillow`, Windows x64 for `mkpsxiso` and `armips` as wired here, and your own dump
of the Japanese game.

```sh
git clone https://github.com/mtlgames/pandora-max-series-vol-3-rubbish-blazon-en
cd pandora-max-series-vol-3-rubbish-blazon-en
git config core.hooksPath tools/hooks
# mkpsxiso 2.30 goes in tools/mkpsxiso/mkpsxiso-2.30-win64/
# armips 0.11.0 goes in tools/armips/armips.exe
# copy your verified dump (.bin + .cue) to rom/ (the build checks rom.sha1)
python -X utf8 tools/build.py    # -> build/rubbish_blazon_en.bin + .cue
python -X utf8 tools/check.py    # tests + text lint + graphics check
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Credits & licence

Tools and English translation: MIT. The original Japanese text in `script/` belongs to the game's rights holders and is
included only so the translation can be checked against it. Font licences are documented in [docs/fonts.md](docs/fonts.md).
This project is unofficial and not affiliated with Pandora Box. Do not share pre-patched discs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
