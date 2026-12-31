# Graphics Formats & Graphics-Text Survey

Per Decision D5, all Japanese text drawn as graphics (titles, menus, banners, cards) is in scope for English redraws; the original katakana logo stays only if there is no official English version (note: `WM000.DIV` and `OPTIONB.DIV` use official English **"Rubbish Blazon"**; the title logo `TITLESET_1` already has **"Fantasy Comedy RPG"** above `ラビッシュブレイズン`).

## Image container formats — **verified**

- **`.TIM`:** Standard PS1 TIM (`10 00 00 00`, 4bpp/8bpp/16bpp).
- **`.FUS`:** Uncompressed sequence of one or more concatenated standard PS1 TIMs.
- **`.SFL` / `.Z32`:** Pandora Box LZ-compressed `.TIM` / `.FUS` (decompresses with the exact `SLPS_026.37` LZ algorithm in `docs/re/compression.md`; verified on `TITLESET.SFL == lz(TITLESET.FUS)`, `STA.SFL`, `AC00.Z32`, `GR002.Z32`).
- **`.DIV`:** Custom Pandora Box tiled image (`0x20`-byte header for single-tile images: `u16 w, u16 h, u16 n_img, u8 unk, u8 bpp_mode (0=4bpp, 1=8bpp, 2=16bpp), u32 data_sz, u32 (comp_type<<24)|uncomp_sz, u16 tw, u16 th, u16 tx, u16 ty, u32 data_off (0x20), u32 flags`). When `comp_type == 0`, raw pixels + CLUT follow; when `comp_type == 2`, a Pandora Box LZ stream starts at `0x20` (with its own `u32 uncomp_sz`) and the 32-byte (4bpp) or 512-byte (8bpp) CLUT sits at the end of the file. Verified across 900+ decoded `.DIV` files.

### 16-bit and MDEC DIV files

Byte `+7` is the depth (0 = 4, 1 = 8, 2 = 16 bits a pixel, no palette) and byte `+0x0F` the packing (0 raw, 1 MDEC, 2 LZ). `tools/gfx.py` reads and writes every kind except MDEC (`tests/test_gfx.py`). Twelve 16-bit pictures were viewed: only `ONIDATA.GRP/ONI.PCK/dummy.DIV` (`70万本`) holds text. The eight MDEC files (`SIGRAPHY.GRP/YB07, 10, 19, 22, 23, 26, 27, 32`, four of them also in `SYSD.GRP/SISYA0?.PCK`) are photographic backgrounds of the Vol. 2 trailer; that project's `docs/re/compression.md` checked them and found no text.

### Multi-tile DIV files

For type 2, read the tile count at `+4` and the end of compressed data at `+8`. Each 16-byte record starting at `+0x10` holds `u16 width, height, x, y`, then `u32 offset, flags`. Each tile is a separate LZ stream. Its end is the next tile offset or the end at `+8` for the last tile. Preserve everything after that point. The uncompressed size at `+0x0C` (low 24 bits) describes the first tile only. Verified the dimensions against 2,512 stream headers in 2,199 files, including preloads. Type 1 DIV files are outside this LZ format and pass through unchanged.

## Graphics-text survey (Phase 1 static sweep + boot tour) — **verified**

Every UI/system/title/menu/minigame/bonus archive (`SYSG.GRP`, `SYSDATA.GRP`, `RUWGRAPH.GRP`, `LBST.BIN`, `LBSM.BIN`, `LBSE.BIN`, `LBSC.BIN`, `LBSO.BIN`, `LBSS.BIN`, `KINGM.BIN`, `DKGD.BIN`, `RUTALK.GRP`, `SIGRAPHY.GRP`, `CATCH_Y.GRP`, `ONIDATA.GRP`, `SYSD.GRP/*.PCK`, `WORLDD.GRP/KAREIRU.PCK`, `RUGRAPH.GRP` UI subset) was unpacked, decoded to PNGs (1,091 PNGs), and inspected via contact sheets and OCR (`ocr_jp.py`).

### A. Core gameplay, title, menus, shops & world map (High Priority)

