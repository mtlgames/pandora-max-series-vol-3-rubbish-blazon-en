"""Phase 7 verification:
- romdiff.py selftest and full temp-built disc verification (unpack built BIN/CUE with dumpsxiso,
  compare every disc file and decoded archive/PCK leaf against the original disc: exact leaf set,
  only intended leaves changed, and tight romdiff allowed-range + write checks on every changed leaf:
  EXE, all overlays, VM .DAT scripts, .TXT lists, SL_NAME2.BIN, ending songs, LBSS/LBSO records &
  bonus files, 21 fonts, all redrawn pictures, and the 3 FMV subtitle cue overlays);
- MIPS branch-into-hook-interior safety check;
- automated MIPS execution test for OVERLAY.GRP/NAME.BIN's four Latin keyboard routines (name.asm);
- docs/polish.md completion."""
import filecmp
import struct
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import archives  # noqa: E402
import build  # noqa: E402
import gfx  # noqa: E402
import insert  # noqa: E402
import latin  # noqa: E402
import pandora_lz  # noqa: E402
import patches  # noqa: E402
import romdiff  # noqa: E402
import subs  # noqa: E402
import text_ranges  # noqa: E402
from text_sources import EXE, u32  # noqa: E402

TREE = ROOT / "work/disc/tree"
DUMP = ROOT / f"rom/{build.ROM}.bin"
HAS_DISC = DUMP.is_file() and build.ISO_TOOLS.is_dir()


def assert_romdiff(orig, new, allowed, writes, name):
    """Run romdiff.check with exact length equality and raise a clear failure on any error."""
    assert len(orig) == len(new), f"{name}: length changed {len(orig)} -> {len(new)}"
    ranges = [range(a, z) for a, z in allowed]
    errs, _ = romdiff.check(orig, new, ranges, writes)
    assert not errs, f"{name}: " + "; ".join(errs[:15])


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


def row_slot_spans(orig, rows, end_fn, writable=lambda r: False):
    """Exact byte spans that insert.place() may write for each row in `rows`."""
    record = insert.steps(rows)
    spans = []
    for r in rows:
        if r.value() is None:
            continue
        stop = r.off + r.size
        zeros = stop
        while zeros < len(orig) and not orig[zeros]:
            zeros += 1
        if writable(r):
            spans.append((r.off, max(stop, zeros)))
        else:
            spare = min(zeros, r.off + record[r.id] if r.id in record else stop + 1 + -(stop + 1) % 4)
            spans.append((r.off, max(stop + end_fn(r), spare)))
    return spans


def assemble_diff_spans(asm_path, size):
    """Assemble an in-place armips patch onto all-00 and all-FF buffers to get exact touched spans."""
    changed = bytearray(size)
    with tempfile.TemporaryDirectory(dir=ROOT / "work") as tmp:
        tmp = Path(tmp)
        target = "main.bin" if asm_path.name == "latin.asm" else "name.bin"
        for fill in (0x00, 0xFF):
            buf = bytes([fill]) * size
            (tmp / target).write_bytes(buf)
            build.run(ROOT / "tools/armips/armips.exe", asm_path, "-erroronwarning", cwd=tmp)
            out = (tmp / target).read_bytes()
            for i, b in enumerate(out):
                if b != fill:
                    changed[i] = 1
    spans = []
    i = 0
    while i < size:
        if changed[i]:
            j = i + 1
            while j < size and changed[j]:
                j += 1
            spans.append((i, j))
            i = j
        else:
            i += 1
    return spans


def walk_leaves(top_name, orig_data, new_data, parent=()):
    """Verify two archive trees have identical structure and yield (pos, name, orig_bytes, new_bytes) per leaf."""
    oa, na = archives.Archive(orig_data), archives.Archive(new_data)
    assert [m.name for m in oa.members] == [m.name for m in na.members], f"{top_name}{parent}: directory changed"
    if not orig_data.startswith(archives.MAGIC):
        for i in range(len(oa.members)):
            o_tag = u32(orig_data, oa.directory + 12 * i) >> 16
            n_tag = u32(new_data, na.directory + 12 * i) >> 16
            assert o_tag == n_tag, f"{top_name}{parent}[{i}]: header tag changed {o_tag:#x} -> {n_tag:#x}"
    for i, m in enumerate(oa.members):
        od, nd = oa.read(i), na.read(i)
        pos = parent + (i,)
        if od.startswith(archives.MAGIC):
            assert nd.startswith(archives.MAGIC), f"{top_name}{pos}: nested bundle lost DATALINKER magic"
            yield from walk_leaves(top_name, od, nd, pos)
        else:
            yield pos, m.name, od, nd


