# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D3 and D5-D8 are the owner's standing answers, given in the run prompt before work started.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-31 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first) |
| D2 | 2026-12-31 | Romanization source for names | official, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons |
| D3 | 2026-12-31 | Credits | stay Japanese, translate | English |
| D4 | 2026-12-31 | Abbreviations | engine work first (default), abbreviate | Skill default, not asked: engine work first; abbreviate only as a flagged last resort |
| D5 | 2026-12-31 | Graphics text left in Japanese | none (default), list | None: translate titles, menus, banners and cards. The original Japanese logo stays only if there is no official English version |
| D6 | 2026-12-31 | Specs and plans | need approval, pre-approved | Pre-approved; keep going through checkpoints. Never `gh release create`, never change the repo's visibility |
| D7 | 2026-12-31 | Review agent | claude, codex, opencode, antigravity | codex, through the skill's `review_agent.py` |
| D8 | 2026-12-31 | Existing saves | use the user's, none | None provided; build the debug tool |
| D9 | 2026-12-31 | Burnt-in Japanese in the opening song and the two trailers (agent default under D5 and D6, same as Vol. 1; the user may change it) | English drawn over the running movie, re-encoded movies (patch over 16 MB of game footage), leave Japanese | English drawn over the running movie from `tbl/rbop_subs.tsv`, `tbl/dkg_subs.tsv` and `tbl/risutora_subs.tsv` |
| D10 | 2026-12-31 | The hero's name in developer interviews, sketch comments and sketches (agent default; the user may change it) | the typed name, Alfred | Alfred: the Japanese spells it out there and talks about the character, not the player. Story text always uses the typed name, also where the original had a slip (`AMENDED` in `tools/tlform.py`) |
| D11 | 2027-01-01 | Japanese still visible in v1.0: tiny handwriting (7 gallery fan drawings, 1 poster tagline, 5 background scenes) and the burnt-in text of the 3 movies (D9) | publish as is, redraw the handwriting first, re-encode the movies first | Publish as is; both stay listed as known issues in the READMEs |
| D12 | 2027-01-01 | Publishing v1.0 (D6 held it) | publish, hold | Publish: repo public on `mtlgames`, GitHub release v1.0, then free the disk |