| Element / Screen | Source archive & file(s) | Copies to keep in sync | Japanese text observed | Format |
|---|---|---|---|---|
| Title logo | `LBST.BIN/TITLESET.SFL` (`_1`) | `LBST.BIN/TITLESET.FUS` | `ラビッシュブレイズン` (under `Fantasy Comedy RPG`) | LZ TIM / TIM |
| Title menu planks | `LBST.BIN/TITLESET.SFL` (`_4`) | `LBST.BIN/TITLESET.FUS` | `はじめから / つづきから / データロード / おまけ / オプション` | LZ TIM / TIM |
| Memory card load screens | `SYSG.GRP/AP91.DIV`, `AP91_00.DIV`, `AP91_02.DIV` | — | `スロット1をチェック中です / メモリーカードを抜き差ししないで下さい`, `ロードが終了しました`, `ロードできませんでした` | `.DIV` |
| Now Loading banner | `SYSG.GRP/NOWLOAD.DIV` | — | `Now Loading... / 現在読み込み中` | `.DIV` |
| Save point passed tag | `SYSG.GRP/SBHELP.DIV` | — | `セーブポイント通過` | `.DIV` |
| Missing-image debug warning | `SYSG.GRP/WARNING.TIM` | — | `Warning!! 画像欠落 原因・画像が無い。・メモリが無い。` | `.TIM` |
| Main menu vertical strip & icons | `LBSM.BIN/STA.SFL` (`_2`, `_5`..`_12`), `STA2.SFL`, `STA3.FUS` | — | `メニュー / アイテム / 魔法 / 装備 / ステータス / オプション / スキル / 技 / 謎 / 辞典 / ?`, `□ボタンで装備品の整頓`, `運勢`, `大吉/中吉/小吉/凶/大凶` | LZ TIM / FUS |
| Main menu / Dictionary header plaques | `SYSG.GRP/AP50–56.DIV`, `AP67–71.DIV` | — | `メニュー`, `ステータス`, `スキル`, `技`, `魔法`, `アイテム`, `装備`, `辞典目次`, `モンスター辞典`, `女の子リスト`, `オプション`, `運勢` | `.DIV` |
| Fortune badges | `SYSG.GRP/AP72_00–04.DIV` | `LBSM.BIN/STA.SFL` | `大吉`, `中吉`, `小吉`, `凶`, `大凶` | `.DIV` / LZ TIM |
| Complete stamp | `SYSG.GRP/COMPLETE.DIV` | — | `(カンペキ)` | `.DIV` |
| Options menu labels | `LBSM.BIN/OPTION.SFL` (`_0.._8`) | — | `サウンド / 振動設定 / 音量 / メッセージ速度 / ウィンドウ / 決定`, `ステレオ / モノラル`, `通常 / 半透明`, `早 / 普 / 遅`, `選択肢色変更 / ON / OFF` | LZ TIM |
| Menu wallpaper / small logo banners | `LBSM.BIN/WALLP.TIM`, `BANAR.TIM`, `TW.TIM` | — | `ラビッシュブレイズン` logo variants | `.TIM` |
| Shop buy/sell/confirm windows | `SYSG.GRP/WINDOW04.DIV`, `WINDOW05.DIV`, `WINDOW07.DIV` | `SYSD.GRP/SHOP.PCK`, `LBSC.BIN/WINDOW05.TIM` | `いくつ買いますか？ / 所持数 合計 所持金`, `これでいいですか？ / はい / いいえ`, `いくつ売りますか？ / 所持数 合計 所持金` | `.DIV` / `.TIM` |
| World map location banners (11) | `RUWGRAPH.GRP/WMWIN00–10.DIV` (`WMWIN.DIV` = blank template!) | `WORLDD.GRP/KAREIRU.PCK` | `イフレー村`, `迷いの洞窟`, `ケイレーズの森`, `カンウーの峠`, `タータの街`, `呪われた水路`, `セティマの街`, `ブレーマ山`, `断崖絶壁`, `伯爵別邸`, `伯爵邸` (`WMWIN10`) | `.DIV` |
| World map save hint | `RUWGRAPH.GRP/WMISTART.DIV` | `WORLDD.GRP/KAREIRU.PCK` | `STARTボタンでセーブ` | `.DIV` |
| World map character callout bubbles | `LBSE.BIN/VOICE.TIM` | — | `よっしゃー！！`, `どこへ行くんですの〜？`, `お出かけかしら？`, `どこへ行く！` | `.TIM` |

### B. Omake / Extras, Gallery, Minigames & Roundtable

