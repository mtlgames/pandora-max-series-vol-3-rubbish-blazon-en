"""Build an instrument-free marker disc and verify the phase 5 measurements."""
import argparse
import hashlib
import re
import shutil
import struct
import subprocess
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import archives
import build
import check_rom
import extract
import latin
import pandora_lz
import text_ranges
import windows
from text_sources import EXE, JP, ROOT, directory, require, sectors, u32
from debug.view_strings import write_lua_table

OUT = ROOT/'work/qa/marker'
BIN = ROOT/'build/marker.bin'
TREE = build.DISC/'tree'
ALPHABET = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
KEEP = re.compile(r'\{(?:clear|wait\w*|nl|name|surname|str|num|auto|xy|xy16|dynamic)(?::\w+)?\}')
SLOT_DIGIT = {0x12a13, 0x12b2f, 0x12b56, 0x12b9d, 0x12bf6, 0x12c4f, 0x12ca0}


def code(value, length):
    digits = ''
    for i in range(length):
        value, low = divmod(value, 36)
        digits = ALPHABET[low]+digits
    require(value == 0, 'marker ID overflow')
    return digits


def rows():
    counts = Counter()
    for path in sorted((ROOT/'script').glob('*.tsv')):
        for line in path.read_text(encoding='utf8').splitlines()[1:]:
            sid, kind, _, jp, key, offset, size, refs = line.split('\t')
            budget = int(size)-sum(len(JP.encode(m)) for m in KEEP.findall(jp))
            length = 2 if budget < 3 or sid == 'OVERLAY_KNGM_0_00638' else 3
            tag = code(counts[length], length)
            counts[length] += 1
            require(budget >= length, sid)
            yield sid, kind, jp, key, int(offset, 16), int(size), refs, tag, budget


