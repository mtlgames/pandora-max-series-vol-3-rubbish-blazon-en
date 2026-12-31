"""Phase 7 verification: allowed-range byte diffs on EXE and overlays, hook branch safety,
FMV subtitle cues/hooks, and docs/polish.md completion."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import archives  # noqa: E402
import insert  # noqa: E402
import latin  # noqa: E402
import limits  # noqa: E402
import pandora_lz  # noqa: E402
import subs  # noqa: E402
import text_ranges  # noqa: E402
from text_sources import EXE, u32  # noqa: E402

TREE = ROOT / "work/disc/tree"
HAS_DISC = (TREE / EXE).is_file()


def check_allowed(orig, new, ranges, name):
    """Assert every byte where orig != new lies inside at least one half-open (a, z) in ranges."""
    assert len(orig) == len(new), f"{name}: length changed {len(orig)} -> {len(new)}"
    allowed = bytearray(len(orig))
    for a, z in ranges:
        allowed[a:z] = b"\x01" * (z - a)
    bad = [i for i in range(len(orig)) if orig[i] != new[i] and not allowed[i]]
    if bad:
        spans = []
        s = e = bad[0]
        for x in bad[1:]:
            if x == e + 1:
                e = x
            else:
                spans.append((s, e + 1))
                s = e = x
        spans.append((s, e + 1))
        summary = ", ".join(f"{a:#x}..{z:#x} ({z-a}B)" for a, z in spans[:10])
        raise AssertionError(f"{name}: {len(bad)} bytes changed outside allowed ranges: {summary}")


def check_no_interior_branches(orig, base, hook_spans, name):
    """Assert no MIPS branch/jump in orig lands strictly inside any overwritten code hook span."""
    words = [w for w, in struct.iter_unpack("<I", orig)]
    for i, w in enumerate(words):
        pc = base + 4 * i
        op = w >> 26
        tgt = None
        if op in (2, 3):  # j / jal
            tgt = (pc & 0xF0000000) | ((w & 0x3FFFFFF) << 2)
        elif op in (1, 4, 5, 6, 7):  # b* relative branches
            imm = w & 0xFFFF
            if imm >= 0x8000:
                imm -= 0x10000
            tgt = pc + 4 + (imm << 2)
        if tgt is None:
            continue
        off = tgt - base
        src_off = 4 * i
        for a, z in hook_spans:
            if not (a <= src_off < z) and a < off < z:
                raise AssertionError(
                    f"{name}: branch at {pc:#x} lands inside hook span {base+a:#x}..{base+z:#x} (at {tgt:#x})"
                )


def test_polish_md_fully_ticked():
    lines = (ROOT / "docs/polish.md").read_text(encoding="utf-8").splitlines()
    unticked = [line for line in lines if line.lstrip().startswith("- [ ]")]
    assert not unticked, f"unticked items in docs/polish.md: {unticked[:5]}"


def test_subs_cues_and_asm():
    blob, labels = subs.assemble()
    assert 0 < len(blob) <= subs.CODE_MAX
    assert {"start", "frame", "decode", "blend"} <= labels.keys()
    for member, (movie, path) in subs.MOVIES.items():
        raw = subs.cue_file(movie, path)
        count = u32(raw, 0)
        assert count > 0, member
        lz = pandora_lz.compress(raw)
        assert pandora_lz.decompress(lz)[0] == raw


def pool_ranges(orig, raw_ranges):
    """Pool spans plus trailing zero word-alignment padding (as insert.place() uses)."""
    out = []
    for a, z in raw_ranges:
        pad = z
        limit = z + (-z % 4)
        while pad < limit and pad < len(orig) and orig[pad] == 0:
            pad += 1
        out.append((a, pad))
    return out


@pytest.mark.skipif(not HAS_DISC, reason="needs unpacked original disc")
def test_exe_writes_within_allowed_ranges():
    exe_file = (TREE / EXE).read_bytes()
    raw, _ = pandora_lz.decompress(exe_file[2048:])
    orig = raw[8:]
    rows = insert.script_rows()[EXE]
    body, left = insert.convert(EXE, orig, rows)
    assert not left
    new = subs.patch_exe(latin.patch(body))

    allowed = pool_ranges(orig, [rng for rngs in text_ranges.POOLS[EXE].values() for rng in rngs])
    # Relocatable item/skill/description tables + pools (subs.bin also lives inside 0x15AA0..0x15DD0 here)
    allowed.append((0x12FB8, 0x1CCBC))
    # Embedded fixed keyboard font
    allowed.append((0x5AAD0, 0x5C048))
    # latin.asm hook sites
    latin_hooks = [(0x7B80, 0x7B84), (0x7CF8, 0x7CFC), (0x7D50, 0x7D54), (0x7F70, 0x7FC8)]
    allowed.extend(latin_hooks)
    # subs.asm 5 jal hook sites
    for site in subs.HOOKS:
        off = site - 0x80010000
        allowed.append((off, off + 4))
    # SLOT_DIGIT conversion + sb immediate updates
    allowed.append((0x1233C, 0x12378))
    # All extracted and scanned pointer / lui+addiu refs for EXE rows
    extra = insert.scan_refs(orig, insert.EXE_BASE, {r.off for r in rows})
    for r in rows:
        for kind, where in list(r.refs) + extra.get(r.off, []):
            if kind in ("ptr", "rel"):
                a = int(where, 16)
                allowed.append((a, a + 4))
            elif kind == "hi":
                a, b = (int(x, 16) for x in where.split("+"))
                allowed.append((a, a + 2))
                allowed.append((b, b + 2))

    check_allowed(orig, new, allowed, EXE)
    check_no_interior_branches(orig, insert.EXE_BASE, [(0x7F70, 0x7FC8)], EXE)


@pytest.mark.skipif(not HAS_DISC, reason="needs unpacked original disc")
def test_overlay_writes_within_allowed_ranges():
    rows_by_key = insert.script_rows()
    ov_keys = [k for k in rows_by_key if k.startswith("OVERLAY.")]
    srcs = limits.sources(set(ov_keys))
    for key in sorted(ov_keys):
        orig = srcs[key]
        rows = rows_by_key[key]
        new, left = insert.convert(key, orig, rows)
        assert not left, (key, left)
        stem = Path(key).stem
        allowed = pool_ranges(orig, [rng for rngs in text_ranges.POOLS.get(stem, {}).values() for rng in rngs])
        extra = insert.scan_refs(orig, insert.OVERLAY_BASE, {r.off for r in rows})
        for r in rows:
            for kind, where in list(r.refs) + extra.get(r.off, []):
                if kind == "ptr":
                    a = int(where, 16)
                    allowed.append((a, a + 4))
                elif kind == "hi":
                    a, b = (int(x, 16) for x in where.split("+"))
                    allowed.append((a, a + 2))
                    allowed.append((b, b + 2))
        hook_spans = []
        if key == "OVERLAY.GRP/LBSM_O.LZ":
            for off in (0x0E74, 0x0E90, 0x0F04, 0x0F20, 0x0F94, 0x0FB0, 0x1024, 0x1040, 0x5E80):
                allowed.append((off, off + 2))
            # Writable 0x30-byte full-name buffers extend past the short JP default "角川太郎" (8 bytes)
            allowed.extend([(0x1155C, 0x1158C), (0x11A10, 0x11A40)])
        if key == "OVERLAY.GRP/NAME.BIN":
            # Two adjacent functions: 0xC40..0xC98 (load) and 0xC98..0xCD0 (untrim), each keeps its own entry point
            hook_spans = [(0x690, 0x6E4), (0x984, 0x9BC), (0xC40, 0xC98), (0xC98, 0xCD0)]
            allowed.extend(hook_spans)
            allowed.append((0xD9C, 0xEC8))
        check_allowed(orig, new, allowed, key)
        if hook_spans:
            check_no_interior_branches(orig, insert.OVERLAY_BASE, hook_spans, key)


@pytest.mark.skipif(not HAS_DISC, reason="needs unpacked original disc")
def test_dummy_overlays_for_subs_are_4_bytes_originally():
    ov = archives.Archive((TREE / "RUBBISH/OVERLAY.GRP").read_bytes())
    by_name = {m.name.upper(): ov.read(i) for i, m in enumerate(ov.members)}
    for member in subs.MOVIES:
        assert member in by_name and len(by_name[member]) == 4
