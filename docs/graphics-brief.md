# Graphics brief - Rubbish Blazon (PS1, 2000)

You redraw Japanese text drawn as graphics (menu plaques, buttons, banners, trailer captions, story cards) in English for a
fan patch. Work only on the groups named in your dispatch, one at a time in the order given, each finished before the next.
Do all the drawing yourself; no subagents. Read files over ~4 KB in parts; shell output over ~4 KB comes back cut.

## Read first
1. `work/gfx/<group>.txt` - your pictures: name, size, bits, `J` if a scanner saw Japanese (`-`: it saw none, but it misses
   small, stylised and kana-only text, so look yourself), PNG of the original, other places with the same picture.
   `python -X utf8 work/contact.py work/gfx/<group>_list.tsv <group>` makes numbered contact sheets `work/gfx/<group>_N.png`
   (42 pictures each; for small text add cell and grid sizes, `400 250 4 4`). Look at every sheet, then at each picture that has text.
2. `gfx/reused.tsv` - rows already done in the sibling game; `../pandora-max-series-vol-1-dragon-knights-glorious-en/tools/gfx_*.py`
   - worked examples of drawing scripts (plaques, buttons, brush shouts, animated letters) for the same engine. Read, never edit.
3. `tools/gfx.py` docstring - the columns and commands. `glossary.md` (names exactly as there), `docs/style-reference.md`,
   `docs/fonts.md` (only fonts under `fonts/`), `docs/re/graphics.md` (what each picture is for).

## How
- Write `gfx/<group>.tsv` with your file-write tool: the header line of `gfx/reused.tsv`, then one row per picture that has
  Japanese. Pictures without any get no row; say in your report how many you looked at. Tabs between columns, all ten columns,
  note never empty (`-`). `jp` holds the Japanese you read, `en` the English in full, `|` between lines.
- Simple captions (letters on a flat or transparent ground): fill font, size, fill, line, align and rects, then
  `python -X utf8 tools/gfx.py draw <group>`.
- Text over artwork, curved, tilted, coloured per letter or animated in pieces: leave font empty and write
  `tools/gfx_<group>.py`, which draws with PIL into `gfx/out/<group>/` (`from gfx import original, lettering, png, OUT`).
  Running it must rebuild every such picture. Restore the art behind the old text; no flat boxes.
- A picture that holds one letter or a few letters of a caption the game assembles or animates: work out the whole caption
  from the neighbours, then divide the English over the same pieces so that they read in order in the same places. Spare
  pieces become fully transparent; say so in note.
- `keep: <reason>` as note, and nothing drawn, only for: text already English, tiny unreadable texture, handwritten notes in
  the artist's sketches whose content the game also shows as text (say where). `keep` never means "too hard".
- The game's palette is fixed: `tools/gfx.py check` maps your colours to the nearest one the picture has. Look at the
  result, not at your PNG: `python -X utf8 tools/gfx.py sheet <group>` shows original and English as the game draws them.
  4-bit pictures have 16 colours; avoid gradients the palette lacks.

## Style
- Match the original's kind of lettering, colour, outline, placement and mood: serif for solemn cards, brush script for
  brushed shouts, heavy rounded letters for comic ones. One font and size per kind of label within a group.
- Fill the space the Japanese filled: captions are read on a 320x240 television. Letters at least 10 px high where the space allows.
- English must read as natural copy: trailer captions punchy, menu labels short and in full words, no abbreviations.
- Menu words: Items, Magic, Equipment, Status, Options, Skills, Arts, Dictionary, Fortune; luck: Great Luck, Good Luck, Fair
  Luck, Bad Luck, Terrible Luck; New Game, Continue, Load Game, Extras, Options; Yes, No.
- Release dates and prices in trailers are translated (`Coming January 20, 2000`, `1,980 yen`).

## Check
- `python -X utf8 tools/gfx.py check <group>` prints OK.
- Read the sheet for your group zoomed in (crop and enlarge parts with PIL): every letter readable, nothing left of the
  Japanese, nothing cut off at an edge, no stray pixels.

## You may write only
`gfx/<group>.tsv`, `gfx/out/<group>/`, `tools/gfx_<group>.py`, scratch files under `work/gfx/`. Not `tools/gfx.py`, the
glossary or another group's files. No emulator, no build, no commit.

## Report (your final message)
Per group: pictures looked at, rows drawn, rows kept and why, new terms (`JP<TAB>EN`), anything not solved, shared-code changes you need.