def verify_tim_stream(orig, new, redrawn_keys, label, seen_pics=None):
    """Verify one TIM or concatenated TIMs (.FUS / decompressed .SFL/.Z32): only pixel payloads of redrawn TIMs differ."""
    assert len(orig) == len(new), f"{label}: length changed {len(orig)} -> {len(new)}"
    pos = 0
    matched = 0
    while pos + 8 <= len(orig) and u32(orig, pos) == 0x10:
        try:
            pic = gfx.Picture(orig[pos:])
        except (ValueError, KeyError, IndexError):
            break
        end = pos + pic.end
        o_tim, n_tim = orig[pos:end], new[pos:end]
        if o_tim in redrawn_keys:
            matched += 1
            if seen_pics is not None:
                seen_pics.add(o_tim)
            pixel_spans = [(at, at + sz) for _, _, _, _, at, sz, _ in pic.parts]
            assert_romdiff(o_tim, n_tim, pixel_spans, [], f"{label}@{pos:#x}")
            assert n_tim == redrawn_keys[o_tim][0], f"{label}@{pos:#x}: mismatch vs redrawn TIM"
        else:
            assert o_tim == n_tim, f"{label}@{pos:#x}: untouched TIM modified"
        nxt = end + (-end % 4)
        assert orig[end:nxt] == new[end:nxt], f"{label}@{end:#x}: alignment pad modified"
        pos = nxt
    assert orig[pos:] == new[pos:], f"{label}@{pos:#x}: trailing bytes after TIMs modified"
    assert matched > 0, f"{label}: changed TIM stream had no redrawn TIM"


def verify_div(orig, new, redrawn_keys, label, seen_pics=None):
    """Verify a redrawn .DIV: header, tile geometry and CLUT intact; only pixel payload(s) changed."""
    assert orig in redrawn_keys, f"{label}: changed .DIV is not in redrawn pictures"
    if seen_pics is not None:
        seen_pics.add(orig)
    assert new == redrawn_keys[orig][0], f"{label}: mismatch vs redrawn .DIV"
    assert orig[:8] == new[:8] and orig[12:16] == new[12:16], f"{label}: .DIV header changed"
    w, h, count = struct.unpack_from("<HHH", orig)
    bpp = (4, 8, 16)[orig[7]]
    packed = orig[15] == 2
    if not packed:
        pic = gfx.Picture(orig)
        pixel_spans = [(at, at + sz) for _, _, _, _, at, sz, _ in pic.parts]
        assert_romdiff(orig, new, pixel_spans, [], label)
        return
    o_clut, n_clut = u32(orig, 8), u32(new, 8)
    assert orig[o_clut:] == new[n_clut:], f"{label}: .DIV CLUT/trailer modified"
    for i in range(count):
        base = 16 + 16 * i
        assert orig[base:base + 8] == new[base:base + 8], f"{label}: tile {i} geometry changed"
        assert orig[base + 12:base + 16] == new[base + 12:base + 16], f"{label}: tile {i} flags changed"
        tw, th = struct.unpack_from("<HH", new, base)
        at = u32(new, base + 8)
        raw, _ = pandora_lz.decompress(new[at:])
        assert len(raw) == tw * th * bpp // 8, f"{label}: tile {i} bad unpacked size"


def verify_ani(orig, new, redrawn_keys, label, seen_pics=None):
    """Verify a redrawn .ANI: header, frame metadata and palettes intact; only redrawn frame pixels changed."""
    assert orig[:16] == new[:16], f"{label}: .ANI header changed"
    o_frames, n_frames = list(gfx.ani_frames(orig)), list(gfx.ani_frames(new))
    assert len(o_frames) == len(n_frames)
    o_tims, n_tims = gfx.ani_tims(orig), gfx.ani_tims(new)
    matched = 0
    for i, ((_, _, clut, bpp, ow, oh, oraw), (_, _, _, _, nw, nh, nraw)) in enumerate(zip(o_frames, n_frames)):
        base = 16 + 16 * i
        assert orig[base:base + 8] == new[base:base + 8], f"{label}#{i}: frame geometry changed"
        assert orig[base + 12:base + 16] == new[base + 12:base + 16], f"{label}#{i}: frame timing changed"
        assert (ow, oh) == (nw, nh) and len(oraw) == len(nraw)
        assert oraw[:clut] == nraw[:clut], f"{label}#{i}: frame palette changed"
        if o_tims[i] in redrawn_keys:
            matched += 1
            if seen_pics is not None:
                seen_pics.add(o_tims[i])
            assert n_tims[i] == redrawn_keys[o_tims[i]][0], f"{label}#{i}: mismatch vs redrawn frame"
        else:
            assert oraw == nraw, f"{label}#{i}: untouched frame modified"
    assert matched > 0, f"{label}: changed .ANI had no redrawn frame"


def verify_battle_bin(orig, new, redrawn_keys, label, seen_pics=None):
    """Verify BDAT.GRP/BW.BIN: block count intact, untouched blocks identical, redrawn block is pixel-only TIM."""
    assert u32(orig, 0) == u32(new, 0), f"{label}: block count changed"
    o_blocks, n_blocks = gfx.blocks(orig), gfx.blocks(new)
    assert len(o_blocks) == len(n_blocks)
    matched = 0
    for i, (ob, nb) in enumerate(zip(o_blocks, n_blocks)):
        if ob in redrawn_keys:
            matched += 1
            verify_tim_stream(ob, nb, redrawn_keys, f"{label}#{i}", seen_pics)
        else:
            assert ob == nb, f"{label}#{i}: untouched block modified"
    assert matched > 0, f"{label}: changed battle BIN had no redrawn block"


