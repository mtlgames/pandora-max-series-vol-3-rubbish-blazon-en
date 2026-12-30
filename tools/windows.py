"""Display contexts for the source TSVs. The provisional 'box' is not a width."""
import re
from pathlib import Path

from text_sources import ROOT, require

# These format strings only place arguments or draw decorations. They must
# retain their bytes. Keep the extraction reversible, filter at batch export.
FORMAT = {
    'OVERLAY_BATTLE_091E8', 'OVERLAY_MOVE2D_0001C',
    'OVERLAY_LBSM_O_004AC', 'OVERLAY_LBSM_O_004B8', 'OVERLAY_LBSM_O_00250',
    'OVERLAY_LBSM_O_004A8', 'OVERLAY_LBSM_O_007AC', 'OVERLAY_LBSM_O_007B0',
    'OVERLAY_LBSM_O_00278', 'OVERLAY_NAME_00EC9', 'OVERLAY_NAME_00F00',
    'OVERLAY_LBSG_O_004E0', 'EXE_12D42', 'EXE_12D57',
}


def vm_group(sid, key, b, ptr):
    stem = Path(key).stem
    if stem == 'DEC':
        return 'enemy-profile'
    if b[ptr-12:ptr-10] == b'\x01\x3e' and b[ptr-3:ptr-1] == b'\x09\x09':
        if stem == 'QUIZ':  # string 0 is the question, 1-4 the answers; the window is 304x208 (12 00 at 3867)
            return 'choice' if b[ptr-5] else 'quiz'
        return 'pickup'
    op = b[ptr-7:ptr-5]
    if op in (b'\x13\x03', b'\x13\x05') or b[ptr-11:ptr-9] == b'\x13\x09':
        return 'choice'
    if stem == 'STAFF' and op == b'\x12\x02':
        return 'credit-caption' if b[ptr-3] == 3 else 'credits'
    if sid in ('SYSD_RD_7_20_0A01C', 'SYSD_RU01_03_0EB99', 'SYSD_RU01_03_101A0'):
        return 'time-card'
    if stem == 'MAIN' and b[ptr-3] == 2:
        return 'name-prompt'
    if stem.startswith(('MF', 'NE0')) or key.startswith('WORLDD.'):
        return 'field'
    if stem in ('BT_ITEM', '2DENEMY'):
        return 'battle'
    if stem in ('TALK', 'TAIDAN', 'OUTSTORY', 'SISYA_Y'):
        return 'narration'
    if stem.startswith(('TI0', 'CA00', 'CATCH')):
        return 'bonus-talk'
    # 12 00, box 0, style 1, x=16, y=32, w=289, h=184. A number
    # of scripts call shared window setup code instead of opening inline.
    if b[ptr-34:ptr-7].endswith(bytes.fromhex('080010090800200908012101090801b80009')):
        return 'narration'
    return 'dialogue'


