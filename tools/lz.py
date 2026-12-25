"""The game's LZSS (decoder at EXE 0x80018000).

Stream: u24 BE raw size, u24 BE (not read by the decoder loop), then flag bytes, LSB first: 0 = literal,
1 = match of two bytes: high nibble = length (+3; 0xF means one more byte, length = byte + 18),
low 12 bits = distance - 1.

usage: lz.py d IN OUT | lz.py c IN OUT
"""
import sys
from pathlib import Path

WINDOW = 0x1000
MAXLEN = 255 + 18


def decompress(data):
    size = int.from_bytes(data[:3], "big")
    out = bytearray()
    pos, flags, bits = 6, 0, 0
    while len(out) < size:
        if not bits:
            flags, bits = data[pos], 8
            pos += 1
        if flags & 1:
            word = data[pos] << 8 | data[pos + 1]
            pos += 2
            length, dist = word >> 12, (word & 0xFFF) + 1
            if length == 0xF:
                length = data[pos] + 15
                pos += 1
            for _ in range(length + 3):
                out.append(out[-dist])
        else:
            out.append(data[pos])
            pos += 1
        flags >>= 1
        bits -= 1
    if len(out) != size:
        raise ValueError(f"decompressed {len(out)} bytes, header says {size}")
    return bytes(out)


def compress(raw):
    """Greedy longest match. The second header field is the total stream length."""
    out = bytearray()
    heads = {}
    pos, n = 0, len(raw)
    while pos < n:
        flag_at = len(out)
        out.append(0)
        for bit in range(8):
            if pos >= n:
                break
            best, best_dist = 0, 0
            limit = min(MAXLEN, n - pos)
            if limit >= 3:
                for cand in reversed(heads.get(raw[pos:pos + 3], ())):
                    dist = pos - cand
                    if dist > WINDOW:
                        break
                    length = 3
                    while length < limit and raw[cand + length] == raw[pos + length]:
                        length += 1
                    if length > best:
                        best, best_dist = length, dist
                        if length == limit:
                            break
            if best >= 3:
                out[flag_at] |= 1 << bit
                nibble = min(best - 3, 0xF)
                out += (nibble << 12 | best_dist - 1).to_bytes(2, "big")
                if nibble == 0xF:
                    out.append(best - 18)
                step = best
            else:
                out.append(raw[pos])
                step = 1
            for i in range(pos, pos + step):
                heads.setdefault(raw[i:i + 3], []).append(i)
            pos += step
    return n.to_bytes(3, "big") + (len(out) + 6).to_bytes(3, "big") + bytes(out)


def decompress_words(data):
    """The minigame archives' LZ: u32 LE raw size, u32 LE stream length (header included), then u16 flags
    (LSB first) each followed by 16 u16 items: literal word, or match: high nibble + 2 = length in words,
    low 12 bits + 1 = distance in words."""
    raw, total = (int.from_bytes(data[i:i + 4], "little") for i in (0, 4))
    out = bytearray()
    pos = 8
    while len(out) < raw:
        flags = int.from_bytes(data[pos:pos + 2], "little")
        pos += 2
        for bit in range(16):
            if len(out) >= raw:
                break
            if pos + 2 > total:
                raise ValueError("stream ran out")
            word = int.from_bytes(data[pos:pos + 2], "little")
            pos += 2
            if flags >> bit & 1:
                dist = ((word & 0xFFF) + 1) * 2
                if dist > len(out):
                    raise ValueError("match before start")
                for _ in range(((word >> 12) + 2) * 2):
                    out.append(out[-dist])
            else:
                out += word.to_bytes(2, "little")
    if len(out) != raw:
        raise ValueError(f"decompressed {len(out)} bytes, header says {raw}")
    return bytes(out)


def compress_words(raw):
    """Greedy longest match for decompress_words: matches of 2-17 words, up to 4,096 words back."""
    if len(raw) % 2:
        raise ValueError("odd length: the stream holds 16-bit words")
    words = [raw[i:i + 2] for i in range(0, len(raw), 2)]
    out, heads, pos, n = bytearray(8), {}, 0, len(words)
    while pos < n:
        flag_at, flags = len(out), 0
        out += b"\0\0"
        for bit in range(16):
            if pos >= n:
                break
            best, best_dist, limit = 0, 0, min(17, n - pos)
            if limit >= 2:
                for cand in reversed(heads.get((words[pos], words[pos + 1]), ())):
                    if pos - cand > WINDOW:
                        break
                    length = 2
                    while length < limit and words[cand + length] == words[pos + length]:
                        length += 1
                    if length > best:
                        best, best_dist = length, pos - cand
                        if length == limit:
                            break
            step = best or 1
            if best:
                flags |= 1 << bit
                out += ((best - 2) << 12 | best_dist - 1).to_bytes(2, "little")
            else:
                out += words[pos]
            for i in range(pos, min(pos + step, n - 1)):
                heads.setdefault((words[i], words[i + 1]), []).append(i)
            pos += step
        out[flag_at:flag_at + 2] = flags.to_bytes(2, "little")
    out[:8] = len(raw).to_bytes(4, "little") + len(out).to_bytes(4, "little")
    return bytes(out)


def main():
    func = decompress if sys.argv[1] == "d" else compress
    Path(sys.argv[3]).write_bytes(func(Path(sys.argv[2]).read_bytes()))


if __name__ == "__main__":
    main()
