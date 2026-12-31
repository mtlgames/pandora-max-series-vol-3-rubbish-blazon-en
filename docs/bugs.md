# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state.

## 2026-12-31 playtest - rubbish_blazon_en.cue sha1 6539503d616c
Evidence: `work/playtest/pt_prologue-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in v1.0 RC) step 0008 - text - Name Entry intro prompt - First line of the protagonist name entry prompt is missing/scrolled off the top of the short box so the box starts mid-sentence with "name." (compare with the taller 3-line Nickname intro prompt at step 0012 which displays cleanly) - "name. / (Press the O button.)" — shortened `SYSD_MAIN_0A944` to `"Enter the hero's name.[n](Press the [c4]○[c7] button.)"`, verified live in `work/qa/verify_playtest_fixes2/prologue_name_prompt/final.png`
- [x] (fixed in v1.0 RC) step 0029 - wording - Hilltop dialogue with Irisha - Nested quote inside double-quoted dialogue uses double quotes instead of single quotes - "\"That right hand, stuck out like it's saying, \"And now I'll cast a spell♪\"!\"" — changed inner quotes in `SYSD_RU01_00_0ADFC` to single quotes

## 2026-12-31 playtest - rubbish_blazon_en.cue sha1 6539503d616c
Evidence: `work/playtest/pt_ch1-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in v1.0 RC) step 0021 - text - Chapter 1 hill choice box ("So, what'll it be?") - Both choices wrap to 2 lines inside a 2-line choice box, causing choice 2 to overwrite choice 1 at the top of the box and pushing the second bullet gem below the bottom border; option 1 disappears completely, and confirming option 1 shows the cursor on choice 2's text while selecting choice 1 ("...Fine, I'll go see him.") - "Go see the Chief like a / good boy" overwritten by "Too much bother. Don't / go" — swept and widened all 47 overflowing VM choice boxes (`var[1]`) in-place via `vm_layout_patches()` in `tools/insert.py` (auto-centered by `160 - w/2`), verified in `tests/test_patch_ranges.py` and `work/qa/verify_playtest_fixes2/ch1_choice/sheet.png`
- [x] (fixed in v1.0 RC) step 0031 - text - Ifuree Village General Store signpost - Hard line break after "disc" combined with narrow scrolling popup wrapping leaves "disc" orphaned alone on its own line - "For weapon synthesis and / disc / creation, please try / elsewhere." — added explicit 170px signpost line breaks in `WORLDD_IFUREE_081DA`
- [x] (fixed in v1.0 RC) step 0032 - text - Ifuree Village location banner - "General Store" text is shifted right on the red ribbon banner, leaving empty space on the left while the final "e" spills over the right border onto the ribbon tail - "General Store" — swept and centered all 15 town location ribbons across `IFUREE.DAT`, `SETIMA.DAT`, and `TARTA.DAT` around ribbon center `x=80` in `tools/insert.py`
- [x] (fixed in v1.0 RC) step 0017 - wording - Chapter 1 hill dialogue (Alfred) - Nested double quotes used inside double-quoted dialogue instead of single quotes for the inner quote - "That right hand, stuck out like it's / saying, "And now I'll cast a spell♪"!" — fixed in `SYSD_RU01_00_0ADFC`

