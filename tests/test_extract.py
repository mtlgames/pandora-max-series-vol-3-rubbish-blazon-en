"""Check the source export even on a machine without the original disc."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import extract  # noqa: E402
from debug import view_strings  # noqa: E402


def test_codec_and_viewer(tmp_path):
    jp = extract.JP
    for op, size in view_strings.CTRL_LEN.items():
        raw = bytes([size, op]) + bytes(size-1) + "！？　".encode("cp932")
        text, end = extract.read(raw+b"\0", 0, len(raw)+1)
        assert end == len(raw) and jp.encode(text) == raw
    raw = b"\x02\x1b\0\x01\x07\x81\x5c\x01\x06"
    text, _ = extract.read(raw+b"\0", 0, len(raw)+1)
    path = tmp_path / "sample.tsv"
    path.write_text(f"id\tjp\nsample\t{text}\n", encoding="utf8")
    assert view_strings.load_from_tsv(path, "id", "jp", 0, 1) == [("sample", raw)]
    with pytest.raises(ValueError):
        extract.read(raw+b"\0", 0, 2)


def test_only_english_can_change():
    row = "id\tdialogue\t\t　名前　\tfile\t0\t8\t-"
    changed = "id\tdialogue\tName\t　名前　\tfile\t0\t8\t-"
    expected = [extract.HEADER, row]
    extract.validate([extract.HEADER, changed], expected, "sample")
    for bad in [row[:-1], row[1:], row.replace("　", ""), row+"\t"]:
        with pytest.raises(ValueError):
            extract.validate([extract.HEADER, bad], expected, "sample")


def test_export_and_copy_counts():
    paths = ROOT / "docs/re"
    copies = (paths / "text-copies.tsv").read_text(encoding="utf8").splitlines()[1:]
    by_key = extract.Counter(line.split("\t")[0] for line in copies)
    assert len(copies) == 717 and len(by_key) == 494
    assert by_key["SYSD.GRP/MAIN.DAT"] == by_key["OVERLAY.GRP/LBSM_O.LZ"] == 2
    assert by_key["CATCH_Y.GRP/CATCH_Y.DAT"] == by_key["SYSD.GRP/CATCH_Y.DAT"] == 1
    rows = extract.Counter()
    ids = set()
    for path in (ROOT / "script").glob("*.tsv"):
        header, *lines = path.read_text(encoding="utf8").splitlines()
        if header != extract.HEADER:
            continue
        for line in lines:
            sid, kind, _, text, source, offset, size, refs = line.split("\t")
            assert sid not in ids and text and source in by_key
            assert int(size) > 0 and int(offset, 16) >= 0 and refs and kind not in extract.DATA
            ids.add(sid)
            rows[source] += 1
    assert len(ids) == 38457
    for line in (paths / "text-coverage.tsv").read_text(encoding="utf8").splitlines()[1:]:
        key, _, _, n, count, _, _ = line.split("\t")
        assert by_key.pop(key) == int(n)
        assert rows.pop(key, 0) == int(count)
    assert not rows and not by_key


@pytest.mark.skipif(not (ROOT / f"rom/{extract.ROM}.bin").is_file(), reason="needs original dump")
def test_full_original_disc():
    extract.verify(extract.collect())