| Element / Screen | Source archive & file(s) | Copies to keep in sync | Japanese text observed | Format |
|---|---|---|---|---|
| Omake main menu icons | `LBSO.BIN/APSERIES.SFL` (`_0.._11`) | — | `外伝`, `予告`, `ごちゃちる チルちゃん、遭難するの巻`, `設定資料集`, `辞典`, `座談会` (`Information`, `Sound Test`, `MINI GAMES`, `GALLERY` already English) | LZ TIM |
| Information corner headers & buttons | `LBSO.BIN/INFOICON.SFL` (`_0.._16`), `INFOMAIN.TIM`, `RIN000–011.TIM` | — | `ラビッシュブレイズンインフォメーション`, `イベント情報`, `おたよりコーナー`, `募集告知`, `応募の決まり`, `「死者の呼ぶ館」ご購入の皆様へ`, `「死者の呼ぶ館」ヒント集`, `パンドラ編集部への伝言板`, `イラストギャラリー`, `ドラゴンナイツ ヒントコーナー`, `マイちゃんを探せ！`, `あなたのまわりの変わりモノ`, `なんでも自慢！`, `こんなコーナー希望！` | LZ TIM / `.TIM` |
| Trailer selection posters | `LBSO.BIN/YOKOKUP.FUS` (`_0.._15`) | — | `死者の呼ぶ館`, `Catch! ~気持ちセンセーション~`, `リストラの朝`, `闇の蛹`, `特報 んも/にい/さん` | `.FUS` |
| Concept-art gallery menu titles | `LBSS.BIN/ESTFONT.TIM` | — | `設定資料集 / ドラゴンナイツ・グロリアス / 死者の呼ぶ館 / ラビッシュ ブレイズン / ？？？？？？？` | `.TIM` |
| Minigame collection menu | `LBSC.BIN/MGMENU.SFL` (`_0.._20`), `AP79–81.TIM` | `LBSC.BIN/MGMENU.FUS` | `ミニゲーム集`, `15パズル`, `シャッフル・ゲーム`, `パズル追加！`, `脱出！` | LZ TIM / `.TIM` |
| 15-Puzzle / Shuffle minigame UI | `KINGM.BIN/CURVIEW.TIM`, `KAN.TIM`, `KMICON.TIM`, `STB.TIM`, `STOP.TIM`, `15GRA24–27.TIM` | `LBSC.BIN/15GRA24–27.TIM` | `カーソル`, `完成！！`, `SELECT/GO!/1枚/2枚`, `STARTボタンで説明画面をスキップします`, `そこまで！ / GAME OVER`, small title logos on puzzle pictures | `.TIM` |
| Developer roundtable help bar | `RUTALK.GRP/ZAHELP.TIM` | — | `STARTボタンで終了 / □ボタンでメッセージ消去` | `.TIM` |

### C. Bonus teaser previews for other Pandora Max Series titles

| Teaser | Source archive & file(s) | Copies to keep in sync | Japanese text observed | Format |
|---|---|---|---|---|
| Vol. 2 *Shisha no Yobu Yakata* preview | `SYSD.GRP/SISYA00–02.PCK` (`Ymoji00–24.DIV`, `Yyokoku0–3.DIV`, `sishalg.DIV`) | `SIGRAPHY.GRP`, `RUGRAPH.GRP/YMOJI24.DIV` | 25 Japanese teaser title cards (`迷いの森`, `恐怖`, `苦痛`, `常世`, `絶賛発売中`, `標準価格1,980円`, logo) | `.DIV` |
| Vol. 4 *Catch!* preview | `CATCH_Y.GRP` (`CYOKOKU*`, `CYOKO*`, `CYOKC*`, `CATCH.DIV`), `LBSM.BIN` (`CA/CA2/CK01–05/KIMO.TIM`) | `DKGD.BIN` (`CYOKOKU*`, `CATCH.TIM`) | `近日発売`, Japanese comic-style tagline cards, preview screenshots with JP dialogue | `.DIV` / `.TIM` |
| Vol. 5 *Risutora no Asa* & *Yami no Sanagi* previews | `DKGD.BIN` (`LIFONT*.FUS`, `LAFONT.FUS`, `TIT.TIM`, `TITL.TIM`, `Y0000–12.TIM`, `MS_0–3.TIM`, `YAM_0–5.TIM`) | — | Full-screen teaser title cards (`政治が悪い`, `ニッポンが悪い`, `リストラの朝`, `闇の蛹`, `私は、誰だ…`, `ここは、どこだ…`, etc.) | `.FUS` / `.TIM` |
| *ONI Zero* teaser | `ONIDATA.GRP` (`ONE00–18.DIV`, `ONI01.DIV`) | — | `特報 4年間の沈黙を破り…`, `1990年 鬼忍降魔録ONI`…, `70万本`, `降臨` | `.DIV` |

### D. `.STR` FMV movies — **verified**

Extracted and visually checked all 12 `.STR` files via `str2352.py` + `ffmpeg`:

