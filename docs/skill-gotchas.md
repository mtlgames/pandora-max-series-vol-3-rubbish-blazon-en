# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `references/platform-ps1.md`: `emu.py --smoke --frames 900` can fail on a good PS1 disc: with the real BIOS this game stays black to about frame 1000. Shoot a timeline of the original (`--shot-every 100 --sheet`) and set the smoke frame from it.
