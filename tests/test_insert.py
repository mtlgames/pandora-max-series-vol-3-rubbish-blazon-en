"""The insertion compiler on made-up files: what it may write over, and that pointers follow their strings."""
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import insert  # noqa: E402
import pandora_lz  # noqa: E402


class Row:
    def __init__(self, id, off, size, new, refs=()):
        self.id, self.off, self.size, self.new, self.refs = id, off, size, new, list(refs)

    def value(self):
        return self.new


class Place(unittest.TestCase):
    def test_zeros_past_the_padding_are_left_alone(self):
        # string of 6 at 0, its end and padding to 8, a zero word at 8 that the game uses, then a string of 6 at 12
        data = bytearray(b"AAAAAA\0\0"+bytes(4)+b"BBBBBB\0\0")
        at = {}
        rows = [Row("a", 0, 6, b"1234567", "p"), Row("b", 12, 6, b"abcdefg", "p")]
        left = insert.place(data, rows, lambda r: 1, lambda r, a: at.__setitem__(r.id, a))
        self.assertEqual(left, [])
        self.assertEqual(data[8:12], bytes(4))
        for r in rows:
            self.assertEqual(data[at[r.id]:at[r.id]+8], r.new+b"\0")

    def test_too_long_is_reported(self):
        data = bytearray(b"AAAAAA\0\0"+bytes(20))
        left = insert.place(data, [Row("a", 0, 6, b"123456789", "p")], lambda r: 1, lambda r, a: None)
        self.assertEqual([rs[0].id for rs, _ in left], ["a"])

    def test_bad_packing_is_retried(self):
        # best fit, longest first, puts 5+4 into the room of 10 and leaves no room for one 5; 5+5 and 4+4 fit
        data = bytearray(bytes(18))
        rows = [Row("x", 0, 9, b"aaaa", "p"), Row("y", 10, 7, b"bbbb", "p"), Row("z", 0, 9, b"ccc", "p"),
                Row("w", 10, 7, b"ddd", "p")]
        self.assertEqual(insert.place(data, rows, lambda r: 1, lambda r, a: None), [])

    def test_array_records(self):
        rows = [Row("a", 0, 4, b"", ["p"]), Row("b", 16, 4, b""), Row("c", 32, 4, b""), Row("d", 100, 4, b"", ["p"]),
                Row("e", 300, 4, b"")]
        self.assertEqual(insert.steps(rows), {"a": 16, "b": 16, "c": 16})

    def test_script_overflow_goes_before_the_label_table(self):
        # word 0 = label table, a pointer at 4, the string at 8
        original = struct.pack("<II", 16, 8)+b"ABCD"+bytes(4)+b"LABL"
        row = Row("a", 8, 4, b"twelve bytes", [("abs", "4")])
        row.kind = "dialogue"
        out = insert.vm(original, [row])
        table, text = struct.unpack_from("<II", out)
        self.assertEqual(out[table:], b"LABL")
        self.assertEqual(out[text:text+16], b"twelve bytes"+bytes(4))


    def test_writable_buffers_never_move_or_leak_slack(self):
        # Two 16-byte writable runtime buffers followed by a movable string; the buffers stay in place and their
        # trailing zero slack is never handed to the movable string.
        data = bytearray(b"AAAA" + bytes(12) + b"BBBB" + bytes(12) + b"CCCCCCCC\0\0\0\0")
        at = {}
        rows = [
            Row("w1", 0, 4, b"12345678", [("hi", "0+4")]),
            Row("w2", 16, 4, b"abcdefgh", [("hi", "8+C")]),
            Row("m1", 32, 8, b"MOVED_123456", [("hi", "10+14")]),
        ]
        left = insert.place(data, rows, lambda r: 1, lambda r, a: at.__setitem__(r.id, a),
                            writable=lambda r: r.id.startswith("w"))
        self.assertEqual([rs[0].id for rs, _ in left], ["m1"])
        self.assertNotIn("w1", at)
        self.assertNotIn("w2", at)
        self.assertEqual(data[0:16], b"12345678" + bytes(8))
        self.assertEqual(data[16:32], b"abcdefgh" + bytes(8))

    def test_table_writes_english_and_updates_pointers(self):
        # Header + 2-entry offset table at 0x10..0x18 pointing to two 4-NUL-terminated strings.
        s0_off, s1_off = 0x18, 0x2C
        original = (
            struct.pack("<IIIIII", 0x44, 0, 0, 0, s0_off, s1_off)
            + b"OLD_STRING_ONE\0\0\0\0\0\0"
            + b"OLD_STRING_TWO_PAD\0\0\0\0\0\0"
        )
        rows = [
            Row("s0", s0_off, 14, b"Prologue: Park", [("abs", "10")]),
            Row("s1", s1_off, 18, b"Day 1: Station", [("abs", "14")]),
        ]
        out, left = insert.table(original, rows)
        self.assertEqual(left, [])
        self.assertEqual(len(out), len(original))
        self.assertNotEqual(out, original)
        for r in rows:
            ptr = struct.unpack_from("<I", out, int(r.refs[0][1], 16))[0]
            self.assertEqual(out[ptr:ptr + len(r.new) + 4], r.new + bytes(4))


class Cheapest(unittest.TestCase):
    def test_roundtrip_and_never_larger(self):
        data = b"The hero, the hero's friend and the hero's friend's dragon. "*40+bytes(range(256))+bytes(3000)
        small = pandora_lz.compress(data, pandora_lz.cheapest(data))
        self.assertEqual(pandora_lz.decompress(small)[0], data)
        self.assertLessEqual(len(small), len(pandora_lz.compress(data)))


if __name__ == "__main__":
    unittest.main()
