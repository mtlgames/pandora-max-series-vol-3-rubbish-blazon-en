"""Read and rebuild sector archives and nested DATALINKER bundles without renaming entries."""
import struct
from dataclasses import dataclass

MAGIC = b"DATALINKER_V1.00"


@dataclass(frozen=True)
class Member:
    name: str
    offset: int
    size: int


class Archive:
    """Keep directory order, including repeated names. Replacement keys are zero-based indices."""

    def __init__(self, data: bytes):
        self.data = data
        bundle = data.startswith(MAGIC)
        self.alignment = 1 if bundle else 2048
        self.directory = 20 if bundle else 8
        count, = struct.unpack_from("<I", data, self.directory - 4)
        names = self.directory + 12 * count
        if not count or names > len(data):
            raise ValueError("invalid archive directory")
        self.members = []
        end = names
        for i in range(count):
            ptr, size, offset = struct.unpack_from("<III", data, self.directory + 12 * i)
            if not bundle:
                ptr &= 0xffff  # tag in the upper half stays in the original header
            if ptr < names or offset + size > len(data):
                raise ValueError(f"invalid archive entry {i}")
            stop = data.index(0, ptr, offset)
            end = max(end, stop + 1)
            self.members.append(Member(data[ptr:stop].decode("cp932"), offset, size))
        if not bundle and struct.unpack_from("<I", data)[0] != end:
            raise ValueError("unexpected archive header size")
        for member in self.members:
            if member.offset != self._aligned(end):
                raise ValueError(f"unexpected offset for {member.name}")
            end = member.offset + member.size
        if self._aligned(end) != len(data):
            raise ValueError("unexpected archive trailer")

    def _aligned(self, pos):
        return pos + (-pos % self.alignment)

    def read(self, index: int) -> bytes:
        member = self.members[index]
        return self.data[member.offset:member.offset + member.size]

    def repack(self, changes: dict[int, bytes]) -> bytes:
        unknown = changes.keys() - range(len(self.members))
        if unknown:
            raise KeyError(f"unknown archive indices {unknown}")
        out = bytearray(self.data[:self.members[0].offset])
        for i, member in enumerate(self.members):
            payload = changes[i] if i in changes else self.read(i)
            struct.pack_into("<II", out, self.directory + 12 * i + 4, len(payload), len(out))
            out.extend(payload)
            # Retail sector tails contain arbitrary bytes. Keep them on a no-op rebuild.
            if len(payload) == member.size:
                end = member.offset + member.size
                out.extend(self.data[end:self._aligned(end)])
            else:
                out.extend(bytes(self._aligned(len(out)) - len(out)))
        return bytes(out)