def resolve_hi(data, where, base):
    """Resolve a MIPS LUI + ADDIU/ORI/SB pair to a file offset."""
    a, b = (int(x, 16) for x in where.split("+"))
    hi = (u32(data, a) & 0xFFFF) << 16
    lo_w = u32(data, b)
    op = lo_w >> 26
    low = lo_w & 0xFFFF
    if op in (9, 40):  # addiu / sb (signed imm16)
        imm = low - 0x10000 if low >= 0x8000 else low
    elif op == 13:  # ori (unsigned imm16)
        imm = low
    else:
        raise AssertionError(f"unexpected hi/lo op {op:#x} at {where}")
    return hi + imm - base


def verify_code_rows_resolved(key, orig, new, rows, base):
    """Assert every row with English in EXE or an overlay resolves via every ref (or r.off) to its English bytes."""
    rel_bases = {}
    if base == insert.EXE_BASE:
        for targets, _ in text_ranges.tables(orig):
            rel_bases.update({where: target - u32(orig, where) for target, where in targets.items()})
    extra = insert.scan_refs(orig, base, {r.off for r in rows})
    expected = sum(1 for r in rows if r.value() is not None)
    checked = 0
    for r in rows:
        v = r.value()
        if v is None:
            continue
        merged = list(r.refs)
        seen = {(k, w) for k, w in merged}
        for k, w in extra.get(r.off, ()):
            if (k, w) not in seen:
                merged.append([k, w])
                seen.add((k, w))
        if merged:
            for kind, where in merged:
                if kind == "rel":
                    w_off = int(where, 16)
                    at = (u32(new, w_off) + rel_bases[w_off]) & 0xFFFFFFFF
                elif kind == "ptr":
                    at = u32(new, int(where, 16)) - base
                elif kind == "hi":
                    at = resolve_hi(new, where, base)
                else:
                    raise AssertionError(f"{key}: unexpected ref kind {kind} for {r.id}")
                assert 0 <= at <= len(new) - len(v) - 1, f"{key}: {r.id} ref {kind}:{where} -> out of range {at:#x}"
                assert new[at:at + len(v) + 1] == v + b"\x00", (
                    f"{key}: {r.id} ref {kind}:{where} -> {new[at:at + len(v) + 1]!r}, expected {v + b'\\x00'!r}"
                )
        else:
            assert new[r.off:r.off + len(v) + 1] == v + b"\x00", (
                f"{key}: {r.id} at {r.off:#x} -> {new[r.off:r.off + len(v) + 1]!r}, expected {v + b'\\x00'!r}"
            )
        if base == insert.EXE_BASE and r.off in insert.SLOT_DIGIT:
            sb = insert.SLOT_DIGIT[r.off]
            d_at = resolve_hi(new, f"{sb - 4:X}+{sb:X}", base)
            assert new[d_at:d_at + 1] == b"1" and new[d_at - 5:d_at] in (b"Slot ", b"slot "), (
                f"{key}: SLOT_DIGIT for {r.id} points to {new[d_at - 5:d_at + 2]!r}"
            )
        checked += 1
    assert checked == expected, f"{key}: checked {checked} rows, expected {expected}"
    return checked


