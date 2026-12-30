"""Unit tests for tools/debug/save.py (memory card editing, checksums, round-trip fields)."""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/debug"))
import save  # noqa: E402


def _make_synthetic_card() -> bytearray:
    """Minimal valid 128 KB PS1 memory card containing a Rubbish Blazon slot 1."""
    card = bytearray(save.CARD_SIZE)
    card[0:2] = b"MC"
    # Slot 1 dir entry
    ent = bytearray(128)
    ent[0] = 0x51
    struct.pack_into("<I", ent, 4, 8192)
    ent[8:10] = b"\xFF\xFF"
    ent[10 : 10 + len(save.PRODUCT_NAME)] = save.PRODUCT_NAME
    card[128:256] = ent
    # Block 1 SC header + 3-frame icon + PandoraBox950Sys payload
    blk = 0x2000
    card[blk : blk + 2] = b"SC"
    card[blk + 2] = 0x13  # 3 icon frames -> payload at blk + 0x200
    card[blk + 3] = 0x01
    hdr = blk + 0x200
    card[hdr : hdr + 16] = save.PAYLOAD_MAGIC
    card[hdr + 16 : hdr + 20] = save.GAME_TAG
    struct.pack_into("<I", card, hdr + 20, 0x55C)
    struct.pack_into("<I", card, hdr + 24, 0xAEF)
    save.fix_card_checksums(card)
    return card


def test_edit_and_inspect_roundtrip(tmp_path):
    base = tmp_path / "base.mcd"
    out = tmp_path / "edited.mcd"
    base.write_bytes(_make_synthetic_card())

    save.edit_save(
        base, out,
        loc="setima", money=123456, party=[0, 1, 2, 4],
        level=42, hp=500, mp=250, stats=120, all_items=7, unlock_all=True,
        hero_name="ＡＢＣＤ", hero_nick="ＡＢ", pril_name="ＰＲ",
        playtime_frames=60 * (3600 * 12 + 60 * 34 + 56),
    )
    info = save.inspect_save(out)
    assert info["title_idx"] == 53
    assert info["file_idx"] == 86
    assert info["label_idx"] == 211
    assert info["money"] == 123456
    assert info["party"] == [0, 1, 2, 4]
    assert info["hero_name"] == "ＡＢＣＤ"
    assert info["hero_nick"] == "ＡＢ"
    assert info["pril_name"] == "ＰＲ"
    assert info["items_nonzero"] == 199
    assert info["characters"][0]["level"] == 42
    assert info["characters"][0]["hp"] == "500/500"
    assert info["characters"][0]["mp"] == "250/250"
    # Verify directory frame XOR checksum
    raw = out.read_bytes()
    assert save._xor_checksum(raw[128:256]) == raw[255]
    # Verify SC header Shift-JIS playtime (012:34:56)
    pt = raw[0x2022 : 0x2022 + 18].decode("cp932")
    assert pt == "０１２：３４：５６"
