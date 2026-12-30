# Translator brief - Rubbish Blazon (PS1, 2000)

You translate part of the Japanese script of Rubbish Blazon into English for a fan patch: a slapstick "fantasy comedy
RPG" about [Alfred], a lazy, girl-crazy would-be hero, and Phorkyas, the monster-faced swordsman he drags along.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself: no subagents, no machine translation, no scripts that generate text.
Read files over ~4 KB in parts (Read with offset/limit, about 50 lines at a time for batches); a whole read of a big
file may come back cut. Write scratch files only to work/tl/.

## Read first
1. `docs/style-reference.md` - character voices and example pairs. Match these voices.
2. `build/terms_<batch>.txt` - binding glossary rows for this batch (full table, with rulings at the top: `glossary.md`).
3. `docs/synopsis.md` - "Who is who", "Reveals", and the part your scripts belong to. Never give a reveal away early.
4. The reader's notes named in your dispatch (`docs/notes/<letter>.md`): the scenes of your scripts, and "Pitfalls" with
   ready solutions for puns, fragments and speakers. Its line numbers count lines of `work/read/*<script>.txt`, not ids. Its
   spellings and jokes are suggestions; the glossary and the style reference win.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>form<TAB>limit<TAB>Japanese`. Rows are in file order, which is mostly story order; branches follow
each other, so neighbouring rows may be alternatives.
- form `dialogue`, `narration`, `field`, `bonus-talk`: flowing text. The build wraps, pages, adds the outer quote marks,
  the speaker name and typing pauses. Write each as one natural paragraph. limit `~150` is the comfortable length in
  letters: up to ~20% over is fine, much longer only if the meaning needs it. No speaker = [Alfred]'s narration or thought.
- `choice`: what the player picks: one line, short, natural, consistent with the scene.
- every other form is a fixed field: limit `42/line x3` = letters per line and lines. The build wraps at that width.
  `title`: save/scene titles. `equipment`, `skill`, `enemy`, `party`: names, binding once in the glossary. `item-info`,
  `skill-info`: `DESCRIPTION[n]Skill: name / name`: skill names there must match the glossary.
- `(cont.)` after a speaker, or no closing sense: the entry is a fragment of a sentence that began in an earlier row or
  goes on in the next (a coloured item name or a heart is drawn between). Make the pieces read in sequence.
- Developer debug text is translated plainly and short.

## Tokens - copy exactly
- `[Alfred]` `[Surname]` `[Prill]`: names the game fills in. `[Al]` is the hero's short name (Irisha's pet name for him).
  `[Prill]`ちゃん -> `[Prill]-chan`. If the Japanese has the token, the English has it, the same number of times.
- `[str]`, `[num02]`, `[zer02]`, `[aut05]`: values the game fills in. Keep their order; no a/an before them, nothing glued
  on (no "[num02]th"), and phrase so that 1 works too.
- `[wait]`: key press, box cleared. `[pause]`: key press, text goes on in the same line (a beat before a punchline).
  Keep each, in the same place in the flow. Put a space after `[pause]` where the sentence needs one.
- `[page]`: key press, then a new line. Put it between sentences where a beat helps, or leave it out: the build pages.
- `[n]`: line break. In flowing text use it only where a break has meaning (a list, a poem, a sign).
- `[c6]...[/c]` or `[c6]...[c7]`: coloured words. Colour the matching English words. `[em]...[/em]`: wobbly shouted text.
- `[@X]`: speaker label inside an entry. Copy it exactly, Japanese included, without spaces around it.
- `{...}`: layout commands. Copy exactly, in order; `{xy:..}` moves the cursor, so each piece is its own label.
- `＠ ◇ ▽ ； ｜ ＿ ♪` in flowing text are little pictures: heart, sweat splash, sweat drop, sweat, anger vein, exasperated puff,
  note. Copy the same fullwidth character to the matching place in the English. Do not replace them with ASCII.
Quotation marks at the very start or end of a spoken entry are added by the build when the input shows none.
Inside a spoken line (the build adds the outer "...") write '...' for both 「 」 and 『 』; in narration, notices and
descriptions write "...". （ ） thoughts become ( ).

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`, `~`; besides it only the
pictures above and ○×△□☆★. No tabs or line breaks inside an entry. Fullwidth letters and digits become ASCII.
A silent line (`……`) is `...`.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run one line with `python -X utf8 tools/batches.py fit "text" --id <id>`.
If the glossary check is wrong for a line (a term used in another sense), reword so it holds, or report it as UNSURE.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt wordplay
  so the joke still lands (no translator notes). Comedy first: a joke that is only accurate is a failed line.
- Keep the speaker audible. JP register markers carry voice and must turn into English devices, not vanish (see the voice
  table). A line any speaker could have said is a mistake.
- Japanese leaves out subjects: work out who does what from the neighbours before writing "I", "you" or "he".
- Narration is [Alfred]'s, first person. Follow the Japanese: thoughts in the moment are present tense, recounted events past.
- Near-identical lines in different branches get identical wording where the Japanese is identical.
- Honorifics stay after names: -san, -kun, -chan, -sama. お父様/お兄ちゃん/お師匠様 etc. are translated (see glossary).
- Stretched sounds stay stretched at about half the length ("Whaaat!?"). Sound effects get an English form ("Whoosh!").
- Names and terms exactly as in the glossary. No abbreviations. If a one-line field can't hold the meaning, rephrase;
  if it still can't, keep the meaning and report `LONG: id`.
- ・・・ and … are `...`, ！？ is `!?`, 〜 and long dashes become stretched letters or `--`.
- Weight, looks and flirting jokes keep a light tone; keep the joke on [Alfred]'s vanity.

## Mistakes reviewers found in earlier batches
- (Vol. 1) A counter that can be 1: "[num02] orders" reads "1 orders". Phrase it so any number works ("Orders: [num02]").
- (Vol. 1) Clipped or headline English in titles and labels ("Monster King Is Here"). Write what an English game would print.
- (Vol. 1) Calques that name the action literally ("closes the eyes", "lazy air"). Say what happens.
- (Vol. 1) Jokes and made-up exclamations left in romaji. Give them an English joke.
- (Vol. 1) Dropping a detail to fit. Rephrase the whole line first.

## Consistency
Never edit `glossary.md` or `tools/`. For a recurring name or term not in it, pick a form, use it consistently, and
report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