def verify_text_leaf(key, orig, new, rows):
    """Verify a decoded text leaf against its original bytes with tight romdiff/structural checks and English resolution."""
    stem = Path(key).stem
    expected = sum(1 for r in rows if r.value() is not None)
    if key.startswith("OVERLAY."):
        allowed = row_slot_spans(orig, rows, lambda r: 1,
                                 writable=lambda r: key == "OVERLAY.GRP/LBSM_O.LZ" and r.kind == "names")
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
        writes = []
        hook_spans = []
        if key == "OVERLAY.GRP/LBSM_O.LZ":
            for hi_off, lo_off in ((0x0E74, 0x0E90), (0x0F04, 0x0F20), (0x0F94, 0x0FB0), (0x1024, 0x1040)):
                writes.append((hi_off, b"\x81\x00", b"\x20\x00", f"joiner_hi@{hi_off:#x}"))
                writes.append((lo_off, b"\x45\x00", b"\x00\x00", f"joiner_lo@{lo_off:#x}"))
            writes.append((0x5E80, b"\xB1\xFF", b"\xA7\xFF", "status_details_x"))
            writes.append((0xAECC, b"\x18\x00", b"\x10\x00", "equip_stats_x"))
        elif key == "OVERLAY.GRP/NAME.BIN":
            hook_spans = [(0x690, 0x6E4), (0x984, 0x9BC), (0xC40, 0xC98), (0xC98, 0xCD0)]
            asm_spans = assemble_diff_spans(ROOT / "tools/name.asm", len(orig))
            assert asm_spans == [(0x690, 0x6E4), (0x984, 0x9BC), (0xC40, 0xCD0)], asm_spans
            allowed.extend(asm_spans)
            grid = bytearray()
            for line in insert.NAME_GRID:
                for ch in line:
                    grid += b"\x81\x40" if ch == " " else bytes([0x80, ord(ch)])
                grid += b"\x01\x07"
            writes.append((0xD9C, orig[0xD9C:0xEC8], bytes(grid), "name_grid"))
        assert_romdiff(orig, new, allowed, writes, key)
        if hook_spans:
            check_no_interior_branches(orig, insert.OVERLAY_BASE, hook_spans, key)
        return verify_code_rows_resolved(key, orig, new, rows, insert.OVERLAY_BASE)

    if key.startswith(("LBSS.", "LBSO.")):
        width = {"QDAT": 50, "ADAT": 230, "DDAT": 350, "SDAT": 350, "RDAT": 350}.get(stem)
        checked = 0
        if width:
            allowed = [(r.off, r.off + width) for r in rows]
            assert_romdiff(orig, new, allowed, [], key)
            for r in rows:
                v = r.value()
                if v is None:
                    continue
                cut = v[:v.rindex(b" ", 0, width - 1)] if len(v) >= width else v
                assert new[r.off:r.off + width] == cut.ljust(width, b"\x00"), f"{key}: {r.id} record mismatch"
                checked += 1
        else:
            r, = rows
            assert r.off == 20 and u32(new, 0) == len(new) - 4, f"{key}: bad bonus size header"
            assert new[4:20] == orig[4:20], f"{key}: bonus header 4..20 modified"
            assert new[-4:] == b"\x00\x00\x00\x00", f"{key}: missing bonus trailer"
            v = r.value()
            expected_body = orig[4:20] + v + bytes(4) + bytes(-(len(v) + 4) % 4)
            assert new == struct.pack("<I", len(expected_body) + 4) + expected_body + bytes(4), f"{key}: bonus mismatch"
            assert r.refs, f"{key}: {r.id} missing abs ref"
            for kind, where in r.refs:
                assert kind == "abs"
                ptr = u32(new, int(where, 16))
                assert new[ptr:ptr + len(v) + 4] == v + bytes(4), f"{key}: {r.id} ref mismatch"
            checked += 1
        assert checked == expected, f"{key}: checked {checked} rows, expected {expected}"
        return checked

    if key.endswith(".TXT"):
        # Verify every byte outside the row spans matches orig verbatim, and every row holds its English.
        pos = 0
        o_at = 0
        checked = 0
        for r in sorted(rows, key=lambda r: r.off):
            gap = orig[o_at:r.off]
            assert new[pos:pos + len(gap)] == gap, f"{key}: non-text gap before {r.id} modified"
            pos += len(gap)
            v = r.value()
            val = orig[r.off:r.off + r.size] if v is None else v
            assert new[pos:pos + len(val)] == val, f"{key}: row {r.id} mismatch"
            if v is not None:
                checked += 1
            pos += len(val)
            o_at = r.off + r.size
        assert new[pos:] == orig[o_at:], f"{key}: trailing bytes modified"
        assert checked == expected, f"{key}: checked {checked} rows, expected {expected}"
        return checked

    if key.endswith("SL_NAME2.BIN"):
        allowed = row_slot_spans(orig, rows, lambda r: 4)
        for r in rows:
            for kind, where in r.refs:
                assert kind == "abs"
                a = int(where, 16)
                allowed.append((a, a + 4))
        assert_romdiff(orig, new, allowed, [], key)
        checked = 0
        for r in rows:
            v = r.value()
            if v is None:
                continue
            assert r.refs, f"{key}: {r.id} missing abs ref"
            for kind, where in r.refs:
                assert kind == "abs"
                ptr = u32(new, int(where, 16))
                assert new[ptr:ptr + len(v) + 4] == v + bytes(4), (
                    f"{key}: {r.id} ref {where} -> {new[ptr:ptr + len(v) + 4]!r}, expected {v + bytes(4)!r}"
                )
            checked += 1
        assert checked == expected, f"{key}: checked {checked} rows, expected {expected}"
        return checked

    if key.endswith(".BIN"):  # ending song files (SUKI2.BIN, ED.BIN)
        assert len(new) >= len(orig), f"{key}: song shrank"
        allowed = row_slot_spans(orig, rows, lambda r: 1)
        for r in rows:
            for kind, where in r.refs:
                assert kind == "abs"
                a = int(where, 16)
                allowed.append((a, a + 4))
        assert_romdiff(orig, new[:len(orig)], allowed, [], f"{key}:prefix")
        checked = 0
        for r in rows:
            v = r.value()
            if v is None:
                continue
            if r.refs:
                for kind, where in r.refs:
                    assert kind == "abs"
                    ptr = u32(new, int(where, 16))
                    assert 0 <= ptr <= len(new) - len(v) - 1, f"{key}: out-of-range pointer {ptr:#x} at {where}"
                    assert new[ptr:ptr + len(v) + 1] == v + b"\x00", (
                        f"{key}: {r.id} ref {where} -> {new[ptr:ptr + len(v) + 1]!r}, expected {v + b'\\x00'!r}"
                    )
            else:
                assert (v + b"\x00") in new, f"{key}: unreferenced row {r.id} missing from built file"
            checked += 1
        assert checked == expected, f"{key}: checked {checked} rows, expected {expected}"
        return checked

    # VM .DAT scripts
    orig_tail, new_tail = u32(orig, 0), u32(new, 0)
    assert new_tail >= orig_tail and (new_tail - orig_tail) % 4 == 0, f"{key}: bad VM tail {orig_tail:#x}->{new_tail:#x}"
    assert new[new_tail:] == orig[orig_tail:], f"{key}: VM label table corrupted"
    allowed = [(0, 4)] + row_slot_spans(orig[:orig_tail], rows, lambda r: 4 if r.kind == "dialogue" else 1)
    for r in rows:
        for kind, where in r.refs:
            assert kind == "abs", f"{key}: unexpected ref kind {kind}"
            a = int(where, 16)
            allowed.append((a, a + 4))
            ptr = u32(new, a)
            assert ptr < new_tail, f"{key}: VM string pointer {ptr:#x} lands in label table ({new_tail:#x})"
    writes = [(at, insert.TIME_CARD_OLD, new_tc, f"time_card@{at:#x}")
              for at, new_tc in insert.TIME_CARDS.get(key, ())]
    assert_romdiff(orig[:orig_tail], new[:orig_tail], allowed, writes, key)
    checked = 0
    for r in rows:
        v = r.value()
        if v is None:
            continue
        end_n = 4 if r.kind == "dialogue" else 1
        assert r.refs, f"{key}: {r.id} missing abs ref"
        for kind, where in r.refs:
            assert kind == "abs"
            ptr = u32(new, int(where, 16))
            assert ptr + len(v) + end_n <= new_tail, f"{key}: {r.id} overflows string pool"
            assert new[ptr:ptr + len(v) + end_n] == v + bytes(end_n), (
                f"{key}: {r.id} ref {where} -> {new[ptr:ptr + len(v) + end_n]!r}, expected {v + bytes(end_n)!r}"
            )
        checked += 1
    assert checked == expected, f"{key}: checked {checked} rows, expected {expected}"
    return checked


