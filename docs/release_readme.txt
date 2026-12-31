Pandora Max Series Vol. 3: Rubbish Blazon — English Fan Translation v{VERSION}
===========================================================================

Unofficial English fan translation for PlayStation (SLPS-02637, Japan).
No game files or pre-patched disc images are distributed. You must supply
your own dump of the original Japanese disc.

Translation status
------------------
- Dialogue & story (Prologue, Chapters 1-4, Epilogue, Side Story, Gocha Chill,
  Roundtable, Developer Q&A, Quiz, Previews): Translated (100%)
- Menus, items, skills, battle UI, shops, save/load, encyclopedia, Convert:
  Translated (100%) with proportional VWF English font & auto word-wrap
- Name entry: Full Latin keyboard (A-Z, a-z, 0-9, punctuation)
- Graphics with text (title logo, menus, banners, SFX, galleries, teasers):
  Translated (589 redrawn graphics + 15 format copies)
- Opening & trailer movies (RBOP.STR, DKG.STR, RISUTORA.STR):
  Runtime English subtitle overlays drawn over the running FMV
- Ending songs & staff roll credits: Translated (100%)

Supported base disc (Redump, SLPS-02637)
----------------------------------------
Pandora Max Series Vol. 3 - Rubbish Blazon (Japan).bin
  {BASE}
Pandora Max Series Vol. 3 - Rubbish Blazon (Japan).cue
  SHA-1 9de137ee8bc0795688afee3c890c20a8d7080aca

Expected patched output
-----------------------
  {PATCHED}

How to apply the patch
----------------------
1. Use Delta Patcher (https://github.com/marco-calautti/DeltaPatcher) or
   xdelta3 on the command line:
     xdelta3 -d -s "Pandora Max Series Vol. 3 - Rubbish Blazon (Japan).bin" RubbishBlazon_EN_v{VERSION}.xdelta rubbish_blazon_en.bin
2. Create a matching rubbish_blazon_en.cue file beside rubbish_blazon_en.bin:
     FILE "rubbish_blazon_en.bin" BINARY
       TRACK 01 MODE2/2352
         INDEX 01 00:00:00
3. Boot the patched .cue from a cold boot. Do NOT load old Japanese savestates
   (savestates retain old code, pointers, and VRAM). In-game memory card saves
   are compatible, though names saved on a Japanese card remain as saved.

Testing & compatibility
-----------------------
- Verified via headless cold-boot QA tour (83 scenes, 98 contact sheets) and
  full chapter playtesting in PCSX-Redux (QA fork) with SCPH-5500 Japanese BIOS.
- Controls (Japanese PS1 layout): Circle = Confirm, Cross = Cancel,
  Triangle = Main Menu / Equipment Details, Start = Skip / Finish Name Entry.

Known issues & notes
--------------------
- Opening & trailer FMVs (RBOP.STR, DKG.STR, RISUTORA.STR): English subtitles
  are drawn over the running video while the original burnt-in Japanese lyrics
  and titles remain underneath, avoiding shipping >16 MB of re-encoded video
  footage in the patch.
- Illustration Gallery & background art: seven tiny handwritten fan-art notes,
  one tiny poster tagline, and lettering in five background drawings remain in
  Japanese because the lettering is too small to read even enlarged.
- Dynamic numbers (HP, EP, money, play time, counters) use the game's original
  bold fullwidth digit glyphs.

Credits & licence
-----------------
- Tools and English translation: MIT licence (source repository:
  https://github.com/mtlgames/pandora-max-series-vol-3-rubbish-blazon-en).
- Fonts: hand-drawn proportional 2bpp Latin font (project licence), plus
  Liberation Sans/Serif/Narrow, Kaushan Script, Knewave, Permanent Marker,
  Lilita One, Patrick Hand, and Anton for redrawn graphics and FMV subtitles
  (see docs/fonts.md in the repository for full font licences).
- This translation was made with extensive AI assistance (Claude by Anthropic).
  Bug reports and wording corrections are welcome on GitHub.
- Pandora Max Series Vol. 3: Rubbish Blazon is (c) Pandora Box. This project
  is unofficial and not affiliated with the rights holders. Do not share
  pre-patched discs.
