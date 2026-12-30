# Pandora Max Series Vol. 3: Rubbish Blazon (PS1) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: the SKILL.md in the folder `python tools/skill.py` prints). `python -X utf8 tools/skill.py <script.py> ...` runs a skill script. Read its SKILL.md before ROM, text or QA work; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Hooks:    `git config core.hooksPath tools/hooks` (once per clone)
- Tools:    `python -X utf8 tools/skill.py fetch_emu.py pcsx` (also `psx-bios`, `mkpsxiso`, `armips`, `xdelta3`; `--version` pins)
- Build:    `python -X utf8 tools/build.py` -> `build/rubbish_blazon_en.bin` + `.cue` (checks the dump against `rom.sha1` first; `--identity` = no patches, must equal the dump)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Smoke:    `python -X utf8 tools/skill.py emu.py build/rubbish_blazon_en.cue --out work/qa/smoke --frames 2400 --smoke` (title logo; the original is black until ~frame 1000)
- States:   `python -X utf8 tools/skill.py scene_states.py regen tools/debug/scenes.tsv --rom build/rubbish_blazon_en.cue --warp tools/debug/warp.lua --out work/states --jobs 4 --resume --sav-cases "work/saves/case_*.mcd" --sav-route "1550 -;8 start;150 -;8 start;650 -;8 circle;600 -" --sav-flag 0x801DE4B0=0x06`
- Saves:    `python -X utf8 tools/debug/save.py make-cases` (or `inspect`/`edit`; layout in `tools/debug/save_layout.json`)
- Viewer:   `python -X utf8 tools/debug/view_strings.py --rom build/rubbish_blazon_en.cue --out work/qa/viewer --dat SYSD.GRP/RU01_00.DAT --limit 12 --sheet`
- Release:  `python -X utf8 tools/release.py --version X.Y` (phase 9 adds it; never publish without the user)

## Paths
- Original disc: `rom/Pandora Max Series Vol. 3 - Rubbish Blazon (Japan).bin/.cue` (SLPS-02637; gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Unpacked, never edited: `work/disc/tree/` + `layout.xml` (`tools/build.py` makes it).
- Emulator: this repo's own PCSX-Redux QA fork qa-3 in `tools/pcsx/`, BIOS `tools/bios/scph5500.bin`; mkpsxiso 2.30, armips 0.11.0, xdelta3 3.1.0 beside it (gitignored; URLs in each `SOURCE.txt`).
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Emulator runs queue for a machine-wide slot shared with other projects (8 at once): run them in the background; don't raise `EMU_SLOTS`.
- Sibling project, same series and developer: `../pandora-max-series-vol-1-dragon-knights-glorious-en` (read its `docs/re/`; never edit it from here).

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
