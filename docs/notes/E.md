# Reader E - system text, dungeon maps (MF*), art notes, Q&A

Source note: `work/dump.py` drops any text already seen in another script, so `slps_026_catalog.txt` lacks ~120 item names.
I took the full lists from `script/slps_026.tsv`; every name is below.
**[V1]** = that exact English already ships in the Vol. 1 translation (`../pandora-max-series-vol-1-.../script/SLPS_023.91.tsv`,
`glossary.md`). Vol. 1 and this game share items, spells and skills, so keep these unless the controller decides otherwise.

## Story
MF files are dungeon maps, not chapters: chest text, traps, and one "girl" per dungeon who wants an item.
- **slps_026 / lists_title**: save titles (69) = chapter list, in story order from "Nap Time" to "A Brief Happy Ending". `lists_convert` = 47
  scene titles of **Vol. 2**, shown when its save is converted. Use the exact Vol. 2 English.
- **DEC**: 80 bestiary entries = `lists_enemy` order minus No. 5 ダミー (Dummy). REVEAL risk: see Pitfalls.
- **MF000** shared map text. Cave of Delusion: Al hunts for the wallet Thales lost; Irisha "teleports" in, crushes him, and Thales admits you must
  do a "certain thing" to go on. Thales comes along but will not fight.
- **MF001/041** healing spring / pond ("Delicious pond water"). **MF004** cliff dead end. **MF068** gusts; Forcius is too heavy to blow away.
- **MF006** dead end. Choices: complain to Thales / to Irisha / rampage. Each way, Irisha or Thales smashes the wall and buries Al.
- **MF012** sign "Watch your step!!", then a pitfall. **MF097/169/170/103/148** trap and lever comments (water gates open by lever of the same colour).
- **MF003** White Knight gives the 'Great Hero Outing Set'; Al calls him アニキ at once. Then Lilith (Vol. 1) demands food.
- **MF015** Moamoa wants a treasure. **MF028** Misty wants the Golden Herb for Panne. **MF032** Prill or Tiara wants the Toy Crown (variants by
  save data). **MF074** drunk woman wants drink; she met Vol. 1's hero in Kaglantes (Hero's Staff route). **MF099** Ariel wants the Yellow Pig.
  **MF102** little girl wants a special flower. **MF105** witch (124 years old) plays the "gold axe, silver axe" trick. **MF138C** Kana wants Midori.
- **MF084** Victor's mansion: six animal keys. **MF131** Cursed Waterway: the grotesque 'Statue of the Maiden'; set the Maiden's Tear and it crumbles.
- **MF139B/140/146** Vol. 2 crossover mansion: boss = Master of the Mansion (cherry tree monster), prize 15-Puzzle Special Version, plus the horse/knight lever note.
- **MFST** Dogu's chest-shuffle game. **NE035** rope bridge: Forcius is afraid of heights; Al teases him or not, then a "30 minutes later" caption.
- **BT_ITEM** post-battle chest: luck drawn from 大凶..大吉, open or not. **overlay_king** solitaire and 15-puzzle rules. **overlay_gallery** girl gallery.
- **overlay_extras** letters page hosted by Gochachiru cast; Vol. 2 bug fix notice; Vol. 2 timed-choice list; fan art captions.
- **lbss** concept-art captions (Vol. 1, this game, Vol. 2, a scrapped game). **lbso** 50 Q&A about **Vol. 1** only.

REVEAL (do not give away earlier): Black Knight = White Knight = Al's elder brother Terius. Victor = Stein's elder brother (RD_6_00 "Goodbye... brother").
Master of the Mansion comes from Vol. 2.

