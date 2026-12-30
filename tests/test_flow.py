"""Branch marks of the story export."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
import batches  # noqa: E402
import flow  # noqa: E402


def test_choices_lead_to_labels(monkeypatch):
    def pointer(n):
        return b'\x03'+n.to_bytes(4, 'little')
    say, choice = b'\x12\x0b', b'\x13\x09'
    # 10: choice A -> 24, 17: choice B -> 32, 24: says C, 2B: goes to 39, 32: says D, 39: says E
    code = choice+pointer(0x100)+pointer(0x28)+choice+pointer(0x101)+pointer(0x36)
    code += say+pointer(0x102)+b'\x01\x04\x06'+(0x3D-0x36+16).to_bytes(4, 'little')
    code += say+pointer(0x103)+say+pointer(0x104)
    monkeypatch.setattr(flow, 'member', lambda source: bytes(16)+code+bytes(8))
    rows = [(name, 0x100+i, [place], True) for i, (name, place) in
            enumerate(zip('ABCDE', (0x12, 0x1E, 0x2A, 0x38, 0x3F)))]
    marks = flow.marks('', rows)
    assert marks['A'] == ['-- choice, leads to 28'] and marks['B'] == ['-- choice, leads to 36']
    assert marks['C'] == ['-- 28:'] and marks['D'] == ['-- go to 3D', '-- 36:'] and marks['E'] == ['-- 3D:']


def test_every_story_script_decodes():
    sources = {e['_row']['source'] for e in batches.index().values()}
    marked = [s for s in sources if batches.labels(s)]
    assert len(marked) > 50


def test_requested_punctuation_rows_are_shown(tmp_path):
    batches.pairs((), tmp_path/'p.txt', ids=('SYSD_RU01_04_0BE35',))
    assert '>> SYSD_RU01_04_0BE35 |' in (tmp_path/'p.txt').read_text(encoding='utf-8')