def label(row, width, spacing):
    sid, kind, jp, key, off, size, refs, tag, budget = row
    if kind == 'grid':
        # The keyboard indexes 24 double-byte cells per row, then a newline.
        n = (off-0xd9c)//50
        text = tag+('ABCDEFGHIJKLMNOPQRSTU', 'VWXYZabcdefghijklmnop',
                        'qrstuvwxyz0123456789!', '0123456789.,:;-!?+/= ',
                        'ABCDEFGHIJKLMNOPQRSTU', 'abcdefghijklmnopqrstu')[n]
        return b''.join(bytes((0x80, ord(c))) for c in text)+b'\x01\x07'
    if kind == 'card':
        return ''.join(chr(ord(c)+0xfee0) for c in tag).ljust(size//2, '　').encode('cp932')
    text = '['+tag+']' if budget >= len(tag)+2 else tag
    if windows.pixels(text, spacing) > width:
        text = tag
    if '%d:%d' in jp:
        text += '%d:%d'
    if key == EXE and off in SLOT_DIGIT:
        # 80022344..80022374 write 50/51 to byte 9. Keep the 82 lead.
        require(jp.startswith('スロット１'), sid)
        text = text.ljust(8)+'１'
    elif key.endswith('.TXT') or sid == 'EXE_12D97':
        text = text.ljust(budget)
    elif not re.search(r'\{(?:str|name|surname|xy|num|auto|dynamic)', jp) and kind not in (
            'names', 'title', 'debug', 'error', 'stats', 'map', 'menu', 'save'):
        for c in ' The quick brown fox jumps over the lazy dog.':
            if len(text) >= budget or windows.pixels(text+c, spacing) > width:
                break
            text += c
    # Retain argument consumption and page flow, discarding Japanese kinsoku.
    parts = KEEP.split(jp)
    cmds = KEEP.findall(jp)
    target = next(i for i, p in enumerate(parts) if re.sub(r'\{[^}]*\}', '', p))
    out = bytearray()
    for i, part in enumerate(parts):
        if i == target:
            out.extend(text.encode('cp932'))
        if i < len(cmds):
            out.extend(JP.encode(cmds[i]))
    return bytes(out)


def patch_text(data, entries, context):
    out = bytearray(data)
    if entries[0][3] == EXE:
        context.catalog = {dest: (i, j % 2) for i, (targets, _) in enumerate(text_ranges.tables(data))
                           for j, dest in enumerate(targets)}
    for row in entries:
        sid, kind, jp, key, off, size, refs, tag, budget = row
        require(out[off:off+size] == JP.encode(jp), sid)
        groups = windows.groups(row, data, context.catalog)
        if not groups:
            continue
        bounds = [context.limits[g] for g in groups]
        value = label(row, min(b[0] for b in bounds), max(b[1] for b in bounds))
        require(len(value) <= size, (sid, size, value))
        out[off:off+size] = value.ljust(size, b'\0')
        if sid not in context.done:
            context.add(row, groups, value)
    return bytes(out)


class Inventory:
    def __init__(self):
        self.limits = windows.limits()
        self.done = set()
        self.samples = {}
        self.lines = ['id\tgroup\tjp\ten']
        self.catalog = {}
        self.slots = bytearray()

    def add(self, row, groups, value):
        sid, kind, jp, key, off, size, refs, tag, budget = row
        self.done.add(sid)
        if kind not in ('card', 'grid'):
            self.slots.extend(value+bytes(4))
        if kind == 'grid':
            display = value[1:48:2].decode('ascii')
        else:
            display = windows.drawn(JP.decode(value, length=len(value))[0])
        for i, g in enumerate(groups):
            windows.check_literal(g, self.limits[g], display)
            self.samples.setdefault(g, tag)
            name = sid if not i else f'{sid}#{i+1}'
            self.lines.append('\t'.join((name, g, windows.drawn(jp), display)))

    def save(self):
        require(len(self.done)+len(windows.FORMAT) == 38457, 'missing display entries')
        require(self.samples.keys() == self.limits.keys(), 'missing group')
        extract.save(OUT/'text.tsv', self.lines)
        extract.save(OUT/'sample.tsv', [g+'\t'+tag for g, tag in self.samples.items()])
        (OUT/'slots.bin').write_bytes(self.slots)
        print(f'{len(self.done)} IDs in {len(self.lines)-1} contexts, {len(self.samples)} groups')


def files(entries, context):
    locations = {}
    for line in (ROOT/'docs/re/text-copies.tsv').read_text(encoding='utf8').splitlines()[1:]:
        key, path, indices = line.split('\t')
        if key in entries and key != EXE:
            locations[(path.split('/')[0], tuple(map(int, indices.split('/'))))] = key
    exe = (TREE/EXE).read_bytes()
    unpacked, used = pandora_lz.decompress(exe[2048:])
    body = latin.patch(patch_text(unpacked[8:], entries[EXE], context))
    packed = pandora_lz.compress(unpacked[:8]+body)
    require(len(packed) <= used, f'compressed EXE exceeds stub by {len(packed)-used}')
    print(f'EXE: {len(packed)} of {used} packed bytes')
    changes = {EXE: exe[:2048]+packed.ljust(used, b'\0')+exe[2048+used:]}
    font_count = 0
    archives_needed = {k for k, _ in locations} | {'FONT.GRP', 'SYSDATA.GRP', 'KINGM.BIN', 'DKGD.BIN',
                                                   'LBSC.BIN', 'LBSE.BIN', 'LBSG.BIN', 'LBSM.BIN',
                                                   'LBSO.BIN', 'LBSS.BIN'}

    def rebuild(name, data, parent=()):
        nonlocal font_count
        a = archives.Archive(data)
        updates = {}
        for i, m in enumerate(a.members):
            pos = parent+(i,)
            key = locations.pop((name, pos), None)
            if key:
                original = a.read(i)
                if key.endswith('.LZ'):
                    original, _ = pandora_lz.decompress(original)
                value = patch_text(original, entries[key], context)
                updates[i] = pandora_lz.compress(value) if key.endswith('.LZ') else value
            elif m.name.endswith('.BIN') and Path(m.name).stem in latin.FONTS:
                updates[i] = latin.extend(a.read(i))
                font_count += 1
            elif m.name.endswith('.PCK') and a.read(i).startswith(archives.MAGIC):
                updates[i] = rebuild(name, a.read(i), pos)
        return a.repack(updates)

    for name in sorted(archives_needed):
        path = 'RUBBISH/'+name
        changes[path] = rebuild(name, (TREE/path).read_bytes())
    require(not locations and font_count == 21, (locations, font_count))
    return changes


def make():
    check_rom.check()
    build.unpack()
    entries = defaultdict(list)
    index = ['marker\tid\tbox\ttext']
    for row in rows():
        entries[row[3]].append(row)
        index.append('\t'.join((row[7], row[0], row[1], row[2])))
    require(len(index) == 38458, 'script coverage')
    extract.save(OUT/'index.tsv', index)
    context = Inventory()
    changes = files(entries, context)
    build.pack(changes, BIN)
    # Read the actual mastered files via their ISO directory sectors.
    with BIN.open('rb') as disc:
        root = dict(directory(disc, sectors(disc, 16, 2048)[156:]))
        rub = dict(directory(disc, root['RUBBISH']))
        for key, expected in changes.items():
            record = root[EXE] if key == EXE else rub[key.split('/')[1]]
            require(sectors(disc, u32(record, 2), u32(record, 10)) == expected, key)
    context.save()
    print(f'{BIN} sha1 {build.sha1(BIN)}')


def run(*args):
    subprocess.run([sys.executable, '-X', 'utf8', 'tools/skill.py', *map(str, args)], cwd=ROOT, check=True)


EXTRA = {
    # Additional paths after the scene recipes. Commands are queued at frame 1000.
    'concept': ('gallery_concept', '450 circle 140 select', 2050),
    'concept2': ('gallery_concept', '450 down circle 140 select', 2050),
    'girls': ('dic_hub', '450 left circle 190 circle', 2050),
    'enemies': ('dic_hub', '450 left left circle 190 circle', 2050),
    'question': ('omake_info', '', 1550),
    'questions': ('omake_info', '640 circle', 2200),
    'qa2': ('omake_info', '450 down circle 160 circle', 2050),
    'qa3': ('omake_info', '450 down down circle 160 circle', 2050),
    'manga': ('omake_info', '450 circle 150 right circle', 1900),
    'king': ('minigame_hub', '450 down circle', 1600),
    'catch': ('teaser_catch', '500 circle 200 circle', 2100),
    'typing': ('name_entry', '80 circle', 1800),
    'savefile': ('load_screen', '450 circle', 1900),
    'manual': ('convert', '450 circle 175 circle', 1980),
    'instructions': ('convert', '450 up circle', 1720),
    'battlelog': ('battle_field', '560 circle 100 circle 120 circle 100 circle', 2150),
}


def tour(selection=(), resume=False):
    digest = hashlib.sha256()
    for file in (BIN, ROOT/'tools/debug/warp.lua', ROOT/'tools/debug/box_trace.lua'):
        with file.open('rb') as f:
            digest.update(hashlib.file_digest(f, 'sha256').digest())

    def capture(args):
        name, flag, frames = args
        addr, val = flag.split('=')
        folder = OUT/name
        scene, keys, frames = EXTRA.get(name, (name, '', frames))
        opts = ['--frames', frames, '--debugger', '--script', 'tools/debug/warp.lua',
                '--script', 'tools/debug/box_trace.lua', '--var', f"SCENE='{scene}'",
                '--var', 'SCENE_FLAG='+addr, '--var', 'SCENE_VAL='+val, '--smoke']
        if keys:
            opts.extend(['--var', f"BOX_KEYS='{keys}'"])
        if name.startswith('question'):
            opts.extend(['--var', 'QUESTIONS=1'])
        if name == 'savefile':
            opts.extend(['--sav', 'work/saves/case_tarta_mid.mcd'])
        if name == 'credits':
            opts.extend(['--shots', '1220,1250,1300,1380,1450,1530'])
        if name == 'name_entry':
            opts.extend(['--shots', '1200'])
        if name == 'girls':
            opts.extend(['--shots', '1700'])
        if name == 'battlelog':
            opts.extend(['--shots', '1250,1280,1350,1705,1875,1900'])
        stamp = folder/'verified.sha256'

        def fingerprint():
            h = digest.copy()
            h.update(repr(opts).encode())
            for path in (folder/'log.txt', *sorted(folder.glob('f*.png'))):
                h.update(path.read_bytes())
            return h.hexdigest()

        if resume and stamp.is_file() and (folder/'log.txt').is_file() and (folder/'final.png').is_file():
            if stamp.read_text() == fingerprint():
                return
        run('emu.py', BIN.with_suffix('.cue'), '--out', folder, *opts)
        log = (folder/'log.txt').read_text(encoding='utf8')
        require(re.findall('SCENE_(OK|FAIL)', log)[-1:] == ['OK'], name)
        stamp.write_text(fingerprint())

    scenes = [line.split('\t') for line in (ROOT/'tools/debug/scenes.tsv').read_text(encoding='utf8').splitlines()
              if line and not line.startswith('#')]
    flags = {s: f for s, f, _ in scenes}
    # The girls page leaves DIC and opens the profile in LBSG_O.
    scenes.extend((name, flags['gallery_concept' if name == 'girls' else scene], n)
                  for name, (scene, _, n) in EXTRA.items())
    if not selection or 'savefile' in selection:
        subprocess.run([sys.executable, '-X', 'utf8', 'tools/debug/save.py', 'make-cases'], cwd=ROOT, check=True)
    require(set(selection) <= {s[0] for s in scenes}, 'unknown scene')
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(capture, [s for s in scenes if not selection or s[0] in selection]))
    print('Marker scenes:', len(selection) or len(scenes))


