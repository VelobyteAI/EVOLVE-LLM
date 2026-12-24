import re
import sys
from pathlib import Path

made, root = Path(sys.argv[1]), Path(sys.argv[2])
hand = (root / "framework/first/admits/handed/specs/Lib.antt").read_text()
shape = (root / "library/engine/numbered_shape/specs/Lib.antt").read_text()
asked = re.sub(r"\s+", " ", (root / "framework/first/handed").read_text()).split("(params")[0]
short = re.findall(r"\((\w+) Nat\)", asked)
words = [re.sub("[^a-z0-9]+", "_", name) for name in (made / "names").read_text().split()]
assert len(short) == len(words) == 18
in_range = hand[hand.index("pub record In_range"):hand.index("pub record Uses")]
uses = hand[hand.index("pub record Uses"):hand.index("pub uses_it")]
fields = re.findall(r"^  pub (\w+) :", in_range, re.M)
ranges = [line for line in hand.splitlines() if re.match(r"from Rattle\.(enough_ahead|evenly_cut|fixed_count|ranked|running_ahead|second_chance|self_suffix|worthwhile)\.", line)]
imports, body = shape.split("\n\n", 1)
long = dict(zip(short, words))
known = set(re.findall(r"^from (\S+) use", imports, re.M))
more = ["from Rattle.admits.types use opened-Numbers as Made", "from Rattle.admits.specs.Opened use opened", "from Rattle.admits.specs.Opened use In_range as Made_range",
        "from Rattle.conversing.types use Menu", "from Rattle.ordinary.types use plain-Book as Book", "from Rattle.serving.specs use Dialect",
        "from Rattle.hosting.specs use hosting, model_name, wire_cover", "from Rattle.conversing.specs use chat_reader",
        "from Rattle.shortest_prefill.specs use shortest_prefill", "from Rattle.least_recent.specs use least_recent"]
imports = imports.replace("Prim.Native.Nat use ℕ", "Prim.Native.Nat use ℕ, ◌≤◌").replace("use ◌≡◌, refl", "use ◌≡◌, refl, ◌∙◌")
text = "mod Strong where\n" + "\n".join([imports, *ranges, *more]) + "\n\n"
text += "pub record Numbers : Type 0 where\n" + "".join(f"  pub {name} : ℕ\n" for name in short) + "\n"
text += body.rstrip() + "\n\n" + in_range + uses
text += "abbrev pub hand : Made → Numbers\nhand n = record { " + "; ".join(f"{name} = n.{long[name]}" for name in short) + " }\n\n"
text += "pub ranges_there : (n : Made) → Made_range n → In_range (hand n)\nranges_there n r = record { " + "; ".join(f"{name} = r.{long[name]}" for name in fields) + " }\n\n"
text += "pub ranges_back : (n : Made) → In_range (hand n) → Made_range n\nranges_back n r = record { " + "; ".join(f"{long[name]} = r.{name}" for name in fields) + " }\n\n"
arguments = " ".join(f"n.{long[name]}" for name in short)
front = "(hosting dialect (chat_reader dialect book menu) (wire_cover (model_name dialect)))"
text += f"""pub as_strong : (dialect : Dialect) (ground : Ground) (book : Book) (menu : Menu) (n : Made) (engine : Component (Either Client Handle)) → engine ≡ opened dialect ground book menu n → Uses (hand n) engine
as_strong dialect ground book menu n engine is = record {{ front = {front}; ground = ground; order = shortest_prefill; worth = least_recent;
    is_it = is ∙ engine_with_is {front} ground shortest_prefill least_recent {arguments} }}
"""
(made / "admits/specs/Strong.antt").write_text(text)