def groups(row, data, catalog):
    sid, kind, jp, key, off, size, refs = row[:7]
    if sid in FORMAT:
        return ()
    if kind == 'dialogue':
        primary = vm_group(sid, key, data, int(refs[4:], 16))
        if primary == 'dialogue' and '{indent}' not in jp:
            return ('dialogue', 'narration')
        return (primary,)
    if kind == 'catalog':
        category, detail = catalog[off]
        if category < 10:
            return ('item-info', 'shop-info', 'dic-info') if detail else ('equipment', 'shop', 'dic-name')
        return ('skill-info', 'dic-info') if detail else ('skill', 'dic-name')
    if kind == 'names':
        if key == 'SLPS_026.37' and 0x7b0 <= off < 0xc95:
            return ('title',)
        if key.startswith('OVERLAY.GRP/LBSM'):
            return ('status-name',)
        return ('party', 'speaker')
    if kind == 'debug':
        return ('choice',)
    if kind == 'convert':
        if key.endswith('SL_NAME2.BIN') or off < 0x129e8:
            return ('convert-file',)
        if off == 0x129e8:
            return ('convert-heading',)
        if off == 0x12a13:
            return ('convert-slot',)
        if off < 0x12a13:
            return ('convert-choice',)
        return ('convert-help' if off >= 0x12d97 else 'convert',)
    if kind == 'save':
        if off <= 0x5c3f2 or off == 0x5c880:
            return ('save-heading',)
        if off == 0x5c524:
            return ('yes-no',)
        if off in (0x5c7d8, 0x5c805):
            return ('save-stats',)
        return ('save',)
    if kind == 'entry':
        return ('keyboard-help' if off == 0xf77 else 'name-confirm',)
    if kind == 'menu':
        if off in (0x1f8, 0x25c, 0x634, 0x780):
            return ('stat-label',)
        if off in (0x28c, 0x298, 0x2a4):
            return ('status-tab',)
        if 0x41c <= off <= 0x42c or 0x5b4 <= off <= 0x5dc:
            return ('command',)
        if 0x658 <= off <= 0x670 or off == 0x4a0:
            return ('slot',)
        if off >= 0x724 or off in (0x2b8, 0x67c, 0x684):
            return ('detail-label',)
        return ('help',)
    if kind == 'dictionary':
        return ('dic-heading' if off < 0x358 and '/DIC.' in key else 'dic-name',)
    if kind == 'gallery':
        if off == 0x4bc:
            return ('gallery-help',)
        if off < 0x870:
            return ('girl' if off < 0x7d0 else 'place',)
        if off < 0x1170:
            return ('profile',)
        if off < 0x3ca4:
            return ('counter',)
        return ('minigame',)
    if kind in ('comment', 'fixed', 'question'):
        if key.startswith('LBSS.'):
            return ('concept',)
        return ('question' if '/Q' in key else 'answer',)
    if kind == 'extras':
        if off < 0x868:
            return ('notice' if off in (0x1f0, 0x2cc, 0x3d0, 0x4a0, 0x5cc, 0x6d4) else 'notice-body',)
        if off < 0xc9c:
            return ('rules',)
        if off < 0x33c4:
            return ('letters',)
        if off < 0x5014:
            return ('postcard',)
        if off < 0x5f44:
            return ('question-no',)
        return ('qa-heading' if off < 0x5f6c else 'qa-guide',)
    if kind == 'king':
        if off in (0x234, 0x644):
            return ('retire',)
        if off == 0x638:
            return ('timer',)
        return ('king-guide' if off < 0x73c else 'king-help',)
    return (kind,)


def limits():
    result = {}
    for line in (ROOT/'docs/boxes.tsv').read_text(encoding='utf8').splitlines()[1:]:
        group, wrap, maximum, shot, note = line.split('\t')
        spacing, lines, desc = note.split(' ', 2)
        require(wrap == 'px' and group not in result and desc, group)
        result[group] = int(maximum), int(spacing), int(lines), shot
    return result


def pixels(text, spacing):
    from latin import WIDTHS
    return sum(WIDTHS[c]+spacing for c in text)


def check_literal(group, bounds, text):
    """Check the marker's static runs. A substituted field has a separate budget."""
    width, spacing, _, _ = bounds
    if group == 'grid':
        require(len(text) == 24 and width == 24*(9+spacing), text)
    elif group == 'card':
        require(len(text.encode('cp932')) == 46, text)
    else:
        # A position change starts a new field. Whole-line checks with
        # concrete argument expansions belong in the translation lint.
        for field in re.split(r'\\n|W{8,}|０+', text):
            advance = sum(16 if c == '１' else pixels(c, spacing) for c in field)
            require(advance <= width, (group, field, advance, width))


def ruler(tag, width, spacing):
    """End at the target advance, including spacing. Vary narrow strokes at the right."""
    start = '['+tag+'] The quick brown fox jumps over the lazy dog.'
    fill = {0: ''}
    for i in range(1, width+1):
        for c in 'WiIl!':
            remain = i-pixels(c, spacing)
            if remain in fill:
                fill[i] = c+fill[remain]
                break
    for n in range(len(start), len(tag)+1, -1):
        remain = width-pixels(start[:n], spacing)
        if remain in fill:
            return start[:n]+fill[remain]
    return tag+fill[width-pixels(tag, spacing)]


def drawn(text):
    """Approximate variable fields for stress selection. Check actual arguments at insertion."""
    def render(match):
        op, arg = match.groups()
        if op in ('clear', 'nl', 'waitpage', 'waitline', 'xy', 'xy16'):
            return r'\n'
        if op in ('name', 'surname', 'argname', 'argsurname'):
            return 'W'*8
        if op in ('num', 'auto', 'zeros', 'hex'):
            return '０'*int(arg, 16)
        if op in ('str', 'dynamic'):
            return 'W'*16
        return ''
    return re.sub(r'\{(\w+)(?::(\w+))?\}', render, text)
