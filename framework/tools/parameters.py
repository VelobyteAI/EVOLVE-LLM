import json
import re
import sys
from pathlib import Path


def vector(xs):
    return "[ " + ", ".join(map(str, xs)) + " ]"


def emit(profile, native, directory):
    name = profile["model"]
    lead = profile.get("lead", "")
    if not re.fullmatch(r"[A-Za-z0-9._-]+/[A-Za-z0-9._-]+", name):
        raise ValueError("invalid model name")
    if lead not in ("", "user\n"):
        raise ValueError("unknown prompt heading")
    path = "descriptor.bin" if native else "model.safetensors"
    begin, end = profile["channels"]
    fields = dict(context_limit=profile["context"], output_limit=profile["max_tokens"],
                  default_tokens=profile["default_tokens"], vocabulary=profile["vocab"], marker_start=profile["ordinary"],
                  token_count=profile["count"], trie_at=profile["trie"],
                  index_at=profile["index"], data_at=profile["data"],
                  table_size=profile["size"], scan_limit=profile["scan"],
                  merge_count=(profile["trie"] - 2780872) // 16,
                  edge_count=(profile["index"] - profile["trie"]) // 16,
                  state_size=32 if native else 67108864,
                  payload_size=68 if native else 1503300328)
    prefix, suffix = profile["prefix"], profile["suffix"]
    ends, skip = profile["eos"], profile["skip"]
    for n in [begin, end, *fields.values(), *prefix, *suffix, *ends, *(n for bounds in skip for n in bounds)]:
        if type(n) is not int or not 0 <= n < 2**32 - 1:
            raise ValueError("invalid model parameter")
    if not (1 <= fields["default_tokens"] <= fields["output_limit"] < fields["context_limit"] and
            16 <= fields["output_limit"] <= 999):
        raise ValueError("unsupported generation limits")
    if not (fields["marker_start"] <= begin < end < fields["token_count"]):
        raise ValueError("invalid channel markers")
    closed = False
    for token in prefix + suffix:
        closed = token == begin or (closed and token != end)
    initial = json.dumps(closed)
    if not prefix or not suffix or not skip or not ends:
        raise ValueError("missing chat contract")
    if not (256 <= fields["marker_start"] < fields["token_count"] <= fields["vocabulary"]):
        raise ValueError("invalid vocabulary layout")
    if any(x >= fields["vocabulary"] for x in prefix + suffix + ends):
        raise ValueError("template token out of range")
    if not all(a < b <= fields["token_count"] for a, b in skip):
        raise ValueError("invalid visibility rule")
    if profile.get("literal_markers", False):
        fields["marker_start"] = fields["token_count"]
    nfc = json.dumps(profile["nfc"])
    if nfc not in ("true", "false"):
        raise ValueError("normalization flag")
    integers = "\n".join(f"abbrev pub {k} : ℕ\n{k} = {v}\n" for k, v in fields.items())
    constants = []
    for key, val in fields.items():
        if key not in ("merge_count", "edge_count"):
            ty = "u32" if key in ("vocabulary", "token_count", "marker_start") else "usize"
            constants.append(f"pub const {key.upper()}: {ty} = {val};")
    ignore = " || ".join(f"(leb {a} id && ltb id {b})" for a, b in skip)
    eos = " || ".join(f"eqb id {n}" for n in ends)
    tests = " || ".join(f"(id >= {a} && id < {b})" for a, b in skip)
    ignore = f"eqb id {begin} || eqb id {end} || " + ignore
    tests = f"id == {begin} || id == {end} || " + tests
    match = " || ".join(f"id == {n}" for n in ends)
    label = json.dumps(',"model":"' + name + '","choices":[{"index":0,')
    spec = f'''from Prim.Native.Nat use ℕ
from native.Bool use eqb, ltb, leb
from std.Bool use Bool, true, false, cond, ◌||◌, ◌&&◌
from std.List use List, [], ◌∷◌
from text.TextBytes use bytes

{integers}
abbrev pub model_name : List ℕ
model_name = bytes "{name}"

abbrev pub model_field : List ℕ
model_field = bytes {label}

abbrev pub payload_path : List ℕ
payload_path = {vector(list(path.encode()) + [0])}

abbrev pub chat_lead : List ℕ
chat_lead = bytes {json.dumps(lead)}

abbrev pub before_user : List ℕ
before_user = {vector(prefix)}

abbrev pub after_user : List ℕ
after_user = {vector(suffix)}

abbrev pub use_nfc : Bool
use_nfc = {nfc}

abbrev pub concealed : Bool
concealed = {initial}

abbrev pub conceal : Bool → ℕ → Bool
conceal old id = cond (eqb id {begin}) true (cond (eqb id {end}) false old)

abbrev pub hidden : ℕ → Bool
hidden id = {ignore}

abbrev pub Eos : ℕ → Bool
Eos id = {eos}
'''
    code = "\n".join(constants) + f'''
pub const USE_NFC: bool = {nfc};
pub const CONCEALED: bool = {initial};

#[total]
pub fn conceal(old: bool, id: u32) -> bool
    ensures {{ result ≡ specs.conceal old id }}
{{
    if id == {begin} {{ true }} else if id == {end} {{ false }} else {{ old }}
}}

#[total]
pub fn payload() -> &'static [u8]
    ensures {{ result.now ≡ specs.payload_path }}
{{
    b"{path}\\0"
}}

#[total]
pub fn named(s: &[u8]) -> bool
    ensures {{ result ≡ specs.equal s.now specs.model_name }}
{{
    s == b"{name}"
}}

#[total]
pub fn identify(out: &mut Vec<u8>)
    ensures {{ out.new ≡ out.old ++ specs.model_field }}
{{
    out.extend_from_bytes(b{label});
}}

#[total]
pub fn body(content: &[u8]) -> Vec<u8>
    ensures {{ result ≡ specs.chat_lead ++ content.now }}
{{
    let mut text = b{json.dumps(lead)}.to_vec();
    text.extend_from_bytes(content);
    text
}}

#[total]
pub fn arrange(user: &[u32]) -> Vec<u32>
    ensures {{ result ≡ (specs.before_user ++ user.now) ++ specs.after_user }}
    ensures positive {{ 0 < length result }}
{{
    let mut ids = Vec::new();
    ids.extend_from_copies(&{vector(prefix)});
    ids.extend_from_copies(user);
    ids.extend_from_copies(&{vector(suffix)});
    ids
}}

#[total]
pub fn hidden(id: u32) -> bool
    ensures {{ result ≡ specs.hidden id }}
{{
    {tests}
}}

#[total]
pub fn eos(id: u32) -> bool
    ensures {{ result ≡ specs.Eos id }}
{{
    {match}
}}
'''
    if native:
        payload = (directory / "descriptor.bin").read_bytes()
        if len(payload) != 68 or int.from_bytes(payload[64:], "little") != fields["vocabulary"]:
            raise ValueError("invalid descriptor")
        header = f"constexpr uint32_t window = {fields['context_limit']};\n"
        sizes = profile["shard_bytes"]
        if len(sizes) not in (1, 2) or any(type(n) is not int or n < 24 for n in sizes):
            raise ValueError("invalid shard lengths")
        if sum(sizes) >= 2**63 or (len(sizes) == 1) != (payload[32:64] == bytes(32)):
            raise ValueError("inconsistent shard descriptor")
        dimensions = ", ".join(f"{n}ULL" for n in (sizes + [0])[:2])
        header += "constexpr std::array<size_t, 2> shard_bytes = {" + dimensions + "};\n"
        header += "constexpr Descriptor approved = {" + ", ".join(map(str, payload)) + "};\n"
        (directory / "binding.h").write_text(header)
    (directory / "binding.rt").write_text(code)
    (directory / "Parameters.antt").write_text(spec)


if __name__ == "__main__":
    source, output = map(Path, sys.argv[1:])
    emit(json.loads(source.read_bytes()), (output / "descriptor.bin").is_file(), output)
