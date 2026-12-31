"""PS1 memory-card save editor for Pandora Max Series Vol. 3: Rubbish Blazon.

    python -X utf8 tools/debug/save.py inspect work/saves/base.mcd
    python -X utf8 tools/debug/save.py edit work/saves/base.mcd work/saves/out.mcd --loc tarta --money 999999 --level 50
    python -X utf8 tools/debug/save.py make-cases [--rom build/rubbish_blazon_en.cue]

Always edits from a genuine game-written PS1 memory card (base.mcd) and recalculates PS1 directory frame XOR
checksums + the SC header Shift-JIS playtime display. Schema & offsets live in tools/debug/save_layout.json.
"""
import argparse
import json
import shutil
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAYOUT = json.loads((HERE / "save_layout.json").read_text(encoding="utf-8"))

CARD_SIZE = LAYOUT["card"]["size"]
BLOCK_SIZE = LAYOUT["card"]["block_size"]
FRAME_SIZE = LAYOUT["card"]["frame_size"]
PRODUCT_NAME = LAYOUT["card"]["product_filename"].encode("ascii")
PAYLOAD_MAGIC = LAYOUT["slot_header"]["payload_magic"].encode("ascii")
GAME_TAG = LAYOUT["slot_header"]["game_tag"].encode("ascii")
CHAR_BASES = [int(c["base"], 16) for c in LAYOUT["characters"]]
PRESETS = LAYOUT["location_presets"]


def _xor_checksum(frame: bytes) -> int:
    x = 0
    for b in frame[: FRAME_SIZE - 1]:
        x ^= b
    return x


def fix_card_checksums(card: bytearray) -> None:
    """Recompute PS1 memory-card block-0 directory frame XOR checksums."""
    for i in range(16):
        off = i * FRAME_SIZE
        card[off + FRAME_SIZE - 1] = _xor_checksum(card[off : off + FRAME_SIZE])


def find_save_slot(card: bytes) -> tuple[int, int]:
    """Return (slot_index 1..15, data_abs_offset) for the first Rubbish Blazon save on card."""
    if len(card) != CARD_SIZE:
        raise ValueError(f"Expected {CARD_SIZE}-byte PS1 memory card, got {len(card)}")
    for slot in range(1, 16):
        ent = card[slot * FRAME_SIZE : (slot + 1) * FRAME_SIZE]
        if ent[0] == 0x51 and PRODUCT_NAME in ent[10:32]:
            blk = slot * BLOCK_SIZE
            # Match 0x8001A758 header skip
            icon_frames = card[blk + 2] & 3
            hdr_off = blk + 0x80 + icon_frames * 0x80
            if card[hdr_off : hdr_off + 16] != PAYLOAD_MAGIC:
                raise ValueError(f"Slot {slot} missing {PAYLOAD_MAGIC!r} at +0x{hdr_off - blk:X}")
            if card[hdr_off + 16 : hdr_off + 20] != GAME_TAG:
                raise ValueError(f"Slot {slot} tag mismatch: {card[hdr_off + 16 : hdr_off + 20]!r}")
            slen = struct.unpack_from("<I", card, hdr_off + 20)[0]
            data_off = hdr_off + 24 + slen
            return slot, data_off
    raise ValueError("No Rubbish Blazon save slot found on memory card")


def _encode_fullwidth_digits(n: int, width: int) -> bytes:
    s = f"{n:0{width}d}"[-width:]
    out = bytearray()
    for ch in s:
        out += bytes([0x82, 0x4F + (ord(ch) - ord("0"))])
    return bytes(out)


