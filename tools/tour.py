"""Phase 8 QA tour runner for Pandora Max Series Vol. 3: Rubbish Blazon.

    python -X utf8 tools/tour.py --rom build/rubbish_blazon_en.cue --out work/qa/tour --cover work/qa/cover/tour
    python -X utf8 tools/tour.py --rom "rom/Pandora Max Series Vol. 3 - Rubbish Blazon (Japan).cue" --out work/qa/tour_jp
    python -X utf8 tools/tour.py --rom build/rubbish_blazon_en.cue --out work/qa/tour --cover work/qa/cover/tour menu_status title

Runs cold-boot routes across every chapter, menu, submenu, shop, battle (including win/level-up), game over,
world map, minigame, omake/gallery/info/Q&A screen, teaser, FMV subtitle overlay, credits, and stress save.
Produces readable contact sheets (*sheet*.png): full frames at --div 1 for menus/graphics/full-screen narration,
text-box crops at --zoom 2 for dialogue scenes, and zoomed name/number crops for stress saves.
"""
import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import skill  # noqa: E402
from text_sources import ROOT  # noqa: E402

sys.path.append(str(Path(skill.SKILL) / "scripts"))
import pool  # noqa: E402

DLG_CROP = "0,140,320,100"
STRESS_CROP_MENU = "0,0,320,140"


def _scene(
    name,
    *,
    scene=None,
    frames=1800,
    shots=(),
    box_keys="",
    route="",
    mash=0,
    mash_key="circle",
    sav=None,
    extra_vars=(),
    debugger=False,
    kind="menu",  # "menu" (div 1 full), "dialogue" (crop 2x + full), "stress" (div 1 + zoom 2 crops)
    cols=2,
):
    return {
        "name": name,
        "scene": scene,
        "frames": frames,
        "shots": list(shots),
        "box_keys": box_keys,
        "route": route,
        "mash": mash,
        "mash_key": mash_key,
        "sav": sav,
        "extra_vars": list(extra_vars),
        "debugger": debugger,
        "kind": kind,
        "cols": cols,
    }