@pytest.fixture(scope="module")
def built_disc(tmp_path_factory):
    """Build the real patched disc into a temp directory and unpack it with dumpsxiso."""
    if not HAS_DISC:
        pytest.skip("needs original dump and mkpsxiso")
    build.unpack()
    tmp = tmp_path_factory.mktemp("patched_disc")
    out_bin = tmp / f"{build.NAME}.bin"
    captured = {}
    orig_pictures = patches.pictures

    def record_pictures():
        res = orig_pictures()
        captured["pics"] = res
        return res

    patches.pictures = record_pictures
    try:
        files = build.patched_files()
    finally:
        patches.pictures = orig_pictures
    build.pack(files, out_bin)
    unpacked = tmp / "unpacked"
    unpacked.mkdir()
    build.run(build.ISO_TOOLS / "dumpsxiso.exe", "-x", "tree", "-s", "layout.xml",
              out_bin.with_suffix(".cue"), cwd=unpacked)
    return unpacked / "tree", captured["pics"]


def test_romdiff_selftest():
    romdiff.selftest()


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


def test_built_disc_exe_allowed_ranges(built_disc):
    """Check the actual built disc's SLPS_026.37: header & stub untouched, tight romdiff on decompressed EXE."""
    disc_tree, _ = built_disc
    orig_exe = (TREE / EXE).read_bytes()
    new_exe = (disc_tree / EXE).read_bytes()
    assert len(orig_exe) == len(new_exe)
    assert orig_exe[:2048] == new_exe[:2048], "PS-X EXE header changed"
    orig_raw, used = pandora_lz.decompress(orig_exe[2048:])
    assert orig_exe[2048 + used:] == new_exe[2048 + used:], "EXE stub/trailer after LZ payload changed"
    new_raw, new_used = pandora_lz.decompress(new_exe[2048:])
    assert new_used <= used
    assert new_exe[2048 + new_used:2048 + used] == bytes(used - new_used), "EXE LZ tail padding non-zero"
    assert orig_raw[:8] == new_raw[:8], "EXE load header changed"

    orig, new = orig_raw[8:], new_raw[8:]
    rows = insert.script_rows()[EXE]

    # Exact text-slot spans (covers both POOLS[EXE] and the 22 relocatable tables without any blanket 40 KB hole)
    allowed = row_slot_spans(orig, rows, lambda r: 4 if r.refs and r.refs[0][0] == "rel" else 1)
    # Exact ref words (ptr, rel, hi)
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
    # Exact SLOT_DIGIT immediate writes (lui imm16 + sb imm16)
    for sb in insert.SLOT_DIGIT.values():
        allowed.append((sb - 4, sb - 2))
        allowed.append((sb, sb + 2))
    # Exact latin.asm touched byte spans derived from assembling onto 0x00 and 0xFF
    latin_spans = assemble_diff_spans(ROOT / "tools/latin.asm", len(orig))
    latin_hooks = [(0x7B80, 0x7B88), (0x7CAC, 0x7D44), (0x7D50, 0x7D54), (0x7F70, 0x7FC8)]
    assert all(any(ha <= a and z <= hz for ha, hz in latin_hooks) for a, z in latin_spans), latin_spans
    allowed.extend(latin_spans)

    # Exact deterministic writes checked for both expected orig bytes and expected new bytes
    blob, labels = subs.assemble()
    writes = [
        (0x1233C, orig[0x1233C:0x1233E], struct.pack("<H", ord("1")), "slot_digit_base"),
        (insert.CARD_TITLE_OFF, orig[insert.CARD_TITLE_OFF:insert.CARD_TITLE_OFF + len(insert.CARD_TITLE)],
         insert.CARD_TITLE, "card_title"),
        (0x5AAD0, orig[0x5AAD0:0x5C048], latin.extend(orig[0x5AAD0:0x5C048], fixed=True), "embedded_font"),
        (subs.CODE_OFF, orig[subs.CODE_OFF:subs.CODE_OFF + len(blob)], blob, "subs.bin"),
    ]
    for site, (label, target) in subs.HOOKS.items():
        off = site - 0x80010000
        old_jal = struct.pack("<I", 0x0C000000 | ((target & 0x3FFFFFF) >> 2))
        new_jal = struct.pack("<I", 0x0C000000 | ((labels[label] & 0x3FFFFFF) >> 2))
        writes.append((off, old_jal, new_jal, f"subs_hook_{label}@{site:#x}"))

    assert_romdiff(orig, new, allowed, writes, EXE)
    check_no_interior_branches(orig, insert.EXE_BASE, [(0x7CAC, 0x7D44), (0x7F70, 0x7FC8)], EXE)
    verify_code_rows_resolved(EXE, orig, new, rows, insert.EXE_BASE)


