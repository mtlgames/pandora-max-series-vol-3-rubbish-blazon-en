# Playtester brief - Pandora Max Series Vol. 3: Rubbish Blazon

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test: `build/rubbish_blazon_en.cue`), PS1 BIOS (`tools/bios/scph5500.bin`), a session dir of your
  own, and a goal ("play through Chapter 1 opening and Cave of Delusion"). Optional: `--sav` (a stage save; preferred,
  it survives rebuilds) or `--state` to start near the scene. A savestate from an older build can show stale or
  garbled text: when the first screens of a `--state` start look wrong, say so instead of filing them.
- Turn budget (default 80 calls). Stop at the goal or the budget, whichever comes first.
- Genre notes from this file's last section, and `glossary.md` for names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 tools/skill.py play.py SESSION --rom build/rubbish_blazon_en.cue --bios tools/bios/scph5500.bin --wait 900
python -X utf8 tools/skill.py play.py SESSION circle                             # press Circle, wait 60 frames
python -X utf8 tools/skill.py play.py SESSION "right*45"                         # hold right 45 frames (walk)
python -X utf8 tools/skill.py play.py SESSION circle circle circle --gap 150 --every 50
python -X utf8 tools/skill.py play.py SESSION --back 2                           # undo 2 steps (wrong choice, stuck)
```
Each call prints one PNG path. Read that PNG, then decide the next press. Never read a PNG in the same batch of tool
calls as the command that makes it.
- One to four presses per call. Batch presses only on a screen you understand (e.g. advancing a dialogue cutscene or
  picking a known menu entry); on a new screen, press once and look.
- Typed text: if a box is still filling, call again with `--wait 60`. A press while text types often completes
  the page instead of advancing; check the next shot before pressing again.
- Long dialogue and cutscenes: batch `circle` presses with a `--gap` long enough for a page to type out (120–180
  frames), plus `--every 45` so no page goes unread (sheets of 12 frames each; read all of them). Size the batch to
  end inside the scene: extra presses run on into the next menu or choice and pick its default. Every page must be
  read in some shot; when one fell between shots, `--back 1` and replay with a smaller `--every`.
- Walking: hold a direction with `*FRAMES` and measure the speed on the first walk, then size later walks from it.
- `--back` then a replay reuses the step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try `cross`, `start`, `triangle`, then `--back` and
  take another path. Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut
  mid-word, a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes (Pandora Max Series Vol. 3: Rubbish Blazon, PS1 RPG/Adventure)
- **Controls:**
  - `circle`: Confirm / talk / advance dialogue / interact
  - `cross`: Cancel / back out of menu
  - `triangle`: Open Main Menu on 2D field/town/dungeon; show Equipment Details inside the Equip submenu
  - `start`: Skip opening logo/movie; jump to Finish/Confirm in Name Entry; pause in minigames
  - `select`: Toggle captions/help in Concept Art & CG Galleries
  - `up`, `down`, `left`, `right`: Move cursor, walk on 2D maps, rotate 3D battle command ring
- **Known standing non-bugs (do NOT report these):**
  - Dynamic integers (HP, EP, money, damage, play time, quiz/card counters) use the game's native bold fullwidth
    digits (`0`–`9`), identical to the Japanese original.
  - The manga sweatdrop/sniffle glyph (two angled droplets) is the original font's custom emote symbol.
  - In FMVs (`RBOP.STR`, `DKG.STR`, `RISUTORA.STR`), burnt-in Japanese lyrics/titles remain visible behind the
    English subtitle overlay (Decision D9); only report if the English subtitle is missing, unreadable, or cut off.
  - Tiny unreadable handwritten signatures on fan drawings in the Illustration Gallery stay Japanese.
- **What to exercise:**
  - Once per new menu, open each entry and back out; read every dialogue page.
  - In towns/shops/dungeons, talk to NPCs, check menus, try buying/equipping, fight at least one battle through
    victory/level-up if possible, and verify player/custom names render cleanly in dialogue and menus.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.sstate`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned (which button confirms, how menus behave), for the next playtester.
