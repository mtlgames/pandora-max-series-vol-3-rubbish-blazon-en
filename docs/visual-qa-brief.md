# Visual-QA reviewer brief - Pandora Max Series Vol. 3: Rubbish Blazon

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible (except the standing non-bugs below);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet;
- in FMVs (`RBOP.STR`, `DKG.STR`, `RISUTORA.STR`), burnt-in Japanese lyrics/titles remain visible underneath the
  English runtime subtitle overlay per Decision D9 (as long as the English subtitle is legible and not cut off);
- in the Illustration Gallery (`ILLUST.FUS`), tiny unreadable handwritten fan-art letters/signatures, and the tiny
  tagline under the English `Catch!` poster logo, are intentionally kept Japanese (too small to read even enlarged);
- in `stress_widest` / `stress_singular` saves, hero/nickname `WWWWWWWW` or `A`, money `9999999`/`1`, and `Lv 99`/`1`
  are intentional stress-test fixture inputs (flag only if they overflow, clip, or collide with labels/frames);
- the retail developer debug menu (`dbg_menu`) is a hidden retail menu included for QA completeness;
- the game's native manga sweatdrop/sniffle glyph (two angled droplets, e.g. in `ch1_sahagin` and `dic_girls`) is the
  original font's custom emote symbol, identical in JP;
- dynamic `{num}` integers (such as `100` dawa in `ch4_climax` and HP/EP/money/time digits) use the game's native
  bold fullwidth digit glyphs from `FONT.GRP`, identical in JP;
- frameless full-screen narration mode (e.g. `ch3_start` griffin narration) and the Vol. 2 teaser card `"Lost Woods"`
  (reused from Vol. 1) match the original game and glossary;
- in `dic_girls`, the place header uses `LBSG_O.BIN`'s 15-byte fixed-stride array, where `glossary.md` explicitly
  allows `"Delusion Cave"`;
- in `quiz`, warping directly to `QUIZ.DAT` renders the 4 yellow answer choices overlapping the white question box
  identically in the Japanese original (`tour_jp/quiz/sheet.png`), and `menu_item` / `stress_widest_items` together
  cover the Items submenu + full item list.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