## Characters
- **Alfred / Al** M, hero candidate from Ifuree, オレ, slangy skirt-chaser and coward. "まっ、いーか。" "我が青春に悔いな～し!!" "主役はオレなのに▽". Chatty, vain, quick comic timing.
- **Irisha Millstar** F, Thales' daughter, わたくし, drawled ～ on every line, no temper on the surface, huge strength. "いきますわよ～＠". Prim, sing-song, airy.
- **Thales Millstar** M, village chief, Al's **uncle** (RU01_01), わし, old macho man. "わっはっは！甘いぞ". Booming, muscle worship.
- **Forcius (フォルキュアス) de Morlot** M, noble knight with a pig face (yellow inner shirt, forked eyebrows), わたし, stiff. "バケモノめっ！" "バカモノ!!…グスッ". Pompous, short-fused; cries when scared.
- **White Knight / Silver Mask** M, わたし/私, stage-hero speeches; names himself differently each time. Ham actor.
- **Ariel (緋色のアリエル)** F, thief, cool flirt, ends lines ＠ then kicks him. "狙った物を手に入れないで帰るわけにはいかないの。"
- **Lilith Lambardi** F, 15 (Vol. 1), calls herself リリスちゃん, "じゃ、そゆことで" ("Anyhoo, that's that!"), always hungry, monstrous strength.
- **Moamoa** speaks childish all-hiragana ending のー, then flips to a yakuza ("ニーチャン。地獄のさたもカネしだい"). Baby talk vs. gangster: contrast is the joke. Hidden creature, 500 cm 3 t.
- **Prill** F, dragon fairy, あたし, tomboy, "～だよ". **Tiara** F, dragon fairy, 私, same script but girly "～わ".
- **Misty** F, village girl, brisk, "何いってんの". **Drunk woman** F, あたし, slurred ～.
- **Witch** F, 124, polite as a beauty, then crone cackle "ハーッハッハッハ!!".
- **Kana** F child (Vol. 2) flat and eerie. **Midori** doll, katakana voice (Vol. 2 rule: ALL CAPS). **Dogu** (土偶) speaks all katakana: machine/alien voice, NOT all caps if Midori is.
- **Letters page**: Chiru (F, bossy), Keroppa ("Nmomomo"), Butch (M, ボキ, whiny), Professor Wildcat (creepy polite), Mint, Weasel Man (～だよん), Narrator.
- **Art-note writers**: Kaori Uwano (Vol. 1 designer), Yasuyuki Syuri (spelling to verify), Makoto Takagi (balance), Nobuko? Oike 大池叙子 (reading to verify).

## Terms

### Rules for families
- 〜ソード Sword, 〜アーマー Armor, 〜メイル Mail, 〜の鎧 "X Armor", 〜ローブ Robe, 〜シールド / 〜の盾 Shield, 〜の杖 Staff, 〜の鍵 "X Key", 〜ボール Ball,
  〜のブローチ Brooch, 〜のブタ Pig, 〜の人形 Doll, 〜の草 Herb. American spelling.
- Elements: フレイム Flame, アイス Ice, ウィンド Wind, グランド **Ground** (= earth, not Grand; [V1] Ground Hammer).
- ビック/ビッグ = Big. ドラゴン Dragon, 地竜 Earth Dragon [V1].
- Two different things are "skill" in Japanese: **技** (weapon moves) = **Art/Arts**, **スキル** (passives) = **Skill/Skills**. Vol. 1 had only the first.
- 連係 = **Combo** (Combo Attack, Combo Art, Combo Spell, Combo Gauge). Use it everywhere, incl. Forcius' tutorial.
- Item info pattern: `剣ランク３：… / 技：A・B / C` -> `Sword Rank 3: ... / Arts: A, B, C`; `ランクなし` -> `No Rank`.
- Weapon classes: 短剣 Dagger, 剣 Sword, 曲刀 Curved Sword, 鎌／斧 Scythe/Axe, 槍 Spear, 棍棒 Club, 篭手 Gauntlet, 弓 Bow, 投擲 Thrown, 鞭 Whip, 杖 Staff,
  漁具 Fishing Gear, 盾 Shield, その他 Other. 両手持ち two-handed.
- Attributes: 地/土 earth, 水 water, 火/炎 fire, 風 wind (the text mixes 地 and 土: one word). 耐性 resists, 弱い weak to, 無効化 nullifies.
- Ailments: マヒ paralysis, 眠り sleep, 毒 poison, 混乱 confusion, 沈黙 silence. Targets: 敵１体 one enemy, 横１列 one row, 全体 all enemies.