def torture():
    tests = [('ascii', b' !"#$%&\'()*+,-./0123456789:;<=>?\x01\x07'
              b'@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_\x01\x07'
              b'\x60abcdefghijklmnopqrstuvwxyz{|}~  W'),
             ('spacing', b'Will  widths mix?  [123]'+bytes.fromhex('020103')+b'Wrap'+bytes.fromhex('8197')),
             ('pages', (b'\x01\x07'.join([windows.ruler('MAX', 272, 1).encode()]*4)
                        +b'\x01\x06'+b'\x01\x07'.join([b'W'*34]*4)))]
    samples = dict(line.split('\t') for line in (OUT/'sample.tsv').read_text(encoding='utf8').splitlines())
    bounds = windows.limits()
    for g, (width, spacing, lines, shot) in bounds.items():
        if g == 'grid':
            # Same 9px fixed font selected by NAME, 3px spacing.
            payload = bytes.fromhex('020dff')+(samples[g]+'ABCDEFGHIJKLMNOPQRSTU').encode()
        else:
            payload = bytes.fromhex('020d00')+windows.ruler(samples[g], width, spacing).encode()
        tests.append((g, bytes((2, 15, spacing))+payload))
    write_lua_table(OUT/'tests.lua', tests)
    run('emu.py', BIN.with_suffix('.cue'), '--out', OUT/'glyphs', '--debugger',
        '--script', 'tools/debug/string_viewer.lua', '--var', 'LATIN=1',
        '--var', f'STRINGS_LUA=[[{(OUT/"tests.lua").as_posix()}]]', '--frames', 5000, '--smoke')
    log = (OUT/'glyphs/log.txt').read_text(encoding='utf8')
    require(f'VIEWER_DONE count={len(tests)} ' in log, 'missing viewer shots')
    require('CURSOR pages 1 272 54 1' in log and 'CURSOR pages 2 272 54 1' in log, 'page limit')
    require('CURSOR ascii 1 247 36 1' in log and 'CURSOR spacing 1 200 0 1' in log, 'ASCII or heart')
    (OUT/'limits').mkdir(exist_ok=True)
    for i, (g, payload) in enumerate(tests[3:], 4):
        width, spacing, lines, shot = bounds[g]
        require(f'CURSOR {g} 1 {width} 0 {spacing}\n' in log, f'advance or unexpected wrap: {g}')
        shutil.copyfile(OUT/f'glyphs/s{i:04}_{g}_p01.png', OUT/'limits'/f'{g}.png')
    print('Verified ASCII, heart, four-line pages and', len(bounds), 'pixel limits')


