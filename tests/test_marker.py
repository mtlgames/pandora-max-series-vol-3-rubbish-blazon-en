"""Regression tests for marker coverage and mixed-width fonts."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import latin  # noqa: E402
import marker  # noqa: E402
import windows  # noqa: E402


def test_font_cells():
    assert ''.join(latin.WIDTHS) == ''.join(map(chr, range(32, 127)))
    assert latin.WIDTHS['i'] < latin.WIDTHS['W']
    for ch in latin.WIDTHS:
        for fixed in (False, True):
            metric, bits = latin.glyph(ch, fixed)
            trail, w, advance, height = metric
            assert (trail, w, height) == (ord(ch), advance, 15)
            assert len(bits) == w*4 and any(bits) == (ch != ' ')
            if fixed:
                assert w == 9
            # Outer columns contain at most the outline. No clipping at the next pen.
            for y in range(16):
                for px in (y*w, y*w+w-1):
                    assert ((bits[px//4] >> (2*(px % 4))) & 3) <= 1


def test_marker_ids_and_slots():
    tags = set()
    ignored = set()
    for row in marker.rows():
        sid, kind, jp, key, offset, size, refs, tag, budget = row
        assert tag not in tags
        tags.add(tag)
        if sid in windows.FORMAT:
            ignored.add(sid)
            continue
        raw = marker.label(row, 272, 1)
        assert 0 < len(raw) <= size
        if key == marker.EXE and offset in marker.SLOT_DIGIT:
            assert raw[8:10] == '１'.encode('cp932')
        if kind == 'grid':
            assert raw[1:48:2].startswith(tag.encode()) and raw[48:] == b'\x01\x07'
        elif kind == 'card' or key.endswith('.TXT') or sid == 'EXE_12D97':
            assert len(raw) == size
        else:
            assert tag.encode() in raw
    assert ignored == windows.FORMAT and len(tags) == 38457


def test_measuring_lines():
    bounds = windows.limits()
    for group, (width, spacing, count, shot) in bounds.items():
        assert count > 0 and shot.endswith('.png')
        if group == 'grid':
            assert width == 24*(9+spacing)
        else:
            text = windows.ruler('98' if group == 'timer' else 'A0B', width, spacing)
            assert windows.pixels(text, spacing) == width


def test_context_boundaries():
    assert windows.vm_group('x', 'SYSD.GRP/TOWN.DAT', bytes.fromhex('13030800000903'), 7) == 'choice'
    assert windows.vm_group('x', 'SYSD.GRP/DEC.DAT', b'', 0) == 'enemy-profile'
    assert windows.vm_group('x', 'DSYSD.GRP/MF000.DAT', bytes.fromhex('013e080807ffe10000090903'), 12) == 'pickup'
    assert windows.drawn('{color:03}A{nl}{name:00}{num:02}') == r'A\nWWWWWWWW００'


def test_field_overflow():
    limits = windows.limits()['time-card']
    windows.check_literal('time-card', limits, r'XWXYZ123\nabcdefgh')
    with pytest.raises(ValueError):
        windows.check_literal('time-card', limits, 'XXXXXXXXX')