SCENES = [
    # --- 1. Title, System, Name Entry, Convert, Save/Load, Options ---
    _scene("title", scene="title", frames=2300, shots=(1650, 1850, 2050, 2250)),
    _scene("convert", scene="convert", frames=1550, shots=(1300, 1500)),
    _scene("convert_manual", scene="convert", frames=2050, box_keys="450 circle 175 circle", shots=(1700, 1980)),
    _scene("convert_help", scene="convert", frames=1800, box_keys="450 up circle", shots=(1720,)),
    _scene("name_entry", scene="name_entry", frames=1700, shots=(1200, 1650)),
    _scene(
        "name_typing",
        scene="name_entry",
        frames=2300,
        box_keys="600 circle 40 down circle 40 right right right right right circle 40 start 60 circle",
        shots=(1720, 1920, 2120, 2260),
    ),
    _scene("save_screen", scene="save_screen", frames=1500, shots=(1450,)),
    _scene("save_slot", scene="load_screen", frames=1950, sav="work/saves/case_tarta_mid.mcd", box_keys="450 circle", shots=(1450, 1900)),
    _scene("load_screen", scene="load_screen", frames=1550, sav="work/saves/case_tarta_mid.mcd", shots=(1500,)),
    _scene("options", scene="options", frames=1650, box_keys="480 down down circle", shots=(1420, 1620)),

    # --- 2. Story Chapters, Dialogue, Narration, Time Card, Quiz, Custom Name Dialogue ---
    _scene("prologue", scene="prologue", frames=2400, mash=45, shots=(1450, 1650, 1850, 2050, 2250, 2380), kind="dialogue"),
    _scene("ch1_start", scene="ch1_start", frames=2400, mash=45, shots=(1500, 1700, 1900, 2100, 2300), kind="dialogue"),
    _scene("ch1_sahagin", scene="ch1_sahagin", frames=2300, mash=45, shots=(1500, 1700, 1950, 2200), kind="dialogue"),
    _scene("ch2_start", scene="ch2_start", frames=2350, mash=80, shots=(1500, 1850, 2150, 2320), kind="menu"),
    _scene("ch3_start", scene="ch3_start", frames=2300, mash=45, shots=(1500, 1750, 2000, 2250), kind="dialogue"),
    _scene("ch4_start", scene="ch4_start", frames=2300, mash=45, shots=(1500, 1750, 2000, 2250), kind="dialogue"),
    _scene("ch4_climax", scene="ch4_climax", frames=2300, mash=45, shots=(1500, 1750, 2000, 2250), kind="dialogue"),
    _scene(
        "time_card",
        scene="script",
        frames=1550,
        extra_vars=("FILE='RU01_03.DAT'", "LABEL='SAHAGIN'"),
        shots=(1220, 1300, 1400, 1500),
        kind="menu",
    ),
    _scene(
        "quiz",
        scene="script",
        frames=1700,
        extra_vars=("FILE='QUIZ.DAT'", "LABEL='\\x83\\x4e\\x83\\x43\\x83\\x59\\x8a\\x4a\\x8e\\x6e'"),
        box_keys="250 circle 120 circle",
        shots=(1350, 1650),
        kind="menu",
    ),
    _scene(
        "stress_name_dlg",
        scene="ch1_start",
        frames=2300,
        extra_vars=("HERO='WWWWWWWW'", "NICK='WWWWWWWW'"),
        mash=45,
        shots=(1500, 1750, 2000, 2250),
        kind="dialogue",
    ),

    # --- 3. World Map, Towns, Shops & Dungeons ---
    _scene("world_map", scene="world_map", frames=2200, box_keys="500 right 60 right 60 right 60 down 60 circle", shots=(1450, 1620, 1800, 1980, 2150)),
    _scene("town_ifuree", scene="town_ifuree", frames=1650, shots=(1580,)),
    _scene("town_tarta", scene="town_tarta", frames=1650, shots=(1580,)),
    _scene("town_setima", scene="town_setima", frames=1650, shots=(1580,)),
    _scene("dungeon_cave", scene="dungeon_cave", frames=1700, shots=(1580,)),
    _scene(
        "shop_general",
        scene="shop_general",
        frames=2400,
        box_keys="450 circle 90 circle 90 cross 90 cross 90 down circle 90 circle",
        shots=(1450, 1620, 1800, 2120, 2350),
    ),
    _scene("shop_weapon", scene="shop_weapon", frames=2000, box_keys="450 circle 90 circle", shots=(1450, 1680, 1920)),
    _scene("shop_smith", scene="shop_smith", frames=1800, mash=40, shots=(1450, 1650, 1780), kind="dialogue"),

    # --- 4. Main Menu, Submenus & Dictionary ---
    _scene("menu_main", scene="menu_main", frames=1650, shots=(1580,)),
    _scene("menu_item", scene="menu_item", frames=2100, box_keys="60 down", shots=(1700, 2050)),
    _scene("menu_magic", scene="menu_magic", frames=2100, box_keys="60 circle", shots=(1700, 2050)),
    _scene("menu_equip", scene="menu_equip", frames=2100, box_keys="60 triangle", shots=(1820, 2050)),
    _scene("menu_status", scene="menu_status", frames=2350, box_keys="60 left 90 right 90 right", shots=(1930, 2020, 2200)),
    _scene("dic_hub", scene="dic_hub", frames=1650, shots=(1580,)),
    _scene("dic_items_entry", scene="dic_items_entry", frames=1900, shots=(1820,)),
    _scene("menu_dic_skills", scene="menu_dic_skills", frames=2050, shots=(1980,)),
    _scene("dic_girls", scene="dic_hub", frames=2100, box_keys="450 left circle 190 circle", shots=(1720, 2050)),
    _scene("dic_enemies", scene="dic_hub", frames=2100, box_keys="450 left left circle 190 circle", shots=(1720, 2050)),

    # --- 5. Battles, Victory/Level-Up Flow & Game Over ---
    _scene("battle_field", scene="battle_field", frames=1750, shots=(1550, 1700)),
    _scene("battle_cmd_atk", scene="battle_cmd_atk", frames=1800, shots=(1720,)),
    _scene("battle_cmd_item", scene="battle_cmd_item", frames=1950, shots=(1880,)),
    _scene("battle_mansion", scene="battle_mansion", frames=1950, shots=(1880,)),
    _scene("battle_log", scene="battle_field", frames=2200, box_keys="560 circle 100 circle 120 circle 100 circle", shots=(1600, 1780, 1950, 2150)),
    _scene("battle_win", scene="battle_field", frames=5750, extra_vars=("FAST=1", "GOD=1"), mash=18, shots=(5100, 5200, 5525, 5650)),
    _scene("gameover", scene="gameover", frames=1850, shots=(1650, 1800)),

    # --- 6. Minigames ---
    _scene("minigame_hub", scene="minigame_hub", frames=1650, shots=(1580,)),
    _scene("minigame_15puzzle", scene="minigame_15puzzle", frames=2200, box_keys="550 circle 120 start 120 select", shots=(1550, 1780, 2000, 2160)),
    _scene("minigame_shuffle", scene="minigame_shuffle", frames=1750, shots=(1620,)),
    _scene("minigame_escape", scene="minigame_escape", frames=1750, shots=(1620,)),
    _scene("minigame_king", scene="minigame_hub", frames=1700, box_keys="450 down circle", shots=(1620,)),

    # --- 7. Omake, Galleries, Info, Q&A, Teasers, FMVs, Credits, Debug ---
    _scene("omake_hub", scene="omake_hub", frames=1650, shots=(1580,)),
    _scene("omake_theater", scene="omake_theater", frames=1650, shots=(1580,)),
    _scene("omake_dkg", scene="omake_dkg", frames=1850, shots=(1780,)),
    _scene("omake_info", scene="omake_info", frames=3050, box_keys="450 circle 160 circle 100 cross 90 cross 90 down circle 160 circle 100 cross 90 cross 90 down circle 160 circle", shots=(1450, 1780, 2150, 2360, 2980)),
    _scene("omake_qa_entry", scene="omake_qa_entry", frames=1950, shots=(1880,)),
    _scene("qa_questions", scene="omake_info", frames=2250, box_keys="640 circle", extra_vars=("QUESTIONS=1",), shots=(1600, 2200)),
    _scene("qa_notice", scene="omake_info", frames=2100, box_keys="450 down circle 160 circle", shots=(2050,)),
    _scene("qa_rules", scene="omake_info", frames=2100, box_keys="450 down down circle 160 circle", shots=(2050,)),
    _scene("qa_manga", scene="omake_info", frames=1950, box_keys="450 circle 150 right circle", shots=(1900,)),
    _scene("sound_test", scene="sound_test", frames=1650, shots=(1580,)),
    _scene("gallery_concept", scene="gallery_concept", frames=2100, box_keys="450 circle 140 select", shots=(1450, 1720, 2050)),
    _scene("concept_detail", scene="gallery_concept", frames=2100, box_keys="450 circle 140 select", shots=(1720, 2050)),
    _scene("concept_detail2", scene="gallery_concept", frames=2100, box_keys="450 down circle 140 select", shots=(1720, 2050)),
    _scene("gallery_cg_help", scene="gallery_cg_help", frames=1650, shots=(1580,)),
    _scene("gallery_cg_entry", scene="gallery_cg_entry", frames=1850, shots=(1780,)),
    _scene("roundtable", scene="roundtable", frames=1950, mash=45, shots=(1550, 1750, 1920)),
    _scene("outstory", scene="outstory", frames=2100, mash=45, shots=(1550, 1800, 2050)),
    _scene("gochachiru", scene="gochachiru", frames=2400, mash=45, shots=(1550, 1800, 2050, 2320)),
    _scene("teaser_shisha", scene="teaser_shisha", frames=2400, mash=45, shots=(1550, 1800, 2050, 2320)),
    _scene("teaser_catch", scene="teaser_catch", frames=2450, box_keys="500 circle 250 circle", shots=(1550, 1950, 2400)),
    _scene("teaser_oni", scene="teaser_oni", frames=2600, shots=(1550, 1850, 2150, 2450)),
    _scene("fmv_rbop", scene=None, frames=4800, shots=(2600, 2950, 3400, 3850, 4300)),
    _scene("fmv_dkg", scene="omake_dkg", frames=3400, debugger=True, shots=(1900, 2200, 2600, 3000, 3350)),
    _scene("fmv_risutora", scene="omake_theater", frames=3300, box_keys="500 right right right circle", shots=(2000, 2350, 2700, 3050, 3250)),
    _scene("credits", scene="credits", frames=2000, shots=(1250, 1380, 1530, 1700, 1900)),
    _scene("dbg_menu", scene="dbg_menu", frames=1550, shots=(1480,)),

    # --- 8. Stress Saves (Cold-boot Continue -> Load Screen -> Menus -> Equip -> Status -> Zoomed Crops) ---
    _scene(
        "stress_widest_load",
        scene="load_screen",
        sav="work/saves/stress_widest.mcd",
        box_keys="450 circle",
        frames=1950,
        shots=(1450, 1900),
        kind="stress",
    ),
    _scene(
        "stress_widest_items",
        scene=None,
        sav="work/saves/stress_widest.mcd",
        route=(
            "1550 -;8 start;150 -;8 start;650 -;8 circle;550 -;"   # Continue -> Tarta Town
            "8 triangle;120 -;"                                     # Main Menu (~3030)
            "8 circle;90 -;8 down;40 -;8 circle;120 -;8 circle;90 -" # Items -> View All Items -> opened list + description (~3420)
        ),
        frames=3500,
        shots=(3030, 3260, 3440),
        kind="stress",
    ),
    _scene(
        "stress_widest_equip",
        scene=None,
        sav="work/saves/stress_widest.mcd",
        route=(
            "1550 -;8 start;150 -;8 start;650 -;8 circle;550 -;"
            "8 triangle;120 -;"
            "8 down;40 -;8 down;40 -;8 circle;90 -;8 circle;90 -;8 triangle;100 -"
        ),
        frames=3500,
        shots=(3320, 3450),
        kind="stress",
    ),
    _scene(
        "stress_widest_status",
        scene=None,
        sav="work/saves/stress_widest.mcd",
        route=(
            "1550 -;8 start;150 -;8 start;650 -;8 circle;550 -;"
            "8 triangle;120 -;"
            "8 down;40 -;8 down;40 -;8 down;40 -;8 circle;90 -;8 circle;90 -;8 left;100 -"
        ),
        frames=3550,
        shots=(3360, 3500),
        kind="stress",
    ),
    _scene(
        "stress_singular_load",
        scene="load_screen",
        sav="work/saves/stress_singular.mcd",
        box_keys="450 circle",
        frames=1950,
        shots=(1450, 1900),
        kind="stress",
    ),
    _scene(
        "stress_singular_menu",
        scene=None,
        sav="work/saves/stress_singular.mcd",
        route=(
            "1550 -;8 start;150 -;8 start;650 -;8 circle;550 -;"
            "8 triangle;120 -;"
            "8 down;40 -;8 down;40 -;8 down;40 -;8 circle;90 -;8 circle;100 -"
        ),
        frames=3450,
        shots=(3030, 3380),
        kind="stress",
    ),
    _scene(
        "stress_mid_status",
        scene=None,
        sav="work/saves/stress_mid.mcd",
        route=(
            "1550 -;8 start;150 -;8 start;650 -;8 circle;550 -;"
            "8 triangle;120 -;"
            "8 down;40 -;8 down;40 -;8 down;40 -;8 circle;90 -;8 down;40 -;8 down;40 -;8 circle;100 -"
        ),
        frames=3550,
        shots=(3030, 3490),
        kind="stress",
    ),
]


