"""Independent, slower audit of the assets outside the extraction manifest.

Search before applying any file-type assumptions, including inside unpacked LZ
images. Pixel coincidences are expected. This reports candidates, not proof.
"""
import hashlib
import re
from collections import Counter

import check_rom
import pandora_lz
from build import ROM
from text_sources import ROOT, sources, u32


def main():
    check_rom.check()
    names = ["アルフレッド", "イリーシャ", "カタルーシ", "プリル", "フォルキュアス",
             "ヴィクトール", "ターレス", "ミスティ", "ジレーネ", "アリエル"]
    names += [line.split("|")[1].strip() for line in (ROOT / "glossary.md").read_text(
        encoding="utf8").splitlines() if line.startswith("| ") and line.split("|")[1].strip() != "JP"]
    pattern = re.compile(b"|".join(re.escape(x.encode("cp932")) for x in names))
    kana = re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96]){5,}")
    seen = set()
    hits = Counter()
    rows = []

    def scan(key, b):
        for label, regex in [("name", pattern), ("kana", kana)]:
            for m in regex.finditer(b):
                text = m[0].decode("cp932", "replace")
                if label == "kana" and len(set(text)) < 4:
                    continue
                hits[label, key.split("/")[0]] += 1
                rows.append(f"{key}\t{m.start():X}\t{label}\t{text[:40]}")

    def inspect(key, b):
        digest = hashlib.sha256(b).digest()
        if digest in seen:
            return
        seen.add(digest)
        if key.endswith((".Z32", ".SFL")):
            scan(key, pandora_lz.decompress(b)[0])
        elif key.endswith(".DIV") and b[15] == 2:
            for i in range(int.from_bytes(b[4:6], "little")):
                scan(f"{key}#{i}", pandora_lz.decompress(b, u32(b, 24+16*i))[0])
        else:
            scan(key, b)

    for _ in sources(ROOT / f"rom/{ROM}.bin", inspect):
        pass
    out = ROOT / "work/extract/survey.tsv"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(rows), encoding="utf8")
    print(f"{len(seen)} distinct non-script assets. Hits by archive: {dict(hits)}. See {out}")


if __name__ == "__main__":
    main()
