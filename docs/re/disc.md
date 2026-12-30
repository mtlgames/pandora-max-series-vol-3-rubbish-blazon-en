# Disc

One Mode 2 data track. Boot file `SLPS_026.37` (217088 bytes, `STACK = 801fff00` in SYSTEM.CNF); everything else is in
`RUBBISH/`.

- **verified** (`tests/test_build.py`): dumpsxiso + mkpsxiso 2.30 with no edits gives the dump back byte for byte
  (.bin SHA-1 `04ec209d2cf6bddea46553bb8ade154843ec6af2`), and an edited file reaches the image.
- **verified** (selfcheck shots, original disc): the attract movie has Japanese subtitles in the picture
  (あなたはもう気づいているはず); pressing Start reaches a CONVERT screen (データコンバートを終了してゲームを始めますか？
  はい / いいえ). Whether the subtitles are burned into the STR or drawn at run time is not checked.

- **verified** (timeline of the unpatched build, no input): black to about frame 1000; memory-card loading text in
  Japanese at 1000-1200 (NOW LOADING, then "incomplete LOADING" with no save on the card); Pandora Box logo at 1600;
  song title card 『好き好き勇者さま』 at 1700-1900; opening movie from 2000, with the title logo at 2400. The logo is in
  katakana (ラビッシュブレイズン) with a small line above it that is too small to read at that zoom: a graphics-text row
  for the phase-1 survey.

Sizes in bytes. Roles are **guesses from the names only**; phase 1 has to open each file.

| File in RUBBISH/ | Size | Guess |
|---|---|---|
| ROTENTRY.BIN | 1284 | table of entries into the archives (Vol. 1 has a 63708-byte file of the same name) |
| OVERLAY.GRP | 550912 | code overlays |
| FONT.GRP | 563200 | font |
| RUTALK.GRP | 2912256 | dialogue |
| DATA.GRP, SYSDATA.GRP | 118784, 229376 | data tables |
| DIC.GRP | 1058816 | in-game dictionary |
| PACK.GRP | 44267520 | packed files |
| RUGRAPH.GRP, RUDGRAPH.GRP, RUWGRAPH.GRP, TGRAPH.GRP | 20187136, 23869440, 442368, 3901440 | graphics |
| SYSD.GRP, DSYSD.GRP, SYSG.GRP | 5070848, 14684160, 591872 | system data and graphics |
| WORLDD.GRP | 890880 | world map |
| BBG.GRP, BDAT.GRP, BEF.GRP, BEG.GRP | 5359616, 4050944, 7788544, 2252800 | battle |
| RUSOUND.GRP, SYSSOUND.GRP, SISOUNDY.GRP | 26087424, 83968, 202752 | sound |
| SIGRAPHY.GRP, ONIDATA.GRP, CATCH_Y.GRP | 638976, 952320, 2527232 | minigames? |
| DKGD.BIN, KINGM.BIN | 8042496, 2621440 | unknown; DKGD.BIN is also a file name on Vol. 1's disc |
| LBSC/LBSE/LBSG/LBSM/LBSO/LBSS/LBST.BIN | 2002944, 837632, 5519360, 3571712, 2652160, 5085184, 931840 | unknown |
| MV00-MV07.STR | 0.9-7.2 MB each | movies |
| RBOP.STR | 32386304 | opening movie |
| PANDORA.STR, DKG.STR, RISUTORA.STR | 2578944, 89870592, 33731840 | company logo; probably trailers or movies for other Pandora Max games |
| ENDING.XAD | 95815712 | ending audio (XA) |