def check():
    run('emu.py', BIN.with_suffix('.cue'), '--out', OUT/'smoke', '--frames', 2400, '--smoke')
    run('jp_left.py', OUT/'slots.bin', '--sjis', '--kanji-runs', '--min', 2)
    tour(resume=True)
    # Renderer dimensions from real windows. Failing to reach a menu can
    # still set the right overlay flag, so also require its draw events.
    proof = {
        'convert': ['288x64', '112x16', '64x32'],
        'manual': ['80x16', '288x64'], 'instructions': ['288x160'], 'battlelog': ['128x96', '160x96'],
        'save_screen': ['288x48', '288x32', '64x16'],
        'savefile': ['48x32'], 'typing': ['289x120', '170x32', '288x32'],
        'ch2_start': ['289x184'], 'ch4_start': ['289x70'], 'dungeon_cave': ['260x70'],
        'roundtable': ['304x208'], 'credits': ['300x256', '240x64'],
        'battle_field': ['288x16'], 'shop_general': ['312x64', '128x190'],
        'menu_item': ['144x18', '256x40'], 'menu_magic': ['144x18'],
        'menu_status': ['264x18', '296x18', '256x64'], 'menu_equip': ['128x18', '60x18', '256x48'],
        'dic_items_entry': ['256x80', '276x160'], 'menu_dic_skills': ['256x80'],
        'concept': ['288x240', '64x18'], 'concept2': ['288x240'],
        'girls': ['100x18', '144x18', '220x128'], 'enemies': ['256x20', '320x80'],
        'question': ['64x18'], 'questions': ['288x18', '288x128', '80x18', '250x18'],
        'qa2': ['256x18', '288x208'], 'qa3': ['288x240'], 'manga': ['180x220'],
        'omake_qa_entry': ['288x256'], 'gallery_cg_entry': ['220x64'],
        'minigame_15puzzle': ['20x36'], 'king': ['260x80'], 'catch': ['289x184'],
    }
    for scene, shapes in proof.items():
        log = (OUT/scene/'log.txt').read_text(encoding='utf8')
        actual = set(re.findall(r'BOX \d+ \w+ (\d+x\d+)', log))
        require(set(shapes) <= actual, (scene, set(shapes)-actual))
    by_id = {line.split('\t')[1]: line.split('\t')[0] for line in
             (OUT/'index.tsv').read_text(encoding='utf8').splitlines()[1:]}
    for scene, sid in [('questions', 'LBSO_Q01_00014'), ('questions', 'LBSO_A01_00014'),
                       ('concept', 'LBSS_DKG01_00014'), ('enemies', 'SYSD_ENEMYDAT_00003'),
                       ('ch4_start', 'SYSD_RU04_00_05D48')]:
        require('['+by_id[sid]+']' in (OUT/scene/'log.txt').read_text(encoding='utf8'), sid)
    print('Checked native box traces and numbered file selections')
    run('boxes.py', OUT/'text.tsv', 'docs/boxes.tsv')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--glyphs', action='store_true')
    ap.add_argument('--tour', nargs='*')
    ap.add_argument('--resume', action='store_true')
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    if args.check and (args.glyphs or args.tour is not None):
        ap.error('run --check by itself')
    if args.tour is not None:
        tour(args.tour, args.resume)
    elif not args.glyphs:
        make()
    if args.glyphs or args.check:
        torture()
    if args.check:
        check()
