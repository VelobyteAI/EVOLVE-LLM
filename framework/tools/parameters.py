import json
import re
import sys
from pathlib import Path


ROLES = {"system": "System", "user": "User", "assistant": "Assistant"}
NOTHING = {"before": [], "lead": "", "after": [], "next": []}


def vector(xs):
    return "[ " + ", ".join(map(str, xs)) + " ]" if xs else "[]"


def text(s):
    if not re.fullmatch(r"[ -~\n]*", s):
        raise ValueError("template text")
    return json.dumps(s)


def clauses(name, value):
    return "\n".join(f"{name} Role.{ROLES[r]} = {value(r)}" for r in ROLES)


def arms(value):
    return "\n".join(f"        Role::{ROLES[r]} => {value(r)}," for r in ROLES)


def emit(profile, payload, directory):
    name = profile["model"]
    if not re.fullmatch(r"[A-Za-z0-9._-]+/[A-Za-z0-9._-]+", name):
        raise ValueError("invalid model name")
    template = profile["template"]
    roles = {r: template["roles"].get(r, NOTHING) for r in ROLES}
    if not set(template["roles"]) <= set(ROLES):
        raise ValueError("unknown role")
    if any(r not in template["roles"] for r in template["first"] + [n for x in roles.values() for n in x["next"]]):
        raise ValueError("role without a template")
    reasoning = template.get("reasoning", {"end": "", "strip": ""})
    path = "callable.conf"
    begin, end = profile["channels"]
    fields = dict(context_limit=profile["context"], output_limit=profile["max_tokens"],
                  default_tokens=profile["default_tokens"], vocabulary=profile["vocab"], marker_start=profile["ordinary"],
                  token_count=profile["count"], trie_at=profile["trie"],
                  index_at=profile["index"], data_at=profile["data"],
                  table_size=profile["size"], scan_limit=profile["scan"],
                  merge_count=(profile["trie"] - 2780872) // 16,
                  edge_count=(profile["index"] - profile["trie"]) // 16,
                  capacity=profile["capacity"], connections=profile["connections"],
                  request_limit=profile["request"],
                  payload_size=len(payload))
    opening, closing = template["open"], template["close"]
    fixed = opening + [n for x in roles.values() for n in x["before"] + x["after"]] + closing
    ends, skip = profile["eos"], profile["skip"]
    for n in [begin, end, *fields.values(), *fixed, *ends, *(n for bounds in skip for n in bounds)]:
        if type(n) is not int or not 0 <= n < 2**32 - 1:
            raise ValueError("invalid model parameter")
    if not (1 <= fields["default_tokens"] <= fields["output_limit"] < fields["context_limit"] and
            16 <= fields["output_limit"] <= 2**24):
        raise ValueError("unsupported generation limits")
    if not 1 <= fields["capacity"] <= fields["connections"] <= 4096:
        raise ValueError("unsupported admission limits")
    if not 1 <= fields["request_limit"] <= 2**30:
        raise ValueError("unsupported request size")
    if not (fields["marker_start"] <= begin < end < fields["token_count"]):
        raise ValueError("invalid channel markers")
    closed = False
    for token in fixed:
        closed = token == begin or (closed and token != end)
    initial = json.dumps(closed)
    if not closing or not skip or not ends:
        raise ValueError("missing chat contract")
    if not (256 <= fields["marker_start"] < fields["token_count"] <= fields["vocabulary"]):
        raise ValueError("invalid vocabulary layout")
    if any(x >= fields["vocabulary"] for x in fixed + ends):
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
    follows = "\n".join(f"follows Role.{ROLES[a]} Role.{ROLES[b]} = {json.dumps(b in roles[a]['next'])}"
                        for a in ROLES for b in ROLES)
    spec = f'''from Prim.Native.Nat use ℕ, ◌<◌
from native.Bool use eqb, ltb, leb
from std.Bool use Bool, true, false, cond, ◌||◌, ◌&&◌
from std.List use List, [], ◌∷◌
from text.TextBytes use bytes
from Rattle.offline.types use json-Role as Role

{integers}
pub positive : 0 < capacity
positive = omega

abbrev pub model_name : List ℕ
model_name = bytes "{name}"

abbrev pub model_field : List ℕ
model_field = bytes {label}

abbrev pub payload_path : List ℕ
payload_path = {vector(list(path.encode()) + [0])}

abbrev pub opening : List ℕ
opening = {vector(opening)}

abbrev pub closing : List ℕ
closing = {vector(closing)}

abbrev pub before : Role → List ℕ
{clauses("before", lambda r: vector(roles[r]["before"]))}

abbrev pub lead : Role → List ℕ
{clauses("lead", lambda r: "bytes " + text(roles[r]["lead"]))}

abbrev pub after : Role → List ℕ
{clauses("after", lambda r: vector(roles[r]["after"]))}

abbrev pub first : Role → Bool
{clauses("first", lambda r: json.dumps(r in template["first"]))}

abbrev pub follows : Role → Role → Bool
{follows}

abbrev pub reasoning_end : List ℕ
reasoning_end = bytes {text(reasoning["end"])}

abbrev pub stripped : ℕ → Bool
stripped b = {" || ".join(f"eqb b {n}" for n in reasoning["strip"].encode()) or "false"}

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
    code = "use crate::json::Role;\n\n" + "\n".join(constants) + f'''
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
pub fn announce(role: &Role, content: &[u8]) -> Vec<u8>
    ensures {{ result ≡ specs.lead role.now ++ content.now }}
{{
    let lead: &[u8] = match role {{
{arms(lambda r: "b" + text(roles[r]["lead"]))}
    }};
    let mut text = lead.to_vec();
    text.extend_from_bytes(content);
    text
}}