def build_sheet(shots: list[Path], out_png: Path, *, cols=2, div=1, crop=None, zoom=2):
    cmd = [
        sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "sheet.py",
        *[str(p) for p in shots],
        "--cols", str(cols),
        "--out", str(out_png),
    ]
    if crop:
        cmd.extend(["--crop", crop, "--zoom", str(zoom)])
    else:
        cmd.extend(["--div", str(div), "--zoom", str(zoom)])
    subprocess.run(cmd, cwd=ROOT, check=True)


def run_scene(spec, rom: Path, out_root: Path, cover_root: Path | None, is_jp: bool):
    name = spec["name"]
    sdir = out_root / name
    sdir.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "emu.py", str(rom),
        "--out", str(sdir),
        "--frames", str(spec["frames"]),
    ]
    needs_box_trace = bool(spec["box_keys"] or any("QUESTIONS=" in v for v in spec["extra_vars"]))
    use_debugger = spec["debugger"] or needs_box_trace or (cover_root is not None and not is_jp)
    if use_debugger:
        cmd.append("--debugger")
    if spec["scene"] is not None:
        cmd.extend(["--script", str(ROOT / "tools/debug/warp.lua"), "--var", f"SCENE='{spec['scene']}'"])
    if needs_box_trace:
        cmd.extend(["--script", str(ROOT / "tools/debug/box_trace.lua")])
        if spec["box_keys"]:
            cmd.extend(["--var", f"BOX_KEYS='{spec['box_keys']}'"])
    if cover_root is not None and not is_jp:
        cmd.extend(["--script", str(ROOT / "tools/debug/cover.lua")])
    for v in spec["extra_vars"]:
        cmd.extend(["--var", v])
    if spec["route"]:
        cmd.extend(["--route-str", spec["route"]])
    if spec["mash"]:
        cmd.extend(["--mash", str(spec["mash"]), "--mash-key", spec["mash_key"]])
    if spec["sav"]:
        cmd.extend(["--sav", str(ROOT / spec["sav"])])
    if spec["shots"]:
        cmd.extend(["--shots", ",".join(str(f) for f in spec["shots"])])

    code = pool.run_cmd(cmd, sdir / "run.log", timeout=300)
    if code != 0:
        return code

    # Collect non-trivial shot PNGs (only emu.py's fNNNNNN.png frames, never full_sheet.png!)
    frames = [p for p in sorted(sdir.glob("f*.png")) if p.stem[1:].isdigit() and p.stat().st_size > 200]
    final = sdir / "final.png"
    if not frames and final.is_file():
        frames = [final]
    if not frames:
        return 2
    # Clean any stale extra sheet files before rebuilding
    for old in sdir.glob("*sheet*.png"):
        old.unlink()

    if spec["kind"] == "dialogue":
        # Dialogue: text-box crops at --zoom 2 --cols 2 (plus full-screen context sheet at --zoom 2)
        build_sheet(frames, sdir / "sheet.png", cols=2, crop=DLG_CROP, zoom=2)
        build_sheet(frames, sdir / "full_sheet.png", cols=2, zoom=2)
    elif spec["kind"] == "stress":
        # Stress saves: full-frame menu sheet at --zoom 2 AND zoomed 2x crops of name/number/equip areas
        build_sheet(frames, sdir / "sheet.png", cols=2, zoom=2)
        build_sheet(frames, sdir / "crop_sheet.png", cols=2, crop=STRESS_CROP_MENU, zoom=2)
    else:
        build_sheet(frames, sdir / "sheet.png", cols=spec["cols"], zoom=2)

    if cover_root is not None and not is_jp:
        cdir = cover_root / name
        cdir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(sdir / "log.txt", cdir / "log.txt")

    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cover", type=Path, default=None, help="copy live TEXT coverage logs here (EN tour)")
    ap.add_argument("--jp", action="store_true", help="JP reference tour (skip cover.lua)")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--force", action="store_true", help="ignore skip markers and rerun")
    ap.add_argument("scenes", nargs="*", help="optional subset of scene names to run")
    a = ap.parse_args()

    by_name = {s["name"]: s for s in SCENES}
    if a.scenes:
        unknown = [n for n in a.scenes if n not in by_name]
        if unknown:
            sys.exit(f"Unknown scenes: {unknown}")
        selected = [by_name[n] for n in a.scenes]
    else:
        selected = SCENES

    if a.cover and not a.jp:
        a.cover.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "build/strings.tsv", a.cover / "strings.tsv")

    rom_bin = a.rom.with_suffix(".bin") if a.rom.suffix.lower() == ".cue" else a.rom
    with rom_bin.open("rb") as f:
        rom_hash = hashlib.file_digest(f, "sha1").hexdigest()[:16]
    tour_hash = hashlib.sha256((ROOT / "tools/tour.py").read_bytes()).hexdigest()[:12]

    def key_of(name):
        if a.force:
            return f"force_{rom_hash}_{tour_hash}_{name}"
        return f"{rom_hash}_{tour_hash}_{'jp' if a.jp else 'en'}_{repr(by_name[name])}"

    print(f"Running {len(selected)} tour scenes on {a.rom.name} -> {a.out} (jobs={a.jobs})...")
    res = pool.run_pool(
        [s["name"] for s in selected],
        lambda name: run_scene(by_name[name], a.rom, a.out, a.cover, a.jp),
        workers=a.jobs,
        key=None if a.force else key_of,
        marker=None if a.force else (lambda name: a.out / name / "tour.key"),
        cost=lambda name: by_name[name]["frames"],
    )
    bad = {k: v for k, v in res.items() if v not in ("ok", "skipped")}
    ok_n = sum(1 for v in res.values() if v == "ok")
    skip_n = sum(1 for v in res.values() if v == "skipped")
    print(f"Tour finished: {ok_n} ok, {skip_n} skipped, {len(bad)} failed")
    if bad:
        for k, v in sorted(bad.items()):
            print(f"  FAIL {k}: {v}")
        sys.exit(1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
