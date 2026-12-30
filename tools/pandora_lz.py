"""Pandora Box LZ streams, including the one at SLPS_026.37 + 0x800.

The three buffers share a single word cursor. See docs/re/compression.md.
"""
import struct


def decompress(data: bytes, offset: int = 0) -> tuple[bytes, int]:
    """Return the unpacked bytes and the number of bytes consumed, including the length."""
    pos = offset

    def word():
        nonlocal pos
        if pos < 0 or pos + 4 > len(data):
            raise ValueError("truncated LZ stream")
        value, = struct.unpack_from("<I", data, pos)
        pos += 4
        return value

    flags = remaining = 0

    def bit():
        nonlocal flags, remaining
        if not remaining:
            flags, remaining = word(), 32
        remaining -= 1
        return (flags >> remaining) & 1

    def units(width):
        while True:
            value = word()
            for _ in range(32 // width):
                yield value & ((1 << width) - 1)
                value >>= width

    size = word()
    octets, halves = units(8), units(16)
    out = bytearray()
    while len(out) < size:
        if not bit():
            out.append(next(octets))
            continue
        if not bit():
            distance = 256 - next(octets)
            length = 2 + (bit() << 1) + bit()
            extended = length == 5
        else:
            value = next(halves)
            distance = 8192 - (value & 8191)
            length = 3 + (value >> 13)
            extended = length == 10
        if extended:
            width = 0
            while bit():
                width += 1
                if width > 31:
                    raise ValueError("invalid LZ length")
            if width:
                extra = 0
                for _ in range(width):
                    extra = (extra << 1) | bit()
                length += 1 + extra
        if distance > len(out) or len(out) + length > size:
            raise ValueError(f"invalid LZ match at {len(out):#x}")
        # A match can extend into its own output, including single-byte runs.
        start = len(out) - distance
        pattern = out[start:start + length]
        out.extend((pattern * ((length + distance - 1) // distance))[:length])
    return bytes(out), pos - offset


def _match(data, pos, window=8192):
    """Longest match, nearest on ties. The original encoder uses short distances 1..255."""
    end = min(len(data), pos + 8192)
    start = max(0, pos - window)
    length, distance = 1, 0
    # A two-byte match is profitable only in the short window.
    if pos + 2 <= end:
        hit = data.rfind(data[pos:pos + 2], max(0, pos - 255), pos + 1)
        if hit >= 0:
            length, distance = 2, pos - hit
    wanted = 3
    while pos + wanted <= end:
        # Include overlap, but the last possible match must start before pos.
        hit = data.rfind(data[pos:pos + wanted], start, pos + wanted - 1)
        if hit < 0:
            break
        distance, length = pos - hit, wanted
        while pos + length < end and data[hit + length] == data[pos + length]:
            length += 1
        wanted = length + 1
    return distance, length


def _extra(length, base):
    """Bits of the length beyond the token's own field."""
    return 2 * (length - base).bit_length() + 1 if length >= base else 0


def cheapest(data):
    """[(distance, length)] by position for the fewest bits, for a stream that has to be smaller than the original's."""
    end = len(data)
    cost, best = [0] * (end + 1), [(0, 1)] * end
    for pos in range(end - 1, -1, -1):
        low, pick = 9 + cost[pos + 1], (0, 1)
        far = _match(data, pos)
        near = far if far[0] < 256 else _match(data, pos, 255)
        for (distance, longest), base, bits in ((near, 5, 12), (far, 10, 18)):
            if not distance or bits == 18 and distance < 256:
                continue
            shortest = 2 if bits == 12 else 3
            for length in {longest, *range(shortest, min(longest, 48) + 1)}:
                c = bits + _extra(length, base) + cost[pos + length]
                if c < low:
                    low, pick = c, (distance, length)
        cost[pos], best[pos] = low, pick
    return best


def compress(data: bytes, best=None) -> bytes:
    """Allocate each 32-bit word when the decoder would first request it. `best`: cheapest(data) in place of the
    original encoder's longest match."""
    out = bytearray(struct.pack("<I", len(data)))
    flag_pos = left = 0

    def bits(value, width):
        nonlocal flag_pos, left
        for shift in range(width - 1, -1, -1):
            if not left:
                flag_pos, left = len(out), 32
                out.extend(bytes(4))
            left -= 1
            if (value >> shift) & 1:
                out[flag_pos + left // 8] |= 1 << (left % 8)

    def slots(width):
        while True:
            start = len(out)
            out.extend(bytes(4))
            yield from range(start, start + 4, width)

    octets, halves = slots(1), slots(2)
    pos = 0
    while pos < len(data):
        distance, length = best[pos] if best else _match(data, pos)
        if not distance:
            bits(0, 1)
            out[next(octets)] = data[pos]
        else:
            if distance < 256:
                bits(2, 2)
                out[next(octets)] = 256 - distance
                bits(min(length - 2, 3), 2)
                base = 5
            else:
                bits(3, 2)
                value = (min(length - 3, 7) << 13) | (8192 - distance)
                struct.pack_into("<H", out, next(halves), value)
                base = 10
            if length >= base:
                extra = length - base
                width = extra.bit_length()
                bits((1 << width) - 1, width)
                bits(0, 1)
                if width:
                    bits(extra - 1, width)
        pos += length
    return bytes(out)
