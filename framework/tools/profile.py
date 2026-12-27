import base64
import hashlib
import json
import re
import struct
import sys
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from assets import rows, unicode_tables, words

ROLES = ("system", "user", "assistant")
PLAIN = r"(?i:'s|'t|'re|'ve|'m|'ll|'d)|[^\r\n\p{L}\p{N}]?\p{L}+|\p{N}| ?[^\s\p{L}\p{N}]+[\r\n]*|\s*[\r\n]+|\s+(?!\S)|\s+"
MARKED = r"(?i:'s|'t|'re|'ve|'m|'ll|'d)|[^\r\n\p{L}\p{N}]?[\p{L}\p{M}]+|\p{N}| ?[^\s\p{L}\p{M}\p{N}]+[\r\n]*|\s*[\r\n]+|\s+(?!\S)|\s+"
THREES = PLAIN.replace(r"\p{N}|", r"\p{N}{1,3}|")
APART = (r"\p{N}{1,3}", "[一-龥぀-ゟ゠-ヿ]+",
         r"""[!"#$%&'()*+,\-./:;<=>?@\[\\\]^_`{|}~][A-Za-z]+|[^\r\n\p{L}\p{P}\p{S}]?[\p{L}\p{M}]+| ?[\p{P}\p{S}]+[\r\n]*|\s*[\r\n]+|\s+(?!\S)|\s+""".replace(r"\r", "\r").replace(r"\n", "\n"))
RULES = {(PLAIN,): {}, (MARKED,): {"M": 1}, (THREES,): {"N": 5}, APART: {"L": 6, "M": 6, "P": 7, "S": 7, "N": 9, "Z": 12, "C": 12}}
FORM = 23
NEVER = 0xffffffff
TOOLS = {"qwen3": ("a55ee1b1660128b7098723e0abcd92caa0788061051c62d51cbe87d9cf1974d8", [151644, 77091, 198, 151667, 271, 151668, 271])}
SIGNS = (b"<|im_start|>", b"<|im_end|>", b"<tool_call>", b"</tool_call>", b"<tool_response>", b"</tool_response>", b"<think>", b"</think>")
SILENT = {"before": [], "lead": "", "after": [], "next": []}


def load(path):
    run = json.loads(path.read_bytes())
    base = path.resolve().parent
    models = Path(__file__).resolve().parents[2] / "models"
    assets = base / Path(run["assets"]).expanduser()
    said = json.loads((models / (run["model"] + ".json")).read_bytes())
    size = said if "family" in said else None
    family = json.loads((models / "families" / (size["family"] + ".json")).read_bytes()) if size else said
    if "vocab_size" not in family:
        raise ValueError(f"models/{run['model']}.json has an older form: remove it and derive it again")
    data = (assets / "config.json").read_bytes()
    name = named(run, size, hashlib.sha256(data).hexdigest())
    files = {}
    for file, digest in family["inputs"].items():
        read = (assets / file).read_bytes()
        if hashlib.sha256(read).hexdigest() != digest:
            raise ValueError(f"{file} in {assets} is not the one that this profile rests on, so the model may have another tokenizer or template: it needs a profile of its own, see derive")
        files[file] = json.loads(read) if file.endswith(".json") else read
    if "chat_template.jinja" not in files and (assets / "chat_template.jinja").exists():
        raise ValueError(f"{assets} has a chat_template.jinja that this profile does not know, so the model may have another template: it needs a profile of its own, see derive")
    fits(run, family, json.loads(data))
    return run, base, {**family, "model": name}, files


def named(run, size, digest):
    if size is None:
        name = run.get("name")
        if not isinstance(name, str) or not re.fullmatch(r'[!#-\[\]-~]+', name):
            raise ValueError(f"{run['model']} fits every size of its family: say in \"name\" what this model is called, without spaces, quotes or backslashes")
        return name
    if "name" in run:
        raise ValueError(f"models/{run['model']}.json says the name already, {size['model']}: leave \"name\" out, or put families/{size['family']} in \"model\"")
    if digest != size["config_sha256"]:
        raise ValueError(f"config.json is not the one of {size['model']}: let \"model\" name the file of this model in models, or say \"families/{size['family']}\" there and in \"name\" what it is called")
    return size["model"]