def test_built_disc_all_files_and_leaves(built_disc):
    """Compare every file and every decoded archive/PCK leaf on the built disc against the original disc."""
    disc_tree, redrawn_pics = built_disc
    orig_files = sorted(p.relative_to(TREE).as_posix() for p in TREE.rglob("*") if p.is_file())
    new_files = sorted(p.relative_to(disc_tree).as_posix() for p in disc_tree.rglob("*") if p.is_file())
    assert orig_files == new_files, "built disc file list differs from original"

    rows_by_key = insert.script_rows()
    locations = {}
    for line in (ROOT / "docs/re/text-copies.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        key, path, indices = line.split("\t")
        if key != EXE:
            locations[(path.split("/")[0], tuple(map(int, indices.split("/"))))] = key
    expected_subs = {m: subs.cue_file(movie, path) for m, (movie, path) in subs.MOVIES.items()}

    checked_texts = {}
    checked_rows = {}
    seen_locations = set()
    seen_fonts = 0
    seen_subs = set()
    seen_pics = set()

    for rel in orig_files:
        op, np = TREE / rel, disc_tree / rel
        if rel == EXE:
            continue
        is_archive = rel.startswith("RUBBISH/") and op.suffix in (".GRP", ".BIN") and op.name != "ROTENTRY.BIN"
        if not is_archive:
            assert filecmp.cmp(op, np, shallow=False), f"unexpected change in non-archive disc file: {rel}"
            continue

        top_name = op.name
        od_arch, nd_arch = op.read_bytes(), np.read_bytes()
        if od_arch == nd_arch:
            # An unchanged archive may hold text-copies entries only if none of their rows change bytes.
            for (arch, pos), key in locations.items():
                if arch != top_name:
                    continue
                seen_locations.add((arch, pos))
                a = archives.Archive(od_arch)
                for idx in pos[:-1]:
                    a = archives.Archive(a.read(idx))
                raw = a.read(pos[-1])
                raw = pandora_lz.decompress(raw)[0] if key.endswith(".LZ") else raw
                if key in checked_texts:
                    assert raw == checked_texts[key], f"{arch}{pos}: duplicate copy of {key} differs"
                else:
                    checked_rows[key] = verify_text_leaf(key, raw, raw, rows_by_key[key])
                    checked_texts[key] = raw
            continue

        for pos, mname, od, nd in walk_leaves(top_name, od_arch, nd_arch):
            loc = (top_name, pos)
            label = f"{top_name}{pos}({mname})"

            # 1. FMV subtitle cue overlays (3 dummy 4-byte members in OVERLAY.GRP)
            if top_name == "OVERLAY.GRP" and mname.upper() in expected_subs:
                assert len(od) == 4, f"{label}: expected 4-byte original dummy overlay"
                if loc in locations:
                    assert not rows_by_key.get(locations[loc]), f"{label}: subtitle dummy overlay unexpectedly has text rows"
                    seen_locations.add(loc)
                raw, _ = pandora_lz.decompress(nd)
                assert raw == expected_subs[mname.upper()], f"{label}: subtitle cue payload mismatch"
                seen_subs.add(mname.upper())
                continue

            # 2. Text leaves (VM .DAT, overlays, .TXT, SL_NAME2.BIN, ending songs, LBSS/LBSO)
            if loc in locations:
                key = locations[loc]
                seen_locations.add(loc)
                o_raw = pandora_lz.decompress(od)[0] if key.endswith(".LZ") else od
                n_raw = pandora_lz.decompress(nd)[0] if key.endswith(".LZ") else nd
                if key in checked_texts:
                    assert n_raw == checked_texts[key], f"{label}: duplicate copy of {key} differs"
                else:
                    checked_rows[key] = verify_text_leaf(key, o_raw, n_raw, rows_by_key[key])
                    checked_texts[key] = n_raw
                continue

            # 3. Untouched leaves must be byte-identical
            if od == nd:
                assert not (gfx.part_of(mname) == "BIN" and Path(mname).stem in latin.FONTS), f"{label}: font untouched"
                continue

            # 4. Font leaves (21 copies)
            kind = gfx.part_of(mname)
            if kind == "BIN" and Path(mname).stem in latin.FONTS:
                assert nd == latin.extend(od), f"{label}: font mismatch vs latin.extend"
                seen_fonts += 1
                continue

            # 5. Picture leaves (.SFL/.Z32, .ANI, BDAT.GRP/BW.BIN, .TIM/.FUS, .DIV)
            if kind in patches.PACKED:
                o_raw, _ = pandora_lz.decompress(od)
                n_raw, _ = pandora_lz.decompress(nd)
                verify_tim_stream(o_raw, n_raw, redrawn_pics, label, seen_pics)
            elif kind == "ANI":
                verify_ani(od, nd, redrawn_pics, label, seen_pics)
            elif top_name == "BDAT.GRP" and mname == "BW.BIN":
                verify_battle_bin(od, nd, redrawn_pics, label, seen_pics)
            elif kind in patches.TIMS:
                verify_tim_stream(od, nd, redrawn_pics, label, seen_pics)
            elif kind == "DIV":
                verify_div(od, nd, redrawn_pics, label, seen_pics)
            else:
                raise AssertionError(f"unexpected changed leaf: {label}")

    assert seen_locations == set(locations), f"missed text locations: {set(locations) - seen_locations}"
    non_exe_keys = {k for k in rows_by_key if k != EXE}
    assert set(checked_rows) == non_exe_keys, f"missed text keys: {non_exe_keys - set(checked_rows)}"
    expected_non_exe = sum(1 for k in non_exe_keys for r in rows_by_key[k] if r.value() is not None)
    assert sum(checked_rows.values()) == expected_non_exe, (
        f"checked {sum(checked_rows.values())} non-EXE English rows, expected {expected_non_exe}"
    )
    assert seen_subs == set(expected_subs), f"missed subtitle overlays: {set(expected_subs) - seen_subs}"
    assert seen_fonts == 21, f"expected 21 patched fonts, got {seen_fonts}"
    assert seen_pics == set(redrawn_pics), f"redrawn pictures missing from built disc: {[redrawn_pics[k][1] for k in set(redrawn_pics) - seen_pics]}"


def run_mips(code_bytes, base, entry, regs_init, mem_writes=(), max_steps=4000):
    """Minimal MIPS R3000 interpreter covering name.asm's exact instruction set with delay slots."""
    ram = {}

    def put_bytes(addr, data):
        for i, b in enumerate(data):
            ram[addr + i] = b

    def get_bytes(addr, n):
        return bytes(ram.get(addr + i, 0) for i in range(n))

    def read_u32(addr):
        return struct.unpack("<I", get_bytes(addr, 4))[0]

    put_bytes(base, code_bytes)
    for addr, data in mem_writes:
        put_bytes(addr, data)

    stop_ra = 0x80000000
    r = [0] * 32
    r[29] = 0x801FFE00  # sp
    r[31] = stop_ra     # ra
    for k, v in regs_init.items():
        r[k] = v & 0xFFFFFFFF

    pc, next_pc = entry, entry + 4
    steps = 0
    while pc != stop_ra:
        steps += 1
        assert steps <= max_steps, f"MIPS loop did not terminate (pc={pc:#x})"
        w = read_u32(pc)
        op = w >> 26
        rs, rt, rd = (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31
        imm = w & 0xFFFF
        simm = imm - 0x10000 if imm >= 0x8000 else imm
        target = None

        if w == 0:  # nop
            pass
        elif op == 0:
            funct = w & 0x3F
            if funct == 0x21:  # addu
                r[rd] = (r[rs] + r[rt]) & 0xFFFFFFFF
            elif funct == 0x25:  # or
                r[rd] = r[rs] | r[rt]
            elif funct == 0x08:  # jr
                target = r[rs]
            else:
                raise AssertionError(f"unsupported R-type funct {funct:#x} at {pc:#x}")
        elif op == 0x02:  # j
            target = (next_pc & 0xF0000000) | ((w & 0x3FFFFFF) << 2)
        elif op == 0x03:  # jal
            r[31] = pc + 8
            target = (next_pc & 0xF0000000) | ((w & 0x3FFFFFF) << 2)
        elif op == 0x04:  # beq
            if r[rs] == r[rt]:
                target = (next_pc + (simm << 2)) & 0xFFFFFFFF
        elif op == 0x05:  # bne
            if r[rs] != r[rt]:
                target = (next_pc + (simm << 2)) & 0xFFFFFFFF
        elif op == 0x09:  # addiu
            r[rt] = (r[rs] + simm) & 0xFFFFFFFF
        elif op == 0x0D:  # ori
            r[rt] = r[rs] | imm
        elif op == 0x24:  # lbu
            r[rt] = ram.get((r[rs] + simm) & 0xFFFFFFFF, 0)
        elif op == 0x28:  # sb
            ram[(r[rs] + simm) & 0xFFFFFFFF] = r[rt] & 0xFF
        elif op == 0x29:  # sh
            a = (r[rs] + simm) & 0xFFFFFFFF
            ram[a] = r[rt] & 0xFF
            ram[a + 1] = (r[rt] >> 8) & 0xFF
        else:
            raise AssertionError(f"unsupported opcode {op:#x} at {pc:#x}")

        r[0] = 0
        pc = next_pc
        next_pc = target if target is not None else (pc + 4)

    return r, get_bytes


def cells_of(s):
    """Expected 8 two-byte edit cells + NUL terminator for an ASCII string (<=8 chars)."""
    assert len(s) <= 8
    out = bytearray()
    for ch in s.ljust(8):
        out += b"\x81\x40" if ch == " " else bytes([0x80, ord(ch)])
    return bytes(out) + b"\x00\x00"


def test_name_asm_routines(built_disc):
    """Execute the assembled trim/non_empty/load/untrim routines from the built disc's OVERLAY.GRP/NAME.BIN."""
    disc_tree, _ = built_disc
    ov = archives.Archive((disc_tree / "RUBBISH/OVERLAY.GRP").read_bytes())
    name_bin = next(ov.read(i) for i, m in enumerate(ov.members) if m.name.upper() == "NAME.BIN")
    base = insert.OVERLAY_BASE
    trim_addr, non_empty_addr, load_addr, untrim_addr = 0x801DEB40, 0x801DEE34, 0x801DF0F0, 0x801DF148
    src_addr, buf_addr = 0x801F8000, 0x801F8100

    # 1. load: empty, short, interior space, 8 chars, >8 chars truncated to 8
    for sample, expected in [
        ("", ""),
        ("Alfred", "Alfred"),
        ("Al B", "Al B"),
        ("AbCd12!?", "AbCd12!?"),
        ("123456789", "12345678"),
    ]:
        _, mem = run_mips(name_bin, base, load_addr, {4: src_addr, 5: buf_addr},
                          [(src_addr, sample.encode("ascii") + b"\x00")])
        assert mem(buf_addr, 18) == cells_of(expected), sample

    # 2. trim + non_empty: all blanks, leading/trailing blanks, interior blank, 8 full chars
    for edit_cells, want_trimmed, want_ok in [
        (cells_of(""), b"", 0xFFFFFFFF),
        (cells_of("  Al  "), b"Al", 1),
        (cells_of(" Al B  "), b"Al B", 1),
        (cells_of("AbCd12!?"), b"AbCd12!?", 1),
    ]:
        _, mem = run_mips(name_bin, base, trim_addr, {4: buf_addr}, [(buf_addr, edit_cells)])
        raw = mem(buf_addr, 18)
        got = raw.split(b"\x00", 1)[0]
        assert got == want_trimmed, (edit_cells, got)
        regs, _ = run_mips(name_bin, base, non_empty_addr, {4: buf_addr}, [(buf_addr, raw)])
        assert regs[2] == want_ok, (want_trimmed, hex(regs[2]))

    # 3. "No" then re-edit round trip: load -> trim -> untrim -> trim (with stack pointer preserved)
    for sample in ("", "Alfred", "Al B", "AbCd12!?"):
        _, mem1 = run_mips(name_bin, base, load_addr, {4: src_addr, 5: buf_addr},
                           [(src_addr, sample.encode("ascii") + b"\x00")])
        _, mem2 = run_mips(name_bin, base, trim_addr, {4: buf_addr}, [(buf_addr, mem1(buf_addr, 18))])
        trimmed = mem2(buf_addr, 18)
        assert trimmed.split(b"\x00", 1)[0] == sample.encode("ascii")
        regs3, mem3 = run_mips(name_bin, base, untrim_addr, {4: buf_addr}, [(buf_addr, trimmed)])
        assert regs3[29] == 0x801FFE00, "untrim did not restore $sp"
        assert mem3(buf_addr, 18) == cells_of(sample), sample
        _, mem4 = run_mips(name_bin, base, trim_addr, {4: buf_addr}, [(buf_addr, mem3(buf_addr, 18))])
        assert mem4(buf_addr, 18).split(b"\x00", 1)[0] == sample.encode("ascii")
