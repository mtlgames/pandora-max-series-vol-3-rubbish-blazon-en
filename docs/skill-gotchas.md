# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `references/platform-ps1.md`: `emu.py --smoke --frames 900` can fail on a good PS1 disc: with the real BIOS this game stays black to about frame 1000. Shoot a timeline of the original (`--shot-every 100 --sheet`) and set the smoke frame from it.
- `references/pipeline.md` §Identity — Rubbish Blazon uses nonzero CD sector padding and repeated archive names. Preserve the padding on unchanged sizes and key edits by directory index.
- `references/pipeline.md` §Identity — the Pandora Box LZ encoder switches to long matches at distance 256 despite the decoder accepting a short match there. Greedy nearest with a 255-byte short window reproduces the EXE.
