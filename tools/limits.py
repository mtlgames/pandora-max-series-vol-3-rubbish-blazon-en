"""Write tbl/limits.tsv: the measured display box of every script row, for the translation tools.

    python -X utf8 tools/limits.py            write
    python -X utf8 tools/limits.py --check    fail if the file differs from the sources

Columns: id, groups (docs/boxes.tsv, comma-separated), px (narrowest), spacing (widest), lines (fewest).
Rows that windows.FORMAT excludes have the group "format" and keep their bytes.
"""
import sys
from collections import defaultdict
from pathlib import Path

import archives
import pandora_lz
import text_ranges
import windows
from text_sources import EXE, ROOT, require

OUT = ROOT/'tbl/limits.tsv'
TREE = ROOT/'work/disc/tree'
# a save slot's text and the level-up line fill the whole width; their catalog group is the box of one value.
# The HP line is a line of its own in the message 17C05, not an item name
WHOLE_LINE = {'SYSD_RD_0_11_12558': ('narration',),'EXE_5C7D8': ('save',), 'EXE_5C805': ('save',), 'EXE_6674C': ('battle',)}


def rows():
    for path in sorted((ROOT/'script').glob('*.tsv')):
        for line in path.read_text(encoding='utf8').split('\n')[1:]:
            if line:
                sid, kind, _, jp, key, offset, size, refs = line.split('\t')
                yield sid, kind, jp, key, int(offset, 16), int(size), refs


def sources(keys):
    """Unpacked original bytes of each canonical source file."""
    found = {}
    if EXE in keys:
        found[EXE] = pandora_lz.decompress((TREE/EXE).read_bytes()[2048:])[0][8:]
    opened = {}
    for line in (ROOT/'docs/re/text-copies.tsv').read_text(encoding='utf8').splitlines()[1:]:
        key, path, indices = line.split('\t')
        if key in found or key not in keys:
            continue
        name = path.split('/')[0]
        a = opened.setdefault(name, None) or archives.Archive((TREE/'RUBBISH'/name).read_bytes())
        opened[name] = a
        *outer, last = map(int, indices.split('/'))
        for i in outer:
            a = archives.Archive(a.read(i))
        data = a.read(last)
        found[key] = pandora_lz.decompress(data)[0] if key.endswith('.LZ') else data
    require(found.keys() == keys, keys-found.keys())
    return found


def table():
    entries = defaultdict(list)
    for row in rows():
        entries[row[3]].append(row)
    data = sources(entries.keys())
    catalog = {dest: (i, j % 2) for i, (targets, _) in enumerate(text_ranges.tables(data[EXE]))
               for j, dest in enumerate(targets)}
    limits = windows.limits()
    out = ['id\tgroups\tpx\tspacing\tlines']
    # the EXE's name table mixes the party with every enemy: only the party is drawn in the narrow status cells
    enemies = {row[2] for rs in entries.values() for row in rs if row[3].endswith('ENEMYDAT.TXT')} | {'館', '伯爵邸'}
    for key, rs in entries.items():
        for row in rs:
            groups = windows.groups(row, data[key], catalog)
            if groups and groups[0] == 'party' and row[2] in enemies:
                groups = ('enemy',)
            groups = WHOLE_LINE.get(row[0], groups)
            if groups:
                b = [limits[g] for g in groups]
                out.append('\t'.join((row[0], ','.join(groups), str(min(x[0] for x in b)),
                                      str(max(x[1] for x in b)), str(min(x[2] for x in b)))))
            else:
                out.append(f'{row[0]}\tformat\t0\t0\t0')
    return '\n'.join(out)+'\n'


if __name__ == '__main__':
    text = table()
    if '--check' in sys.argv:
        require(OUT.read_text(encoding='utf8') == text, 'tbl/limits.tsv is stale: run tools/limits.py')
    else:
        OUT.write_text(text, encoding='utf8', newline='\n')
    print(f'{text.count(chr(10))-1} rows')