def fits(run, family, config):
    text = config.get("text_config", config)
    if text["vocab_size"] != family["vocab_size"]:
        raise ValueError(f"the model has a vocabulary of {text['vocab_size']} tokens and this profile is for one of {family['vocab_size']}")
    longest = text.get("max_position_embeddings")
    if longest is not None and run.get("context", 0) > longest:
        raise ValueError(f"the context is {run['context']} tokens and the model takes at most {longest}")


def numbered(ranks):
    if sorted(ranks.values()) != list(range(len(ranks))) or b"" in ranks:
        raise ValueError("ordinary token range")
    return sorted(ranks, key=ranks.get)


def reachable(ranks, token):
    parts = [bytes([b]) for b in token]
    while len(parts) > 1:
        rank, i = min((ranks.get(pair, NEVER), i) for i, pair in enumerate(zip(parts, parts[1:])))
        if rank == NEVER:
            return False
        parts[i:i + 2] = [parts[i] + parts[i + 1]]
    return True


def merging(ids, ranks, whole):
    merges = rows((ids[a], ids[b], rank, ids[a + b]) for (a, b), rank in ranks.items())
    exceptions = {x: i for x, i in ids.items() if whole and not reachable(ranks, x)}
    nodes = {b"": 0}
    for x in sorted(exceptions):
        for end in range(1, len(x) + 1):
            nodes.setdefault(x[:end], len(nodes))
    return merges, rows((nodes[x[:-1]], ids[x[-1:]], node, exceptions.get(x, NEVER)) for x, node in nodes.items() if node)


def tiktoken(files):
    kind = files["tokenizer_config.json"]["tokenizer_class"]
    if kind != "Qwen4Tokenizer":
        raise ValueError(f"tiktoken.model states no splitting rule, and library/engine/tokens does not know the one of {kind}")
    ids = {}
    for line in files["tiktoken.model"].splitlines():
        encoded, rank = line.split()
        token = base64.b64decode(encoded, validate=True)
        if token in ids:
            raise ValueError("duplicate token")
        ids[token] = int(rank)
    ranks = {(x[:i], x[i:]): rank for x, rank in ids.items() for i in range(1, len(x)) if x[:i] in ids and x[i:] in ids}
    added = files["tokenizer_config.json"]["added_tokens_decoder"]
    return numbered(ids), *merging(ids, ranks, True), sorted((int(i), t) for i, t in added.items()), False, RULES[MARKED,]


def byte_level(files):
    config = files["tokenizer.json"]
    model = config["model"]
    normalizer, rule = config.get("normalizer"), config.get("pre_tokenizer")
    steps = [{k: v for k, v in step.items() if k != "trim_offsets"} for step in (rule or {}).get("pretokenizers", [])]
    regexes = tuple(step.get("pattern", {}).get("Regex") for step in steps[:-1])
    if normalizer == {"type": "Sequence", "normalizers": []}:
        normalizer = None
    if normalizer not in (None, {"type": "NFC"}):
        raise ValueError(f"library/engine/tokens does not know this normalizer: {json.dumps(normalizer)}")
    if regexes not in RULES or steps != [*(dict(type="Split", pattern={"Regex": regex}, behavior="Isolated", invert=False) for regex in regexes),
                                          dict(type="ByteLevel", add_prefix_space=False, use_regex=False)]:
        raise ValueError(f"library/engine/tokens does not know this splitting rule: {json.dumps(rule)}")
    odd = {k: v for k, v in model.items() if k not in ("type", "vocab", "merges", "ignore_merges") and v}
    if model.get("type") != "BPE" or odd:
        raise ValueError(f"library/engine/tokens does not know this kind of merging: {model.get('type')} {odd}")
    printable = [*range(33, 127), *range(161, 173), *range(174, 256)]
    other = sorted(set(range(256)) - set(printable))
    reverse = {chr(b): b for b in printable}
    reverse.update({chr(256 + i): b for i, b in enumerate(other)})
    whole = {x["id"]: x["content"] for x in config["added_tokens"]}
    ids = {word.encode() if whole.get(i) == word else bytes(reverse[c] for c in word): i for word, i in model["vocab"].items()}
    pairs = [line.split(" ") if isinstance(line, str) else line for line in model["merges"]]
    ranks = {tuple(bytes(reverse[c] for c in part) for part in pair): rank for rank, pair in enumerate(pairs)}
    if len(ranks) != len(pairs):
        raise ValueError("duplicate merge")
    return (numbered(ids), *merging(ids, ranks, model.get("ignore_merges")), [(x["id"], x) for x in config["added_tokens"]],
            normalizer is not None, RULES[regexes])


