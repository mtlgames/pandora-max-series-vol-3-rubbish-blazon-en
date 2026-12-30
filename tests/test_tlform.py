"""Translator form: no byte of the original gets lost, and English compiles to encodable, fitting markup."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import batches  # noqa: E402
import tlform  # noqa: E402
from text_sources import JP  # noqa: E402


def entry(sid):
    return batches.index()[sid]


def compose(sid, en):
    e = entry(sid)
    markup, bad = tlform.compose(e['_row'], en, e['box'], e['limit'])
    JP.encode(markup)
    return markup, bad


def test_parts_are_lossless():
    for e in batches.index().values():
        jp = e['_row']['jp']
        joined = ''.join(tlform.parts(jp))
        assert joined.replace('　', '') == tlform.GLUE.sub('', jp).replace('　', ''), e['id']


def test_view_tokens_are_restorable():
    for e in batches.index().values():
        for token in re.findall(r'\[[^\]]*\]', e['jp']):
            assert token.startswith('[@') or tlform.restore(token).startswith('{'), (e['id'], token)


def test_speaker_quotes_and_pauses():
    # name line, opening quote with its indent, a key press that keeps the text, wobbly shout, closing quote
    markup, bad = compose('SYSD_RU01_00_0A6AA', '[em]N-O![/em] Not with a guy like you.[page][em]Eeek![/em] '
                                                "Don't you dare touch me there!!")
    assert not bad
    assert markup.startswith('Girl{nl}"{indent}')
    assert '{waitline}{style2}Eeek!{endstyle2}' in markup and markup.endswith('"{outdent}{waitpage}')


def test_long_text_pages_with_a_key_press():
    markup, bad = compose('SYSD_RU01_00_0A7C0', 'word '*120)
    assert not bad
    for page in re.split(r'\{wait(?:line|page)?\}', markup):
        assert page.count('{nl}') < 4


def test_speaker_lines_inside_a_battle_message():
    markup, bad = compose('OVERLAY_BATTLE_09212', '"Whoa!"[wait][@フォルキュアス]"Stay calm!"')
    assert not bad
    assert '{waitpage}Phorkyas{nl}"Stay calm!"' in markup


def test_a_renamed_hero_keeps_the_name():
    markup, bad = compose('SYSD_RD_0_11_12558', '[Al] lost 20 HP.')
    assert not bad and markup == '{dynamic:0022} lost 20 HP.{waitpage}{speed:7F}{color:07}'
    markup, bad = compose('SYSD_SUKI2_004E6', entry('SYSD_SUKI2_004E6')['en'])
    assert not bad and markup.startswith('{clear}{name:00}{nl}"{indent}Chief')


def test_a_cleared_box_has_no_speaker():
    e = entry('SYSD_RD_1_10_06A2F')
    assert not e['speaker'] and compose(e['id'], e['en'])[0].startswith('{outdent}{clear}')


def test_one_line_fields_refuse_long_text():
    item = next(e for e in batches.index().values() if e['box'] == 'equipment')
    assert batches.width_problems(item, 'Knife') == []
    assert batches.width_problems(item, 'An unreasonably long item name')


def test_batch_rules():
    e = entry('SYSD_RU01_00_0A6AA')
    assert any('control codes' in p for p in batches.problems(e, 'No way!', []))
    assert batches.twin(entry('LBSO_ADAT_001CC'), None) == 'LBSO_A03_00014'