def _update_sc_playtime(card: bytearray, slot: int, frames: int) -> None:
    """Update the Shift-JIS HHH:MM:SS playtime inside the PS1 SC header (matches 0x8001A244)."""
    secs = frames // 60
    h = min(999, secs // 3600)
    m = (secs // 60) % 60
    s = secs % 60
    blk = slot * BLOCK_SIZE
    # Title string starts at blk+4; playtime '０００：００：００' starts at blk+0x22
    pt_off = blk + int(LAYOUT["slot_header"]["sc_playtime_off"], 16)
    pt = _encode_fullwidth_digits(h, 3) + b"\x81\x46" + _encode_fullwidth_digits(m, 2) + b"\x81\x46" + _encode_fullwidth_digits(s, 2)
    card[pt_off : pt_off + len(pt)] = pt


def _set_tagged_sjis(card: bytearray, off: int, max_len: int, text: str) -> None:
    raw = text.encode("cp932")
    if len(raw) > max_len - 2:
        raise ValueError(f"String {text!r} ({len(raw)} bytes) exceeds max {max_len - 2}")
    card[off] = 0x01
    card[off + 1 : off + max_len] = b"\x00" * (max_len - 1)
    card[off + 1 : off + 1 + len(raw)] = raw


def _get_tagged_sjis(card: bytes, off: int, max_len: int) -> str:
    chunk = card[off + 1 : off + max_len]
    end = chunk.find(b"\x00")
    if end != -1:
        chunk = chunk[:end]
    return chunk.decode("cp932", "replace")


def _set_bit(card: bytearray, base: int, bit_idx: int, val: int) -> None:
    b = base + (bit_idx >> 3)
    m = 1 << (bit_idx & 7)
    if val:
        card[b] |= m
    else:
        card[b] &= ~m & 0xFF


def inspect_save(path: Path) -> dict:
    card = path.read_bytes()
    slot, sd = find_save_slot(card)
    playtime = struct.unpack_from("<I", card, sd + 0x0000)[0]
    title_idx, file_idx, label_idx = struct.unpack_from("<HHI", card, sd + 0x0006)
    money = struct.unpack_from("<I", card, sd + 0x002A)[0]
    party = [struct.unpack_from("<b", card, sd + 0x002E + i)[0] for i in range(4)]
    chars = []
    for meta, base in zip(LAYOUT["characters"], CHAR_BASES):
        lv, exp, mhp, hp, mmp, mp, st, df, it, ag, eq0, eq1, eq2 = struct.unpack_from("<BIHHHHHHHHHHH", card, sd + base)
        chars.append({
            "name": meta["name"], "level": lv, "exp": exp,
            "hp": f"{hp}/{mhp}", "mp": f"{mp}/{mmp}",
            "stats": [st, df, it, ag], "equip": [eq0, eq1, eq2],
        })
    return {
        "slot": slot,
        "data_off": hex(sd),
        "playtime_frames": playtime,
        "title_idx": title_idx,
        "file_idx": file_idx,
        "label_idx": label_idx,
        "money": money,
        "party": party,
        "hero_name": _get_tagged_sjis(card, sd + 0x09FC, 36),
        "hero_nick": _get_tagged_sjis(card, sd + 0x0A20, 36),
        "pril_name": _get_tagged_sjis(card, sd + 0x0ACB, 36),
        "items_nonzero": sum(1 for b in card[sd + 0x0032 : sd + 0x0032 + 1152] if b),
        "characters": chars,
    }


def edit_save(
    base_mcd: Path,
    out_mcd: Path,
    *,
    loc: str | None = None,
    title_idx: int | None = None,
    file_idx: int | None = None,
    label_idx: int | None = None,
    money: int | None = None,
    party: list[int] | None = None,
    level: int | None = None,
    hp: int | None = None,
    mp: int | None = None,
    stats: int | None = None,
    all_items: int | None = None,
    all_categories: int | None = None,
    items: dict[int, int] | None = None,
    equip_map: dict[int, tuple[int, int, int]] | None = None,
    story_flags: dict[int, int] | None = None,
    unlock_all: bool = False,
    hero_name: str | None = None,
    hero_nick: str | None = None,
    pril_name: str | None = None,
    playtime_frames: int | None = None,
) -> Path:
    card = bytearray(base_mcd.read_bytes())
    slot, sd = find_save_slot(card)

    if loc is not None:
        if loc not in PRESETS:
            raise ValueError(f"Unknown location preset {loc!r}; choose from {sorted(PRESETS)}")
        p = PRESETS[loc]
        title_idx = p["title_idx"] if title_idx is None else title_idx
        file_idx = p["file_idx"] if file_idx is None else file_idx
        label_idx = p["label_idx"] if label_idx is None else label_idx

    cur_t, cur_f, cur_l = struct.unpack_from("<HHI", card, sd + 0x0006)
    struct.pack_into(
        "<HHI", card, sd + 0x0006,
        cur_t if title_idx is None else title_idx,
        cur_f if file_idx is None else file_idx,
        cur_l if label_idx is None else label_idx,
    )

    if playtime_frames is not None:
        struct.pack_into("<I", card, sd + 0x0000, playtime_frames)
        _update_sc_playtime(card, slot, playtime_frames)

    if money is not None:
        struct.pack_into("<I", card, sd + 0x002A, max(0, min(9999999, money)))

    if party is not None:
        if len(party) != 4:
            raise ValueError("party must have 4 slots (-1 for empty)")
        for i, cid in enumerate(party):
            struct.pack_into("<b", card, sd + 0x002E + i, cid)

    if all_items is not None:
        qty = max(0, min(99, all_items))
        for i in range(1, 200):
            card[sd + 0x0032 + i] = qty
    if all_categories is not None:
        qty = max(0, min(99, all_categories))
        for lo, hi in ((1, 100), (100, 124), (200, 227), (300, 346), (400, 412), (500, 512), (600, 615), (700, 752), (900, 956)):
            for i in range(lo, hi):
                card[sd + 0x0032 + i] = qty
    if items:
        for idx, qty in items.items():
            card[sd + 0x0032 + idx] = max(0, min(99, qty))

    if unlock_all:
        card[sd + 0x0534 : sd + 0x0534 + 125] = b"\xFF" * 125  # seen_items
        card[sd + 0x05B1 : sd + 0x05B1 + 128] = b"\xFF" * 128  # gallery_flags
        card[sd + 0x0631 : sd + 0x0631 + 64] = b"\xFF" * 64    # monster_flags

    if story_flags:
        for idx, val in story_flags.items():
            _set_bit(card, sd + 0x04B2, idx, val)

    for cid, base in enumerate(CHAR_BASES):
        lv, exp, mhp, chp, mmp, cmp_, st, df, it, ag = struct.unpack_from("<BIHHHHHHHH", card, sd + base)
        if level is not None:
            lv = max(1, min(99, level))
            exp = min(99999999, lv * lv * 100)
        if hp is not None:
            mhp = chp = max(1, min(999, hp))
        if mp is not None:
            mmp = cmp_ = max(0, min(999, mp))
        if stats is not None:
            st = df = it = ag = max(1, min(500, stats))
        struct.pack_into("<BIHHHHHHHH", card, sd + base, lv, exp, mhp, chp, mmp, cmp_, st, df, it, ag)
        if equip_map and cid in equip_map:
            struct.pack_into("<HHH", card, sd + base + 21, *equip_map[cid])

    if hero_name is not None:
        _set_tagged_sjis(card, sd + 0x09FC, 36, hero_name)
    if hero_nick is not None:
        _set_tagged_sjis(card, sd + 0x0A20, 36, hero_nick)
    if pril_name is not None:
        _set_tagged_sjis(card, sd + 0x0ACB, 36, pril_name)

    fix_card_checksums(card)
    out_mcd.parent.mkdir(parents=True, exist_ok=True)
    out_mcd.write_bytes(card)
    return out_mcd


def ensure_base_mcd(base_mcd: Path, rom: Path) -> Path:
    """Create work/saves/base.mcd by warping to KYARA.DAT @ SAVE and saving in-game if missing."""
    if base_mcd.is_file():
        return base_mcd
    out_dir = ROOT / "work/qa/_make_base_save"
    cmd = [
        sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "emu.py", str(rom),
        "--out", str(out_dir),
        "--script", str(HERE / "warp.lua"),
        "--var", "SCENE='save_screen'",
        "--route-str", "1300 -;8 circle;150 -;8 circle;150 -;8 circle;300 -",
    ]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit(f"Failed to generate base save:\n{r.stdout[-1000:]}{r.stderr[-1000:]}")
    mcd = out_dir / "memcard1.mcd"
    find_save_slot(mcd.read_bytes())  # verify valid save written
    base_mcd.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(mcd, base_mcd)
    return base_mcd


def make_cases(rom: Path, out_dir: Path) -> list[Path]:
    base = ensure_base_mcd(out_dir / "base.mcd", rom)
    made = []
    # 1. Tarta Town mid-game save (4 party members, mid stats, items)
    made.append(edit_save(
        base, out_dir / "case_tarta_mid.mcd",
        loc="tarta", money=54321, party=[0, 1, 2, 3],
        level=25, hp=350, mp=150, stats=75, all_items=10, playtime_frames=60 * 3600 * 5 + 60 * 60 * 23,
    ))
    # 2. Setima Town max-stats save (max money, max lv 99, HP/MP 999, full encyclopedia/gallery)
    made.append(edit_save(
        base, out_dir / "case_setima_max.mcd",
        loc="setima", money=9999999, party=[0, 1, 2, 4],
        level=99, hp=999, mp=999, stats=500, all_items=99, unlock_all=True,
        playtime_frames=60 * 3600 * 99 + 60 * 60 * 59 + 60 * 59,
    ))
    # 3. Custom hero/nick/pril names in Tarta Town (verifies name persistence on load)
    made.append(edit_save(
        base, out_dir / "case_custom_name.mcd",
        loc="tarta", money=1, party=[0, 1, -1, -1],
        level=10, hp=120, mp=50, stats=30, items={1: 1, 2: 99},
        hero_name="ＷＷＷＷＷＷ", hero_nick="ＷＷ", pril_name="ＰＲＩＬ",
    ))
    return made


def make_stress(rom: Path, out_dir: Path) -> list[Path]:
    base = ensure_base_mcd(out_dir / "base.mcd", rom)
    made = []
    # 1. Widest names, equipment, title, max numbers, full inventory & encyclopedia
    made.append(edit_save(
        base, out_dir / "stress_widest.mcd",
        loc="tarta", title_idx=7, money=9999999, party=[0, 1, 2, -1],
        level=99, hp=999, mp=999, stats=500, all_categories=99, unlock_all=True,
        equip_map={
            0: (89, 216, 337),  # Sacred Tree Staff, Matador's Muleta, Hero-Brand Cloak
            1: (122, 0, 314),   # Earth Dragon Fang, Great Tree Armor
            2: (57, 210, 331),  # Sword of Madness, Battle Umbrella, Cinderella Dress
            3: (115, 0, 337),   # Thunder God Drum, Hero-Brand Cloak
            4: (40, 217, 314),  # Dragon Fauchard, Shoulder Shield, Great Tree Armor
        },
        hero_name="WWWWWWWW", hero_nick="WWWWWWWW", pril_name="WWWWWWWW",
        playtime_frames=60 * 3600 * 999 + 60 * 60 * 59 + 60 * 59,
    ))
    # 2. Singular values (1 dawa, qty 1, Lv 1, 1-letter name, 1 party member)
    made.append(edit_save(
        base, out_dir / "stress_singular.mcd",
        loc="setima", money=1, party=[0, -1, -1, -1],
        level=1, hp=10, mp=0, stats=1, all_categories=1, unlock_all=False,
        hero_name="A", hero_nick="A", pril_name="A",
        playtime_frames=60,
    ))
    # 3. Normal mid-game 3-member party (Alfred, Irisha, Phorkyas) & standard English names
    made.append(edit_save(
        base, out_dir / "stress_mid.mcd",
        loc="tarta", money=54321, party=[0, 1, 2, -1],
        level=50, hp=500, mp=250, stats=150, all_categories=10, unlock_all=True,
        hero_name="Alfred", hero_nick="Al", pril_name="Prill",
        playtime_frames=60 * 3600 * 12 + 60 * 60 * 34 + 60 * 56,
    ))
    return made


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ins = sub.add_parser("inspect", help="print decoded fields of a .mcd save")
    p_ins.add_argument("mcd", type=Path)

    p_ed = sub.add_parser("edit", help="edit a base .mcd and write a new .mcd")
    p_ed.add_argument("base_mcd", type=Path)
    p_ed.add_argument("out_mcd", type=Path)
    p_ed.add_argument("--loc", choices=sorted(PRESETS))
    p_ed.add_argument("--title-idx", type=int)
    p_ed.add_argument("--file-idx", type=int)
    p_ed.add_argument("--label-idx", type=int)
    p_ed.add_argument("--money", type=int)
    p_ed.add_argument("--party", help="4 comma-separated char ids (-1..4), e.g. 0,1,2,3")
    p_ed.add_argument("--level", type=int)
    p_ed.add_argument("--hp", type=int)
    p_ed.add_argument("--mp", type=int)
    p_ed.add_argument("--stats", type=int)
    p_ed.add_argument("--all-items", type=int)
    p_ed.add_argument("--unlock-all", action="store_true")
    p_ed.add_argument("--hero-name")
    p_ed.add_argument("--hero-nick")
    p_ed.add_argument("--pril-name")
    p_ed.add_argument("--playtime-frames", type=int)

    p_mc = sub.add_parser("make-cases", help="generate standard Phase 2/8 edited save cases in work/saves/")
    p_mc.add_argument("--rom", type=Path, default=ROOT / "build/rubbish_blazon_en.cue")
    p_mc.add_argument("--out-dir", type=Path, default=ROOT / "work/saves")

    p_ms = sub.add_parser("make-stress", help="generate Phase 8 stress saves in work/saves/stress_*.mcd")
    p_ms.add_argument("--rom", type=Path, default=ROOT / "build/rubbish_blazon_en.cue")
    p_ms.add_argument("--out-dir", type=Path, default=ROOT / "work/saves")

    a = ap.parse_args()
    if a.cmd == "inspect":
        print(json.dumps(inspect_save(a.mcd), ensure_ascii=False, indent=2))
    elif a.cmd == "edit":
        party = [int(x) for x in a.party.split(",")] if a.party else None
        out = edit_save(
            a.base_mcd, a.out_mcd,
            loc=a.loc, title_idx=a.title_idx, file_idx=a.file_idx, label_idx=a.label_idx,
            money=a.money, party=party, level=a.level, hp=a.hp, mp=a.mp, stats=a.stats,
            all_items=a.all_items, unlock_all=a.unlock_all,
            hero_name=a.hero_name, hero_nick=a.hero_nick, pril_name=a.pril_name,
            playtime_frames=a.playtime_frames,
        )
        print(f"wrote {out}")
    elif a.cmd == "make-cases":
        for p in make_cases(a.rom, a.out_dir):
            print(f"wrote {p}")
    elif a.cmd == "make-stress":
        for p in make_stress(a.rom, a.out_dir):
            print(f"wrote {p}")


if __name__ == "__main__":
    main()