def concealed(template, channels):
    closed = False
    begin, end = channels
    turns = [template["roles"][r] for r in ROLES if r in template["roles"]]
    for token in [*template["open"], *(n for t in turns for n in t["before"] + t["after"]), *template["close"]]:
        closed = token == begin or (closed and token != end)
    return closed


def stated(profile, sizes, channels, skip, eos):
    template = profile["template"]
    if not set(template["roles"]) <= set(ROLES):
        raise ValueError("unknown role")
    reasoning = template.get("reasoning", {"end": "", "strip": ""})
    trimmed = [chr(cp).encode() for cp in range(0x110000) if template.get("trim") and chr(cp).isspace()]
    lists = [[*sizes, *channels, concealed(template, channels), FORM], template["open"], template["close"], reasoning["end"].encode(), reasoning["strip"].encode(),
             [n for span in skip for n in span], eos, profile["model"].encode()]
    for role in ROLES:
        said = template["roles"].get(role, SILENT)
        lists += [[role in template["first"], *(r in said["next"] for r in ROLES)], said["before"], said["lead"].encode(), said["after"]]
    lists += [template.get("open_without_system", template["open"]), [n for text in trimmed for n in (len(text), *text)]]
    return words([n for part in lists for n in (len(part), *part)])


def build(run, profile, files):
    vocab = profile["vocab_size"]
    eos = files["generation_config.json"]["eos_token_id"]
    eos = [eos] if isinstance(eos, int) else eos
    tokens, merges, trie, added, nfc, changed = (byte_level if "tokenizer.json" in files else tiktoken)(files)
    ordinary = len(tokens)
    symbols = {x[0]: i for i, x in enumerate(tokens) if len(x) == 1}
    initial = words([symbols[b] for b in range(256)])
    skip = []
    for i, token in added:
        if i < ordinary and tokens[i] != token["content"].encode() or i > len(tokens) or not token["content"]:
            raise ValueError("added token range")
        if i == len(tokens):
            tokens.append(token["content"].encode())
        if token["special"]:
            if not skip or skip[-1][1] != i:
                skip.append([i, i])
            skip[-1][1] += 1
    if {i for i, _ in added} & {*symbols.values(), *(row[3] for row in struct.iter_unpack("<4I", merges + trie))}:
        raise ValueError("a marker can be reached from ordinary text")
    template = profile["template"]
    fixed = [*template["open"], *template.get("open_without_system", []), *template["close"]]
    for role in template["roles"].values():
        fixed += role["before"] + role["after"]
    if not template["close"] or not eos or len(tokens) > vocab:
        raise ValueError("incomplete profile")
    if any(type(i) is not int or not 0 <= i < len(tokens) for i in fixed + eos):
        raise ValueError("unknown token")
    ends, raw = [0], bytearray()
    for token in tokens:
        raw.extend(token)
        ends.append(len(raw))
    classes, expanded, decomposition, composition = unicode_tables()
    for cp in range(0x110000 if changed else 0):
        group = changed.get(unicodedata.category(chr(cp))[0], classes[cp * 2])
        apart = 6 <= group and (0x4E00 <= cp <= 0x9FA5 or 0x3040 <= cp <= 0x30FF)
        classes[cp * 2] = 8 if 6 <= group and classes[cp * 2] == 3 else {6: 10, 7: 11}.get(group, group) if apart else group
    if not set(classes[::2]) <= {0, 1, 2, 3, *range(5, 13)}:
        raise ValueError("library/engine/tokens does not know this class of characters")
    pieces = [initial, classes, expanded, decomposition, composition, merges + trie, words(ends), raw]
    offsets = [4 * (1 + len(pieces))]
    for piece in pieces:
        offsets.append(offsets[-1] + len(piece))
    if offsets[:6] != [36, 1060, 2229284, 2375368, 2587080, 2780872]:
        raise ValueError("unexpected Unicode layout")
    sizes = [len(tokens) if profile.get("literal_markers") else ordinary, len(tokens), vocab, offsets[5] + len(merges), *offsets[6:9], nfc]
    channels = [tokens.index(t) if t in tokens else vocab for t in (b"<think>", b"</think>")]
    if concealed(template, channels) and any(begin <= t < end for t in channels for begin, end in skip):
        raise ValueError("the template opens the model's thoughts, and its tokenizer marks <think> or </think> as special: those are left out of the text, so nobody could be shown where the thoughts end")
    facts = stated(profile, sizes, channels, skip, eos)
    return facts, words(offsets) + b"".join(pieces), forms(profile, files, tokens[sizes[0]:])


