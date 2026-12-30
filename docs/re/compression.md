# Compression

All compressed assets on the disc (the main executable, compressed overlays, `.SFL`, `.Z32`, and compressed `.DIV` images) use a single custom Pandora Box LZSS variant with three interleaved 32-bit streams.

## Pandora Box LZ format — **verified**

- **How verified:** Disassembled directly from the self-extracting stub at `0x80133DE4`–`0x8013402C` in `SLPS_026.37` (file offset `0x345E4`), reimplemented in Python, and tested byte-for-byte on:
  - `SLPS_026.37` payload (`0x33DE4` compressed -> `0x76808` decompressed, exact consumption to stub entry);
  - `OVERLAY.GRP/LBSM_O.LZ` (`33,888` -> `91,048` bytes, exact consumption);
  - `LBST.BIN/TITLESET.SFL` (`168,168` -> `275,620` bytes, identical to uncompressed `TITLESET.FUS`);
  - `LBSM.BIN/STA.SFL`, `LBSM.BIN/AC00.Z32`, `LBSG.BIN/GR002.Z32` (all decompress to valid PS1 TIMs);
  - `SYSG.GRP/SBHELP.DIV`, `RUWGRAPH.GRP/OPTIONB.DIV`, `RUWGRAPH.GRP/SYSTEM1.DIV` (`comp_type == 2`).

### Stream layout

1. Header: `s32 out_len` (little-endian uncompressed byte count).
2. Body: a single stream of little-endian `u32` words consumed on demand by **three independent sub-buffers** (each pulls the next `u32` from the shared input pointer whenever its own buffer empties):
   - **Flag bitstream** (`$v0`, `$v1` remaining bits): 32 bits per word, consumed **MSB-first** (`bit = (v0 >> 31) & 1; v0 <<= 1`). Multi-bit reads `read_bits(n)` splice across word boundaries if `$v1 < n`.
   - **Literal / short-distance byte buffer** (`$t6`, `$t7` remaining bytes): 4 bytes per word, consumed **LSB-first** (`b = t6 & 0xFF; t6 >>= 8`).
   - **Long-match halfword buffer** (`$t8`, `$t9` remaining halfwords): 2 halfwords per word, consumed **LSB-first** (`h = t8 & 0xFFFF; t8 >>= 16`).

### Decoding loop (while `remaining > 0`)

- Bit `0`: **literal byte** — read 1 byte from byte buffer, emit, `remaining -= 1`.
- Bits `10`: **short match** — read `b` from byte buffer (`disp = b - 256`, range `-256..-1`); read 2 bits `k = read_bits(2)`; `length = k + 2` (2..5); if `k == 3`, read extended length.
- Bits `11`: **long match** — read `h` from halfword buffer; `k = (h >> 13) & 7`, `disp = (h & 0x1FFF) - 8192` (range `-8192..-1`), `length = k + 3` (3..10); if `k == 7`, read extended length.
- **Extended length** (when `k == 3` for short or `k == 7` for long):
  - Count unary `1`-bits until a `0`-bit: `cnt` = number of `1`-bits read.
  - If `cnt > 0`: `length += 1 + read_bits(cnt)`.
- **Copy:** `remaining -= length`; copy `length` bytes sequentially from `out_pos + disp` (overlapping copy / RLE when `disp == -1`).

### Recompression — verified

- `tools/pandora_lz.py` allocates a zero-filled word when each buffer first needs one and fills it in place. The short distance byte must be allocated **before** the two length bits, which can trigger a flag refill.
- Greedy longest match, nearest on ties, with overlapping copies and an 8,192-byte length cap. The retail encoder uses short distances 1–255 and long distances 256–8,192. A two-byte match at distance 256 is skipped even though the decoder accepts that distance in short form.
- For length at or above the extension threshold, let `extra = length - threshold` and `n = extra.bit_length()`. Emit `n` ones, a zero, then (when `n > 0`) `extra - 1` in `n` bits.
- `python -X utf8 tools/build.py --identity` checks exact recompression of the main EXE, both copies of `LBSM_O.LZ`, `TITLESET.SFL`, `AC00.Z32`, `SBHELP.DIV` and both tiles of `ONI00.DIV` on every run. It also rebuilds every archive and bundle before comparing the mastered disc with the dump. Add `--all-lz` for all 2,703 known LZ streams (several minutes).
- For `SLPS_026.37` itself, the real EXE payload (`0x76800` bytes) sits after an 8-byte load header at `0x8000FFF8`: `u32 load_addr = 0x80010000`, `u32 entry_pc = 0x8001446C`. The compressed blob is loaded by the PS-X EXE header at `0x80100000..0x80133DE4`, and the stub at `0x80133DE4` decompresses to `0x8000FFF8` and jumps to `*(0x8000FFFC)`. Note: we can recompress with the exact same stub (or ship an uncompressed PS-X EXE if needed, though keeping the compressed EXE avoids moving `SLPS_026.37`'s LBA or changing disc layout).
