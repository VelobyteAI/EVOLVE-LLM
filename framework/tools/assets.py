import hashlib
import json
import math
import os
import re
import struct
import sys
import unicodedata as u
from pathlib import Path


def verify(source):
    pins = Path(__file__).resolve().parents[1] / "vendor/assets.sha256"
    for line in pins.read_text().splitlines():
        digest, name = line.split()
        with (source / name).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                raise ValueError(name)


def offsets(source):
    with (source / "model.safetensors").open("rb") as f:
        size, = struct.unpack("<Q", f.read(8))
        index = json.loads(f.read(size))

    def offset(name, *shape):
        item = index[name + ".weight"]
        start, end = item["data_offsets"]
        if (item["dtype"] != "BF16" or item["shape"] != list(shape)
                or end - start != math.prod(shape) * 2
                or not 0 <= start < end <= 1503300328 - size - 8):
            raise ValueError(name)
        return start + size + 8

    yield f'static const size_t embedding = {offset("model.embed_tokens", 151936, 1024)};'
    yield f'static const size_t output_head = {offset("lm_head", 151936, 1024)};'
    yield f'static const size_t final_norm = {offset("model.norm", 1024)};'
    layers = [
        ("pre_norm", "input_layernorm", 1024),
        ("post_norm", "post_attention_layernorm", 1024),
        ("q_norm", "self_attn.q_norm", 128),
        ("k_norm", "self_attn.k_norm", 128),
        ("q_proj", "self_attn.q_proj", 2048, 1024),
        ("k_proj", "self_attn.k_proj", 1024, 1024),
        ("v_proj", "self_attn.v_proj", 1024, 1024),
        ("o_proj", "self_attn.o_proj", 1024, 2048),
        ("v_gate", "mlp.gate_proj", 3072, 1024),
        ("v_up", "mlp.up_proj", 3072, 1024),
        ("v_down", "mlp.down_proj", 1024, 3072),
    ]
    for key, name, *shape in layers:
        starts = [offset(f"model.layers.{i}.{name}", *shape) for i in range(28)]
        yield f'static const size_t {key}[28] = {{ {", ".join(map(str, starts))} }};'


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


def tokenizer(source):
    config = json.loads((source / "tokenizer.json").read_bytes())
    model = config["model"]
    vocab = model["vocab"]
    if sorted(vocab.values()) != list(range(151643)):
        raise ValueError("ordinary token range")
    direct = [*range(33, 127), *range(161, 173), *range(174, 256)]
    other = sorted(set(range(256)) - set(direct))
    mapped = {b: chr(b) for b in direct}
    mapped.update({b: chr(i + 256) for i, b in enumerate(other)})
    reverse = {c: b for b, c in mapped.items()}
    initial = words([vocab[mapped[b]] for b in range(256)])
    tokens = [bytes(reverse[c] for c in word) for word in sorted(vocab, key=vocab.get)]
    for added in config["added_tokens"]:
        if added["id"] != len(tokens) or added["special"] != (added["id"] < 151657):
            raise ValueError(added)
        tokens.append(added["content"].encode())
    markers = tokens[151643:]
    if (len(tokens) != 151669 or len(set(markers)) != 26 or not all(markers)
            or markers[:3] != [b"<|endoftext|>", b"<|im_start|>", b"<|im_end|>"]
            or markers[-2:] != [b"<think>", b"</think>"]):
        raise ValueError("chat markers")
    ends, raw = [0], bytearray()
    for token in tokens:
        raw.extend(token)
        ends.append(len(raw))
    merges = rows((vocab[a], vocab[b], rank, vocab[a + b])
                  for rank, (a, b) in enumerate(model["merges"]))
    pieces = [initial, *unicode_tables(), merges, words(ends), raw]
    starts = [4 * (1 + len(pieces))]
    for piece in pieces:
        starts.append(starts[-1] + len(piece))
    return words(starts) + b"".join(pieces)


if __name__ == "__main__":
    source, target = map(Path, sys.argv[1:])
    verify(source)
    (target / "offsets.h").write_text("\n".join(offsets(source)) + "\n")
    (target / "tokens.bin").write_bytes(tokenizer(source))