def forms(profile, files, marked):
    form = profile.get("tools")
    if form is None:
        return {} if set(SIGNS) <= set(marked) else {"tools": "none"}
    if form not in compared(profile, files):
        raise ValueError(f"the model's chat template, or the way the profile ends a prompt, is not the one that tools {form} was compared with")
    return {"tools": form}


def compared(profile, files):
    template = files["tokenizer_config.json"].get("chat_template")
    digest = hashlib.sha256(template.encode()).hexdigest() if isinstance(template, str) else None
    return [form for form, known in TOOLS.items() if known == (digest, profile["template"]["close"])]


def settings(part, assets):
    config = part.get("config", {})
    text = config if isinstance(config, str) else json.dumps(config)
    return text.replace("{root}", str(Path(__file__).resolve().parents[2])).replace("{assets}", str(assets))


def main(path, out=None):
    run, base, profile, files = load(path)
    facts, tokens, written = build(run, profile, files)
    if out is None:
        return print(json.dumps({"table_sha256": hashlib.sha256(tokens).hexdigest(), **{"tools": form for form in compared(profile, files)[:1]}}))
    if hashlib.sha256(tokens).hexdigest() != profile["table_sha256"]:
        raise ValueError("table digest mismatch")
    assets = (base / Path(run["assets"]).expanduser()).resolve()
    parts = run["callable"] if isinstance(run["callable"], list) else [run["callable"]]
    lines = [line for part in parts for line in (str((base / Path(part["library"]).expanduser()).resolve()), settings(part, assets),
                                                 "trusted" if part.get("trusted", True) else "untrusted")]
    outputs = {"tokens.bin": tokens, "callable.conf": "\n".join(lines).encode(), "model.bin": facts,
               "forms.json": json.dumps(written).encode()}
    outputs["whole.json"] = json.dumps({name: hashlib.sha256(data).hexdigest() for name, data in outputs.items() if name != "callable.conf"}).encode()
    for name, data in outputs.items():
        with (out / name).open("xb") as f:
            f.write(data)


if __name__ == "__main__":
    try:
        main(*map(Path, sys.argv[1:]))
    except ValueError as why:
        raise SystemExit(str(why))