#[total]
pub fn wrap(role: &Role, inner: &[u32]) -> Vec<u32>
    ensures {{ result ≡ (specs.before role.now ++ inner.now) ++ specs.after role.now }}
{{
    let (before, after): (&[u32], &[u32]) = match role {{
{arms(lambda r: f"(&{vector(roles[r]['before'])}, &{vector(roles[r]['after'])})")}
    }};
    let mut ids = Vec::new();
    ids.extend_from_copies(before);
    ids.extend_from_copies(inner);
    ids.extend_from_copies(after);
    ids
}}

#[total]
pub fn arrange(turns: &[u32]) -> Vec<u32>
    ensures {{ result ≡ (specs.opening ++ turns.now) ++ specs.closing }}
    ensures positive {{ 0 < length result }}
{{
    let mut ids = Vec::new();
    ids.extend_from_copies(&{vector(opening)});
    ids.extend_from_copies(turns);
    ids.extend_from_copies(&{vector(closing)});
    ids
}}

#[total]
pub fn first(role: &Role) -> bool
    ensures {{ result ≡ specs.first role.now }}
{{
    match role {{
{arms(lambda r: json.dumps(r in template["first"]))}
    }}
}}

#[total]
pub fn follows(last: &Role, next: &Role) -> bool
    ensures {{ result ≡ specs.follows last.now next.now }}
{{
    match last {{
{arms(lambda a: "match next { " + ", ".join(f"Role::{ROLES[b]} => {json.dumps(b in roles[a]['next'])}" for b in ROLES) + " }")}
    }}
}}

#[total]
pub fn reasoning_end() -> &'static [u8]
    ensures {{ result.now ≡ specs.reasoning_end }}
{{
    b{text(reasoning["end"])}
}}

#[total]
pub fn stripped(b: u8) -> bool
    ensures {{ result ≡ specs.stripped b }}
{{
    {" || ".join(f"b == {n}" for n in reasoning["strip"].encode()) or "false"}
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
    (directory / "binding.rt").write_text(code)
    (directory / "Parameters.antt").write_text(spec)


if __name__ == "__main__":
    output = Path(sys.argv[1])
    emit(json.loads((output / "profile.json").read_bytes()), (output / "callable.conf").read_bytes(), output)