## 2026-12-31 playtest - rubbish_blazon_en.cue sha1 6539503d616c
Evidence: `work/playtest/pt_ch2-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in v1.0 RC) step 0032 - text - Pass of Kanwoo cottage (Female Phorkyas) - Line wraps mid-word before the trailing apostrophe in "Peepin' Tom!!", putting `' Tom!!` at the start of line 2 - `"Eeeeeek!! A Peepin /  ' Tom!! Somebodyyy! /  Heeelp meee!!"` — taught `tools/tlform.py` the engine's exact 16px VRAM alignment rule for `{style2}`/`{style3}` (`0x80017B54..0x80017E2C`), fixing all 56 styled lines across the game; verified live in `work/qa/verify_playtest_fixes2/ch2_peepin/sheet.png`
- [x] (fixed in v1.0 RC) step 0007 - wording - Chapter 2 opening dialogue (mountain path, Alfred) - Single-word orphan scroll-wait for `'em."` after line 3, and `'em."` is missing the 1-space hanging indent used on lines 2–3 - `"Yeah. There are some kinda weird /  monsters on Mt. Blama, and the /  stuff's supposed to work great on" -> "'em."` — tightened `SYSD_RU02_00_0A14A` to 3 lines with no orphan scroll-wait
- [x] (fixed in v1.0 RC) step 0002 - wording - Chapter 2 opening narration - Auto key-wait coin prompt pauses mid-noun-phrase (`in our`) right before the final three words (`search for Irisha.`) - `"The Dragon Fairy told us a Wing Dragon / had flown off toward Mt. Blama with a / black-haired girl on its back. So / that's where we headed next in our" -> "search for Irisha."` — tightened `SYSD_RU02_00_09FE4` to 4 lines with no mid-phrase pause
- [x] (fixed in v1.0 RC) step 0018 - wording - World map Tarta explanation (Phorkyas) - Single-word orphan scroll-wait (`govern` -> `itself!`) immediately before a mid-speech key-wait coin prompt - `"And Tarta, I will have you know, is /  the only town in our Kingdom of Kareil /  to have won the right to govern" -> " itself!"` — tightened `SYSD_RU02_00_0AB78` clause 1 to 3 lines with no orphan scroll-wait

## 2026-12-31 playtest - rubbish_blazon_en.cue sha1 6539503d616c
Evidence: `work/playtest/pt_ch3-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in v1.0 RC) step 0005 - text - Road to Setima (Chibi dialogue) - missing space after comma - "Pigyaa,Pigyaa!" — added trailing space to `SYSD_RU03_00_061A2`, verified live in `work/qa/verify_playtest_fixes2/ch3_pigyaa/sheet.png`
- [x] (fixed in v1.0 RC) step 0020 - text - Setima town narration - missing space after sweatdrop emote before next sentence - "I don't get a say in this[sweatdrop]Heeelp meee!" — added space after `；` in `SYSD_RD_3_30_08338` and swept all 4 other `；`+letter strings across `script/sysd.tsv`
- [x] (fixed in v1.0 RC) step 0001 - wording - Chapter 3 opening narration - button-wait pause placed mid-sentence right after "to", before "Setima, but..." - "And so, here we are, on our way to" [wait] "Setima, but..." — tightened `SYSD_RU03_00_05DF4` to 4 lines with no mid-sentence pause

## 2026-12-31 playtest - rubbish_blazon_en.cue sha1 6539503d616c
Evidence: `work/playtest/pt_ch4-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in v1.0 RC) step 0024 - text - Setima town map banner - location ribbon text is shifted far right with large empty space on the left and the final "p" touching/overlapping the ribbon's right border (uses the same fixed x-offset as the shorter "Abbey" banner at step 0026) - "Weapon Shop" — fixed via 15-ribbon centering sweep in `tools/insert.py`, verified live in `work/qa/verify_playtest_fixes2/setima_weapon_ribbon/f001720.png`
- [x] (fixed in v1.0 RC) step 0011 - wording - Setima opening cutscene - awkward orphan line break with inconsistent indentation (" I'm" sits alone on line 3 with a leading space, followed by flush-left "disowning hiiim!!" on line 4, though both easily fit on one line) - Alfred / "RAAAAAGH! My stupid brother!! /  I'm / disowning hiiim!!" — fixed via `{style2}` VRAM-alignment wrapping in `tools/tlform.py`

## 2026-12-31 playtest - rubbish_blazon_en.cue sha1 6539503d616c
Evidence: `work/playtest/pt_omake-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in v1.0 RC) step 0007-0008 - text - Information > Reader Mail Corner > Notes to the Pandora Editors - scroll indicator arrows overlap text on the right side of long lines (`"` overlapped by down arrow on step 0007; `ti` in `completion` overlapped by up arrow on step 0008) - `and I really love how the completion` / `much. Don't you agree, Keroppa?"` — narrowed `letters` group in `docs/boxes.tsv` from `288` to `256` px (matching JP original right margin), verified live in `work/qa/verify_playtest_fixes/omake_letters/f002060.png`
