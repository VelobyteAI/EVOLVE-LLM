import hashlib
import os
import re
import struct
import unicodedata as u
from pathlib import Path


def scalar(cp):
    return cp < 0xd800 or 0xe000 <= cp <= 0x10ffff


def unicode_tables():
    if u.unidata_version != "16.0.0":
        raise ValueError(u.unidata_version)
    raw = Path(os.environ["NORMALIZATION_TABLES"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != "83736e2488e7f5e513317e035dfd476611248227efe0a456fddb8a641fe9ade6":
        raise ValueError("expected unicode-normalization-alignments 0.1.12")
    def keys(name):
        section = raw.decode().split("const " + name + ":", 1)[1].split("];", 1)[0]
        return [int(x, 16) for x in re.findall("0x[0-9a-fA-F]+", section)]
    combining = {x >> 8: x & 255 for x in keys("CANONICAL_COMBINING_CLASS_KV")}
    decomposable = set(keys("CANONICAL_DECOMPOSED_KV"))
    classes = bytearray()
    expanded, decompositions, compositions = [], [], []
    for cp in range(0x110000):
        c = chr(cp)
        group = u.category(c)[0]
        space = c.isspace() and cp not in range(28, 32)
        kind = 1 if group == "L" else 2 if group == "N" else 3 if space else 0
        classes.extend([kind, combining.get(cp, 0)])
        if cp not in decomposable and not 0xac00 <= cp <= 0xd7a3:
            continue
        nfd = u.normalize("NFD", c)
        if nfd != c:
            decompositions.append((cp, 0, len(expanded), len(nfd)))
            expanded.extend(map(ord, nfd))
        pair = u.decomposition(c).split()
        if cp in decomposable and len(pair) == 2 and not pair[0].startswith("<"):
            a, b = (int(s, 16) for s in pair)
            if u.normalize("NFC", chr(a) + chr(b)) == c:
                compositions.append((a, b, cp, 0))
        if 0xac00 <= cp <= 0xd7a3:
            tail = (cp - 0xac00) % 28
            a = cp - tail if tail else ord(nfd[0])
            compositions.append((a, ord(nfd[-1]), cp, 0))
    if any(not scalar(cp) for cp in expanded) or any(not scalar(cp) for _, _, cp, _ in compositions):
        raise ValueError("normalization scalar")
    if any(start + count > len(expanded) for _, _, start, count in decompositions):
        raise ValueError("normalization range")
    return classes, words(expanded), rows(decompositions), rows(compositions)


def words(numbers):
    return struct.pack(f"<{len(numbers)}I", *numbers)


def rows(entries):
    entries = sorted(entries)
    if len({(a, b) for a, b, _, _ in entries}) != len(entries):
        raise ValueError("duplicate lookup key")
    return b"".join(struct.pack("<IIII", *row) for row in entries)