| File | Size | Contents & Japanese text status |
|---|---:|---|
| `PANDORA.STR` | 2.6 MB | Pandora Box logo animation — English only, no Japanese |
| `MV00.STR`–`MV07.STR` | 1.9–7.2 MB | Battle magic / summon VFX animations — no text |
| `RBOP.STR` | 32.4 MB | Opening song movie (*Sukisuki Yuusha-sama*, 320×240 MDEC + XA audio) — **has hard-burned Japanese lyric subtitles** (`『好き好き勇者さま』`, `いつでもあなたを見てる私`, etc.) and Japanese title logo |
| `DKG.STR` | 89.9 MB | Vol. 1 *Dragon Knights Glorious* trailer — **has hard-burned red Japanese narration text** |
| `RISUTORA.STR` | 33.7 MB | Vol. 5 *Risutora no Asa* trailer — **has full-screen Japanese title cards** (`平成不況、大ニッポン`, `サラリーマンが危ない！！`) |

- **Movie text (D9):** re-encoding a full `.STR` carries more original footage than `patchaudit.py`'s 16 MB `MAX_CARRY_MB` cap, so phase 7 draws timed English over the running movie (`tools/subs.py`, `tools/subs.asm`). The cues are ready in `tbl/rbop_subs.tsv`, `tbl/dkg_subs.tsv` and `tbl/risutora_subs.tsv`: first and last frame, y, JP, English with `|` line breaks, source.
  - **EXE hook sites** (`tools/subs.py`, `HOOKS`; code assembled into vacated item-text space at `0x80025AA0`, file `0x15AA0`, max `0x330` bytes):
    - `0x80013428` (`jal 0x80018F38` -> `Start`): `DKG.STR` and `RISUTORA.STR` playback call.
    - `0x80013CD8` (`jal 0x80018F38` -> `Start`): `RBOP.STR` playback call.
    - `0x8001947C` (`jal 0x8006942C` -> `Frame`): `DecDCTvlc` — records 0-based `StHEADER.frameCount - 1` per double buffer.
    - `0x800191F4` (`jal 0x80068ED0` -> `Decode`): `DecDCTin` — latches active frame number and resets MDEC column counter `0..19`.
    - `0x800193BC` (`jal 0x8004D104` -> `Blend`): `LoadImage` — composites the active cue's 2bpp column into the 16×240 24bpp MDEC strip before upload.
  - **Cue overlay storage & binary format** (verified live on all three movies in PCSX-Redux and by `tests/test_patch_ranges.py`): LZ-compressed into the three unused 4-byte placeholder overlays in `OVERLAY.GRP` (`MSTATUS.BIN` = `RBOP.STR`, `MAGIC.BIN` = `DKG.STR`, `OPTION.BIN` = `RISUTORA.STR`) and loaded via `0x8001AC30` + `malloc`/`free` (`0x8001954C`/`0x80019808`). Uncompressed layout: `u32 count`, `count` × 12-byte records (`u16 first, u16 last, u16 top, u16 rows, u32 bitmap_off`), followed by row-major 320 px wide 2bpp bitmaps (`80` bytes/row: `0` clear, `1` 50% shadow, `2` `0x10` outline, `3` `0xFF` letter).
- **Note on remaining large CG/background archives (`RUGRAPH.GRP`, `RUDGRAPH.GRP`, `TGRAPH.GRP`, `DIC.GRP`):** Ending CGs `SYSD.GRP/ENDING.PCK` (`ED00–ED20.DIV`) were verified to have zero Japanese text. The scene, map and teaser pictures of the other archives were all viewed in phase 6; the ones with text are in `gfx/*.tsv`.

### E. Containers the first survey missed (found in phase 6) — **verified**

| Element | Source | Format |
|---|---|---|
| Shine over the title logo | `LBST.BIN/NE087.ANI`, 11 frames of 204x28 drawn at (28, 48) on the logo | `.ANI` |
| Battle command names (`攻撃 / 魔法 / 防御 / 道具 / 逃走 / 連係`) | `BDAT.GRP/BW.BIN`, block 6 | LZ blocks |
| *Gocha Chill* sounds and signs | 19 `.ANI` files of `TGRAPH.GRP`, rows in `gfx/sounds.tsv` | `.ANI` |

- **`.ANI`:** 16-byte header (`u16 w, h, u8 frames, 1, 0, depth`, `u32 0`, `u32` raw size with 2 in the top byte for LZ), then 16 bytes a frame (`u16 w, h, x, y`, `u32 offset, time`), then the frames, each palette first. All 314 distinct files were viewed, one middle frame of each; the 20 above are the ones with Japanese.
- **Battle `.BIN` (`BW.BIN`, `MC.BIN`):** `u32` offsets, then LZ streams of TIMs. `MC.BIN` has no text.
- **Same pixels, other bytes:** 15 pictures exist both as a TIM and as a DIV. The build matches pictures by their bytes, so `tbl/gfx_copies.tsv` names the row each one copies.