### Weapons
ナイフ Knife | ダガー Dagger | 包丁 Kitchen Knife | ショートソード Short Sword [V1] | ロングソード Long Sword [V1] | ブロードソード Broadsword [V1]
バスターソード Buster Sword | トゥハンドソード Two-Hand Sword | クレイモアー Claymore | レイピア Rapier [V1] | タック Tuck [V1] (estoc) | シミター Scimitar [V1]
スモールソード Small Sword [V1] | グラディウス Gladius [V1] | サーベル Saber [V1] | 鎌 Sickle (one-hand farm tool) | 大鎌 Great Scythe | 死霊の鎌 Wraith Scythe
シャムシール Shamshir | ジャンビーヤ Jambiya | クリス Kris [V1] | ククリ Kukri [V1] | グレイヴ Glaive | モップ Mop | 槍 Spear | トライデント Trident [V1]
フォーク Fork [V1] | パイク Pike [V1] | クラブ Club [V1] | メイス Mace | ウォーメイス War Mace [V1] | フレイル Flail [V1] | モーニングスター Morning Star [V1]
ハンマー Hammer | ウォーハンマー War Hammer [V1] | トマホーク Tomahawk | ハンドアックス Hand Axe | バトルアックス Battle Axe [V1] | ビックアックス Big Axe
ドラゴンソード Dragon Sword [V1] | ドラゴンファギー Dragon Fauchard [V1] | ドラゴンキラー Dragon Killer | ビーストキラー Beast Killer [V1]
ゴウジャスソード Gorgeous Sword [V1] | アームソード Arm Sword | スターソード Star Sword [V1] | 日輪 Sun Disc (a katana: or "Nichirin") | グローブ Gloves
メリケンサック Brass Knuckles | 熱き拳 Burning Fist | タイガークロー Tiger Claw | セスタス Cestus [V1] | ライトブレード Light Blade | ダークブレード Dark Blade
青龍の舞 Azure Dragon Dance | 太刀 Tachi | 生ゴミ Raw Garbage (title joke: "rubbish") | 狂気の剣 Sword of Madness [V1] | フレイムソード Flame Sword [V1]
アイススピア Ice Spear [V1] | グランドハンマー Ground Hammer [V1] | ウィンドウィップ Wind Whip [V1] | クロスボウ Crossbow | 弓矢 Bow & Arrow | ロングボウ Longbow
チャクラム Chakram [V1] | ラバーサークル Rubber Band | ブーメラン Boomerang | ジャベリン Javelin [V1] | 投げやり Throwing Spear | ライトニング Lightning (bow)
ローズウィップ Rose Whip | ムチ Whip | 投網 Casting Net | サンダーネット Thunder Net | 釣竿 Fishing Rod | アイアンロッド Iron Rod | ジャスティス Justice (sword)
裁きの杖 Staff of Judgment | ダーツ Darts | たいまつ Torch | 癒しの杖 Healing Staff | 知性の杖 Staff of Intellect | 王家の杖 Royal Staff
ミスリルスタッフ Mithril Staff | 杖 Cane [V1] | ヘビの杖 Snake Staff | 魔女の杖 Witch's Staff | 勇者の杖 Hero's Staff [V1] | 神木の杖 Sacred Tree Staff
シザース Scissors | 学生鞄 School Bag (steel plate inside: delinquent-manga gag) | 銀のオルゴール Silver Music Box | ミントちゃん人形 Mint-chan Doll (Gochachiru cast)
ニンジン Carrot | 口紅 Lipstick | しゃもじ Rice Paddle (= the parody "Three Sacred Treasures", they summon Honey, Moamoa, Dogu)
黄金の右 Golden Right | ハリセン Paper Fan (comedy slap fan) | ブラッドソード Blood Sword | 斬鉄剣 Iron Cutter (Lupin III's Zantetsuken; "Zantetsuken" also fine)
聖火 Sacred Flame (Olympic torch) | 斬馬刀 Horse Slayer | メガホン Megaphone | 鎖鎌 Chain Sickle | ドラゴンソウル Dragon Soul (bow) | 高枝きりバサミ Pole Pruner (TV-shopping gag, "extends to 3 m!")
カイザーソード Kaiser Sword | 手裏剣 Shuriken | バリカン Hair Clippers | チャームソード Charm Sword | エクスカリバー Excalibur | 冷凍マグロ Frozen Tuna
魔法のステッキ Magic Wand ("used by はあぷちゃん too": magical-girl gag) | 風神の袋 Wind God's Bag | 雷神の太鼓 Thunder God's Drum | 名シェフの包丁 Master Chef's Knife
闘神の槍 War God's Spear | 大砲 Cannon | 女王様のムチ Dominatrix's Whip (or Queen's Whip; see Pitfalls) | 熊殺し Bear Slayer (karate nickname) | 地竜の牙 Earth Dragon Fang | 名刀・葵 Fine Blade Aoi (Vol. 2 heroine)

### Shields
スモールシールド Small Shield [V1] | バックラー Buckler [V1] | ラウンドシールド Round Shield [V1] | カイトシールド Kite Shield [V1] | タワーシールド Tower Shield [V1]
ヒーターシールド Heater Shield [V1] | ドラゴンシールド Dragon Shield | 甲羅の盾 Shell Shield | 紋章の盾 Crest Shield [V1] | ゴールドシールド Gold Shield
バトルアンブレラ Battle Umbrella | ミラーシールド Mirror Shield | 水晶の盾 Crystal Shield | ホーンシールド Horn Shield | ストーンシールド Stone Shield
オイリーシールド Oily Shield | 闘牛士のムレタ Matador's Muleta | ショルダシールド Shoulder Shield | ダストパン Dustpan | フライパン Frying Pan | ホプロン Hoplon
ホイールシールド Wheel Shield | マスクシールド Mask Shield | ライオンヘッド Lion Head | ビッグヨーヨー Big Yo-Yo (MF000 has ビックヨーヨー) | 金ダライ Metal Washtub (falls on heads in old TV comedy) | ヘビーシールド Heavy Shield

### Armour, clothes, accessories
レザーアーマー Leather Armor [V1] | 服 Clothes | 金の髪飾り Gold Hairpin | 鍋 Cooking Pot [V1] | 額あて Headguard | グレートな額あて Great Headguard | 白の力 White Power -> **use "Power of White"** (see Pitfalls)
ウッドアーマー Wood Armor | ストーンアーマー Stone Armor | ネイキッドキング Naked King (Emperor's New Clothes) | 武者鎧 Samurai Armor | チェインメイル Chain Mail [V1]
プレートアーマー Plate Armor [V1] | スケイルアーマー Scale Armor [V1] | 大樹の鎧 Great Tree Armor [V1] | ドラゴンアーマー Dragon Armor [V1] | ボーンアーマー Bone Armor [V1]
デーモンメイル Demon Mail [V1] | ゴールドメイル Gold Mail [V1] | シルバーメイル Silver Mail | ヘビーアーマー Heavy Armor [V1] | 天使の鎧 Angel Armor [V1] | スターアーマー Star Armor
フレイムメイル Flame Mail | アイスメイル Ice Mail | ウィンドアーマー Wind Armor | キュイラッサー Cuirassier | 甲羅の鎧 Shell Armor | 英雄のマント Hero's Cloak [V1]
太古の鎧 Ancient Armor [V1] | ナイトアーマー Knight Armor | シンデレラドレス Cinderella Dress | 麻の袋 Burlap Sack | バンブーアーマー Bamboo Armor | ニードルアーマー Needle Armor
ファーアーマー Fur Armor | マント Cloak | 勇者印のマント Hero-Brand Cloak (印 = brand mark; must differ from Hero's Cloak) | エプロン Apron | ローブ Robe | ハイローブ High Robe
フレイムローブ Flame Robe | ウィンドローブ Wind Robe | アイスローブ Ice Robe | グランドローブ Ground Robe | ゴッドローブ God Robe

### Consumables and battle items
薬草 Healing Herbs [V1] | 虹色薬草 Rainbow Herbs | 命の水 Water of Life [V1] | 漢方薬 Herbal Medicine [V1] | 魔法水 Magic Water | 癒しの実 Healing Fruit [V1] | 癒しの宝珠 Healing Orb
ドラゴンの滴 Dragon's Teardrop [V1] | 千年草の秘薬 Millennium Herb [V1] | 手作りのお弁当 Homemade Lunch | イチゴキャンディ Strawberry Candy | 竜結晶 Dragon Crystal
アースボール Earth Ball | ウォーターボール Water Ball | ファイヤーボール Fire Ball | ウインドボール Wind Ball [all V1] | 水の角笛 Water Horn [V1] | 炎のマッチ Flame Match [V1]
風の笛 Wind Flute [V1] | メテオライト Meteorite [V1] | 水神の怒り Water God's Wrath [V1] | 炎のふいご Flame Bellows [V1] | 風の風車 Wind Pinwheel [V1] | 油 Oil [V1]
アタックペッパー Attack Pepper [V1] | ガードポーション Guard Potion [V1] | 天使の羽 Angel Feather [V1] | 子守りの笛 Lullaby Flute [V1] | 束縛の煙玉 Binding Smoke Bomb [V1]
口封じの札 Silence Talisman [V1] | まやかしの像 Idol of Deceit [V1] | 吹き矢 Blow Dart [V1] | ガラパゲスの粉 Galapages Dust [V1] | ナパナパの皮 Napanapa Peel [V1] (banana)
オヤジギャグ集 Dad Joke Book (so cold it freezes) | エッチなグラビア Naughty Pinups | 悪魔なグラビア Devilish Pinups (pair) | 神秘のチョコ Mystic Chocolate | 聖なるキャンディ Holy Candy
熱き血潮 Burning Blood [V1] | 魔女の助け Witch's Aid [V1] | 力の源 Source of Power [V1] | 不屈の魂 Indomitable Soul [V1] | 先人の教え Ancestors' Wisdom [V1] | カカスのくちばし Cacus Beak [V1]
成長の実 Growth Fruit [V1] | マルスの実 Mars Fruit | ダイエットフード Diet Food | 緑の果実 Green Fruit | リターンフープ Return Hoop | 魔除けのお香 Warding Incense

### Key items and gifts
しおれたバラ Withered Rose (calls the "creepy three brothers") | 青い石の首飾り Blue Stone Necklace | 乙女の涙 Maiden's Tear | をとめの像 Statue of the Maiden | 洞窟のブローチ Cavern Brooch
地底湖のブローチ Cave Lake Brooch [V1] | 兄弟のブローチ Brothers' Brooch (made of the two) | シルクのハンカチ Silk Handkerchief | ハンカチの切れ端 Handkerchief Scrap [V1]
ターレスの財布 Thales's Wallet | ドラゴンのうろこ Dragon Scale (from Prill) | ロザリオ Rosary | 服２着 Two Dresses (stolen, for cross-dressing) | 豹 Leopard, 蛇 Snake, 鷹 Hawk, 蜘蛛 Spider, 獅子 Lion, 狼 Wolf + Key
省吾 Shogo's, 舞子 Maiko's, 美沙 Misa's, 直樹 Naoki's, 浩二 Koji's, 可奈 Kana's, 葵 Aoi's + Key (Vol. 2 cast; notes describe them: prodigal son, great figure, ...) | 桜の鍵 Cherry Key
ノードカサラミ Nordoca Salami | おもちゃの王冠 Toy Crown | 金色の草 Golden Herb (stomach) | 黄色の草 Yellow Herb (headache) | 緋色の薬草 Scarlet Herb (sexy like Ariel); MF000 緋色の草 = same item
銘酒・バコリーニョ Fine Brandy Bacorinho (MF000 パコリーニョ; Portuguese "bacorinho" = piglet) | 大吟醸といき Daiginjo Sweet Sigh | 金色 Golden / 黄色 Yellow / 緋色 Scarlet + Pig
黒髪の人形 Black-Haired Doll | 金髪の人形 Blonde Doll | 犬のぬいぐるみ Stuffed Dog | 謎の鉱石 Mystery Ore [V1] | 雪のうさぎ Snow Rabbit [V1] | 貝殻の船 Seashell Ship [V1] | 歌うブッチ人形 Singing Butch Doll [V1]
受験証 Exam Pass (Dragon Knights) | 銀色のドクロ Silver Skull [V1] | 針と糸 Needle & Thread [V1] | 桃源郷の桃 Shangri-La Peach [V1]
Antidote set, all body parts [all V1]: アシの花 Foot Flower (smells of feet) | コシの種 Hip Seed | ミミの実 Ear Fruit | スネの芽 Shin Sprout
白騎士サイン色紙 White Knight Autograph (「[Alfred]さん江」 = "To [Alfred]-san, White Knight") | 御守り / お守り Lucky Charm [V1] | 謎の紙切れ Mysterious Note | 欠番 Unused (3 dead slots; joke texts "ふぅ～やれやれだよ。" "Phew, good grief." and "さあみんなでストレッチだ！" "Let's all stretch!"; the third describes the Handkerchief Scrap) | グレート勇者お出かけセット Great Hero Outing Set | １５パズル特別バージョン 15-Puzzle Special Version

### Arts (技)
アタック Attack | 殴る Punch | ガード Guard | エッジスタッブ Edge Stab [V1] | エアストライク Air Strike [V1] | デスフリッカー Death Flicker [V1] | スリースタッブ Triple Stab [V1]
ドラゴンロア Dragon Roar [V1] | ヒートスラッシュ Heat Slash [V1] | ジェノサイド Genocide [V1] | 時化の出港 Stormy Departure [V1] | 夢の島 Isle of Dreams [V1; also Tokyo's landfill island]
海峡横断 Strait Crossing [V1] | イルカの祝福 Dolphin's Blessing [V1] | 幽霊船 Ghost Ship [V1] | 海竜 Sea Dragon [V1] | セカンドスター Second Star [V1] | ミスティムーン Misty Moon [V1; one JP typo ミスティームーン]
ルーサファー Lucifer [V1] | メディテーション Meditation [V1] | 精神集中 Focus | カウンター Counter | ガードブレイク Guard Break | バスターダウン Buster Down | ハードショット Hard Shot
ファング Fang | ガス Gas | 怒号 War Cry | ルーレット Roulette | ミントダンス Mint Dance | 情熱のベーゼ Kiss of Passion | ハニーパンチ Honey Punch (also the idol duo singing the theme)
未知とのソーグー Close Encounter of the Dogu Kind (pun 遭遇 + ドグー, Spielberg title; short: Dogu Encounter) | アヴォイディング Avoiding [V1] | ハードガード Hard Guard [V1]
ワンフォーオール One for All [V1] | 後ろに隠れる Hide Behind [V1] | ペイシャンス Patience [V1] | ナイトヴィジョン Night Vision (also ナイトビジョン) | シャインガード Shine Guard
セルダム Seldom | マジックガード Magic Guard | combos: 花月 Flower Moon, 流星 Meteor, 大タライ Giant Washtub, ヘル Hell, インテンス Intense

### Spells (all [V1] except where noted; invented names, prefix = element: アー earth, ウォー water, サン fire, ウィー wind)
アーロッス Arloss, アージェス Arjess, アークウェス Arquess | ウォーレイター Warlater, ウォーフラッター Warflutter, ウォーディザスター Wardisaster | サンファイン Sunfine, サンヒトン Sunhiton, サンレイム Sunrame
ウィーベキュアム Wivacuum, ウィーストード Wistord, ウィーサインド Wisind | リキュアー Recure, セイバディ Savebody, トアール Toarl, アゲイン Again, イフェクション Effection
フォールアスリープ Fall Asleep, レイフィア Layfia, クウィエット Quiet, ラフリュージョン Laughlusion, ペインズ Pains, パラリープ Paraleap | ファストブレイク Fast Break, アグレント Agrent
バトレット Battlet, アブタイトリー Abtightly, ターンマジック Turn Magic
New: レージングガイア Raging Gaia | アンガー Anger | イクスプロージョン Explosion | デスブレス Death Breath | メンタルエナジー Mental Energy | マインドアップ Mind Up | チア Cheer | アブソルート Absolute

### Skills (スキル) - the battle log prints 「スキル発動：『X』」, so keep names short
逃げるが勝ち Run Away and Win (+ "Hmph! Count yourself lucky!") | アホが見る Made You Look (+ "Hey! What's that!?"; children's taunt) | 先手必勝 First Strike Wins (+ "Here I go, on top form!") | 天然ボケ Natural Airhead
好き好き勇者様 I Love You, Hero | １億メガトン 100 Million Megatons (+ "How dare you hurt [Al]!!") | やせ我慢 Brave Face (+ "Th-this is nothing!") | 肉じゅうたん Meat Carpet (by list order Forcius', like やせ我慢 and あいについて)
あいについて On Love (+ "Irisha! Watch me!"; attack rises when her HP is at 1/4 or less) | 弟子の気配り Pupil's Care | 弟子の気使い Pupil's Concern | 弟子の根回し Pupil's Groundwork (a matching trio)

### Monsters (list order; DEC entry = same order)
キラーラビット Killer Rabbit [V1] | スライム Slime [V1] | ゾンビ Zombie | 雨ん坊 Rain Rascal (暴れん坊 pun) / 雷坊 Thunder Rascal | ダミー Dummy | ビックマウス **Big Mouth** (casts huge spells and botches them)
ホッパー親子 Hopper & Son / ホッパー兄弟 Hopper Brothers (kangaroos) | スナイパーマウス Sniper Mouse, アサシンマウス Assassin Mouse (rodents) | ノイズマウス **Noise Mouth** (DEC: huge mouth, poison)
爆弾りす Bomb Squirrel | スクワ－レル Squirrel | ブッシュキング Bush King -> ジャングルキング Jungle King | もんスター Monstar -> もんプラネット Monplanet, ほしだモン Starmon (star-shaped mimics; ほしだもん "'cause I'm a star!")
フランソワーズ Francoise -> キャメロット Camelot (cursed western dolls) | マニー Monny -> キャッシー Cashie, リッチー Richie (money puns; they heal you, then explode when hit)
パーツのジョー Spare-Parts Joe -> パーツのＪ Spare-Parts J | ジョニー Johnny -> ビックＪ Big J -> マウントジョニー Mount Johnny (wooden puppets) | ミラーマン Mirror Man | マジックボード Magic Board
ナイト Knight, ガードナイト Guard Knight, ブラックナイト **Dark Knight** (common enemy; the boss 黒騎士 is "Black Knight", so the two must differ) | 占い師 Fortune-Teller | ウィッチ Witch
悪マジロ Badmadillo, ジロジロ Staremadillo (jirojiro = stare), 丸マジロ Roundmadillo (armadillo puns) | 針ねずみ Hedgehog | 山アラシ Porcupine -> 山アラチ Porcupunk (twisted name, rare, high HP)
グール Ghoul [V1] | 太古の死者 Ancient Dead | 太古の人形 Ancient Doll | スタチュー Statue | ストーンゴーレム Stone Golem [V1] | ミドリ Midori (a fake of Kana's doll) | 館の主 Master of the Mansion
ケープサラマンダ Cape Salamander [V1] | ガルリザード Gar Lizard | リザードマン Lizardman [V1] | ワイバーン Wyvern, レッドワイバーン Red Wyvern | ボケボーン Bonehead (ボケ dope + bone) | ボウンボウン Bony Bones
目つきの悪いカメ Mean-Eyed Turtle | ビーストタートル Beast Turtle | ラビットランナー Rabbit Runner | パーサー Parsar (demon of a famous hero's evil aura; maybe アーサー Arthur twisted, unproven)
Bosses: ローズ長男/次男/三男 Eldest / Second / Youngest Rose Brother (三男 "Third") | むさい男Ａ～Ｃ Grubby Man A-C | 三下１/２ Small Fry 1/2 | 緋色のアリエル Scarlet Ariel | 黒騎士 Black Knight | 白騎士 White Knight
テリュース Terius | ヴィクトール Victor, 変身～ Transformed Victor, 復活～ Revived Victor | （２回目） (2nd Battle), （３回目） (3rd Battle)

### People and places
アルフレッド Alfred, アル Al | イリーシャ・ミルスター Irisha Millstar | ターレス Thales | ジレーネ Sirene (German Sirene, Alfred's aunt; also "Silene") | テリュース Terius | フォルキュアス・デ・モルロー Forcius de Morlot (Vol. 2 glossary has
Forcius; origin is Phorkys/Phorkyas) | シルフィー・クロートー Sylphie Clotho | アリエル・ティジフォーネ Ariel Tisiphone | ステイン・エンデミオン Stein Endymion (Fates, Furies, Selene's lover) | ヴィクトール Victor | スパイラル Spiral, son of chief ガイラル Gairal
スノウマン Snowman | カタルーシ Catalusi (names list only) | アーリア Aria, ミスティ(ーナ) Misty (Mistina), パンネ Panne: village girls | キカ Kika [V1 shop], ポピ Popi [V1], ティアラ Tiara | リリス・ランバルディ Lilith Lambardi [V1]
もあもあ/モアモア Moamoa, モアーイ/もあーい Moai (statue pun), ドグー Dogu (clay figure), ハニー Honey | カーレイル Kareil (V1) / Carleil (V2): controller must pick | カグランテス Kaglantes (V1) / Kagrantes (V2) | ダワ dawa (money, no plural)
Places are fixed in `glossary.md` (Ifuree, Tarta, Setima, Cave of Delusion, ...). 地下水道 (title list) = 呪われた水路 Cursed Waterway; one line has 呪いの水路. 桜の館/館 Cherry Mansion | ヴィクトール邸 = Count's Mansion | 別邸 = Count's Villa

### Menus, battle, system
攻撃力 Attack, 防御力 **and** 守備力 Defense (same stat, two words), 素早さ Speed, 知力 Wisdom [all V1] | ＨＰ HP, ＥＰ EP | レベル Level, 経験値 Experience, 次のレベルまで Next Level | 全てのステータス All stats
右手 Right Hand, 左手 Left Hand, 身体 Body | 詳細 Details | 技 Arts, スキル Skills, なし None | 魔法をつかう Use Magic, 魔法一覧表示 View All Magic | アイテムをつかう Use Items, アイテム一覧表示 View All Items | 重要アイテム Key Items
はずす Remove, 全装備をはずす Remove All | 装備可能者 Can Equip, 能力補正値 Stat Changes, 使用可能技 Usable Arts, 消費ＥＰ EP Cost, 分類 Type, 解説 Info | ここでは使用できません Can't be used here.
先制攻撃！！ First strike!!, 敵の先制攻撃！！ Enemy strikes first!! | 連係攻撃！！ Combo attack!! | 自爆！！ Self-destruct!! | [str]＆ユカイな仲間達 [str] & Merry Friends (parody of ムツゴロウとゆかいな仲間たち)
Fortune: 大吉 Great Luck, 中吉 Good Luck, 小吉 Fair Luck, 凶 Bad Luck, 大凶 Terrible Luck | がびょ～～～ん!! "Gahhh!!"
Archive headers: "Arts & Combo Arts Used", "Items Obtained", "Spells & Combo Spells Used", "Monsters Fought", "Girls Picked Up & Results" | 達成率 Completion | 秘密＠ Secret＠ | 回目 = playthrough number
Memory card: use Sony-style wording ("Checking MEMORY CARD. Do not remove."). パンドラＭＡＸシリーズ Pandora Max Series; コンバート Convert; 強くてはじめから New Game Plus
Gochachiru names (extras): Chiru, Butch, Keroppa, Professor Wildcat, Weasel Man, Gocha Village [Vol. 2 forms; Vol. 1 has "Chill"].

### Save titles that need care
おひるね Nap Time | 逃げ出すオレ I Run for It | 勇者の意外な特権 A Hero's Surprising Perks | 一難去って… Out of the Frying Pan... | もあーい登場 Moai Appears | ちびの背中の上で On Little One's Back (ちび = the dragon child) | 異状事態発生 State of Emergency
カーレイル全図 Map of Kareil | 黒騎士の正体 The Black Knight's Identity | つかの間の大団円 A Brief Happy Ending | 第１～３課題成功！ Task 1-3 Complete! | 目覚めたらベッド Waking Up in Bed | セーブタイトル００ Save Title 00 (debug)

## Pitfalls
1. **Reveal in DEC 54** (Black Knight): "He reminds you of someone, too..." must not name Terius; DEC 56/57 must not say Victor is Stein's brother. lbss captions do reveal both (post-game): leave as is.
2. **MF003**: "仮面の騎士・ホワイト…" -> アニキ -> 白騎士 -> シルバーマスク. Al says "Bro!!" at once and the knight denies it; the new name each time is the gag.
3. **Series spelling clash.** Vol. 1: Daik, Chill, Porche, Gooriko, Kaglantes, Kareil. Vol. 2: Daiku, Chiru, Poche, Guriko, Kagrantes, Carleil, Ifrey. This game's own map prints Ifuree and Carase. The 50 Q&A (lbso) and art notes are full of these: one ruling before translating.
4. **Adult/sensitive**: 白の力 literally "White Power": never use that. 女王様 = dominatrix. エッチなグラビア, 巨乳 captions, three sizes incl. a 130 cm child ("wish I'd met you in a few years", "pay the kiss in a few years"):
   keep the child lines free of romance, e.g. "She was looking for a special flower. Sweet kid." The controller should rule on this; no measurements are given for her (不明), so add none.
5. **MF105** = Aesop's Honest Woodcutter. Options "The gold/silver/plain [str]!": [str] is any item, so avoid articles that break on plurals ("the golden [str]").
   One branch: disguised as an old crone, Al still says "the beautiful...": he has not looked yet.
6. **MF084/MF032/MF015** fragments: "[str]の模様" + "[str]の鍵を使うと、" + "扉の鍵がはずれた。" are separate prints. The six [str] (leopard, snake, hawk, spider, lion, wolf) all take "a", so "A [str] is engraved on the lock." and "The [str] key..." work; keep them lower case.
7. **BT_ITEM** joins player name + "は、" + damage: write the tail as a verb phrase ("took [num] damage!").
8. **MF138C** みどり is a doll's name and "green"; Al asks what it is. English: "I'm looking for Midori." "Midori? What's that?" "Midori is Midori." No pun needed.
9. **lists_title / MF140** Vol. 2's title: Vol. 2 keeps *Shisha no Yobu Yakata*. Forcius' fourth-wall line "For details, play 'Shisha no Yobu Yakata'! ...Wait, what am I saying!?".
10. **overlay_king** hearts Q and K: 恋占い "love fortune" solitaire. The colour names (orange = 1, blue = 2, pink = both) must match the screen. K comes as card 51, with 50 cards between the two.
11. **overlay_extras**: real fans' names and prefectures, a real postal address and phone request, an expired 2000 campaign: translate, and do not present as current. "江", "（爆）", "（笑）" = "To", "(lol)", "(haha)".
    Diary jokes: early sale in Osaka, black disc underside (PS discs are black), 1,980 yen price.
12. **overlay_names**: ゴクドー君, 早見, 角川太郎, ザ・ブレイダー, ゼゼゼ… are developer test names (Gokudo-kun, Hayami, Taro Kadokawa, The Blader, width test). overlay_map and "次の内部処理" are debug.
13. **JP slips to fix silently**: バコリーニョ/パコリーニョ, 緋色の草/緋色の薬草, ビック/ビッグ, ミスティームーン, ナイトビジョン, 地/土, 呪いの水路, シルフィ/シルフィー, 目つき/目付き, 防/坊, wrong left/right in older lbss_fixed captions (use lbss_comment).
14. `lbso_fixed`/`lbss_fixed` repeat the comments with raw codes (`^m`, `0107`); not to be translated as separate text without asking the controller.
