import inspect

from patterns import INSTEAD, held, readable
from vllm.v1.structured_output.backend_xgrammar import STRING_SUPPORTED_FORMATS
from xgrammar import structural_tag

NOTES = {"title", "description", "default", "examples", "deprecated", "readOnly", "writeOnly", "$comment", "discriminator", "$schema", "nullable", "example"}
NUMBERS = {"minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum"}
SHAPES = {
    "string": ({"minLength", "maxLength"}, {"pattern"}, {"format"}),
    "integer": (NUMBERS,),
    "number": (NUMBERS,),
    "boolean": (set(),),
    "null": (set(),),
    "array": ({"items", "prefixItems", "minItems", "maxItems", "unevaluatedItems"},),
    "object": ({"properties", "required", "additionalProperties", "unevaluatedProperties", "minProperties", "maxProperties"}, {"patternProperties"}, {"propertyNames", "additionalProperties"}),
}
ALONE = ("$ref", "anyOf", "oneOf", "allOf")
TABLES = ("$defs", "definitions")
IMPLIED = {("object",): {"properties", "required", "additionalProperties"}, ("array",): {"items"}}
STEPS = 20_000
UNREADABLE = "JSON that can be read, because a pattern asks for a quote, a backslash or a control character"
COUNTS = {"minLength", "maxLength", "minItems", "maxItems", "minProperties", "maxProperties"}
BINDING = set().union(*(shape for shapes in SHAPES.values() for shape in shapes), ALONE, TABLES, ("type", "enum", "const"))
KNOWN = BINDING | NOTES | {"$id", "$anchor", "$dynamicRef", "$dynamicAnchor", "$recursiveRef", "$recursiveAnchor", "$vocabulary", "id", "not", "if", "then", "else", "multipleOf", "uniqueItems", "contains", "minContains", "maxContains", "additionalItems",
                           "dependentRequired", "dependentSchemas", "dependencies", "contentEncoding", "contentMediaType", "contentSchema"}
LISTS = ("anyOf", "oneOf", "allOf", "prefixItems")
ONES = ("items", "additionalProperties")
FIELDS = {kind.model_fields["type"].default: set(kind.model_fields) for _, kind in inspect.getmembers(structural_tag, inspect.isclass) if "type" in getattr(kind, "model_fields", {})}


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def fits(value, kinds):
    kind = "null" if value is None else "boolean" if isinstance(value, bool) else "string" if isinstance(value, str) else "array" if isinstance(value, list) else "object" if isinstance(value, dict) else "number"
    return kind in kinds or isinstance(value, int) and not isinstance(value, bool) and "integer" in kinds


def frozen(value):
    if isinstance(value, dict):
        return "object", frozenset((name, frozen(part)) for name, part in value.items())
    return ("array", *map(frozen, value)) if isinstance(value, list) else value


def names(keys):
    return " and ".join(sorted(keys & KNOWN) + ["an unknown keyword"] * bool(keys - KNOWN))


class Steps:
    def __init__(self):
        self.left = STEPS

    def take(self, count=1):
        self.left -= count
        if self.left < 0:
            raise ValueError("too many steps")


class Facts:
    def __init__(self, schema):
        values = schema["enum"] if isinstance(schema.get("enum"), list) else [schema["const"]] if "const" in schema else []
        kinds = schema.get("type", [])
        kinds = [kinds] if isinstance(kinds, str) else kinds if isinstance(kinds, list) else []
        self.said = {kind for kind in kinds if isinstance(kind, str)}
        self.kinds = self.said or {next(kind for kind in SHAPES if fits(value, {kind})) for value in values}
        self.values = values
        self.apart = frozenset(map(frozen, values))
        parts, wanted = schema.get("properties"), schema.get("required")
        self.needs = {name: parts[name] for name in wanted if isinstance(name, str) and name in parts} if isinstance(parts, dict) and isinstance(wanted, list) else {}


class Reading:
    def __init__(self, schema, steps):
        self.root, self.loose, self.step, self.pairs, self.known, self.ends = schema, {}, steps.take, {}, {}, {}
        self.read(schema, True)

    def miss(self, what):
        self.loose[what] = True

    def facts(self, schema):
        if id(schema) not in self.known:
            self.known[id(schema)] = Facts(schema)
        return self.known[id(schema)]

    def read(self, schema, root=False):
        self.step()
        if schema is True:
            return
        if not isinstance(schema, dict):
            return self.miss("a schema that is no object")
        for name in (*TABLES, "properties", "patternProperties"):
            for part in self.table(schema, name).values():
                self.read(part)
        for name in LISTS:
            for part in schema.get(name, []) if isinstance(schema.get(name), list) else ():
                self.read(part)
        for name in ONES:
            schema.get(name, False) is False or self.read(schema[name])
        keys = {key for key in schema if not key.startswith("x-")} - NOTES - set((*TABLES, "$id") if root else ())
        beside = keys & INSTEAD
        if beside:
            allowed = {*beside, "type"} if len(beside) == 1 and (beside < {"enum", "const"} or self.agrees(schema)) else beside if len(beside) == 1 else set()
            keys <= allowed or self.miss(f"{names(keys)} together")
            for name in beside:
                self.joined(name, schema)
        elif keys:
            self.typed(schema, keys)

    def table(self, schema, name):
        table = schema.get(name, {})
        return table if isinstance(table, dict) else {}

    def target(self, name):
        if not isinstance(name, str):
            return None
        if name not in self.ends:
            self.ends[name] = self.follow(name)
        return self.ends[name]

    def follow(self, name):
        first, *words = name.split("/")
        if first != "#" or set("~%") & set(name):
            return None
        at, words = self.root, iter(words)
        for word in words:
            if not isinstance(at, dict):
                return None
            if word in ONES:
                at = at.get(word)
            elif word in (*TABLES, "properties", "patternProperties"):
                at = self.table(at, word).get(next(words, None))
            else:
                return None
        return at

    def plain(self, schema):
        passed = set()
        while isinstance(schema, dict) and ("$ref" in schema or "allOf" in schema):
            self.step()
            if id(schema) in passed:
                return None
            passed.add(id(schema))
            schema = self.target(schema["$ref"]) if "$ref" in schema else schema["allOf"][0] if isinstance(schema["allOf"], list) and schema["allOf"] else None
        return schema

    def agrees(self, schema):
        wide = self.facts(schema).said
        parts = [part for name in LISTS[:3] if isinstance(schema.get(name), list) for part in schema[name]] + [{name: schema[name]} for name in ("$ref",) if name in schema]
        ends = [self.plain(part) for part in parts]
        kinds = [self.facts(end).kinds if isinstance(end, dict) else set() for end in ends]
        return bool(kinds) and all(own and all(kind in wide or kind == "integer" and "number" in wide for kind in own) for own in kinds)

    def apart(self, one, other):
        pair = id(one), id(other)
        if pair not in self.pairs:
            self.pairs[pair] = False
            self.pairs[pair] = self.differ(self.plain(one), self.plain(other))
        return self.pairs[pair]

    def differ(self, one, other):
        self.step()
        if not isinstance(one, dict) or not isinstance(other, dict):
            return False
        one, other = self.facts(one), self.facts(other)
        if one.values and other.values:
            self.step(min(len(one.apart), len(other.apart)))
            return one.apart.isdisjoint(other.apart)
        if one.kinds and other.kinds and not (one.kinds & other.kinds or any("integer" in a and "number" in b for a, b in ((one.kinds, other.kinds), (other.kinds, one.kinds)))):
            return True
        few, many = sorted((one.needs, other.needs), key=len)
        self.step(len(few))
        return one.kinds == other.kinds == {"object"} and any(name in many and self.apart(part, many[name]) for name, part in few.items())

    def joined(self, name, schema):
        value = schema[name]
        if name == "$ref":
            self.plain({"$ref": value}) is not None or self.miss("$ref to something else than a schema in this one, or to itself")
        elif name in ("enum", "const"):
            facts = self.facts(schema)
            facts.values and ("type" not in schema or all(fits(one, facts.kinds) for one in facts.values)) or self.miss(f"{name} with nothing in it, or with a value of another type")
        elif not isinstance(value, list) or not value:
            self.miss(f"{name} without a schema in it")
        elif name == "allOf" and len(value) > 1:
            self.miss("allOf with several schemas")
        elif name == "oneOf" and not all(self.apart(one, other) for at, one in enumerate(value) for other in value[:at]):
            self.miss("oneOf with schemas that one value could fit at once")

    def typed(self, schema, keys):
        kinds = schema.get("type")
        kinds = [kinds] if isinstance(kinds, str) else kinds
        if kinds is None:
            kinds = next((kind for kind, own in IMPLIED.items() if keys <= own and keys & {"properties", "items"}), None)
            if kinds is None:
                return self.miss(f"{names(keys)} without a type")
        if not isinstance(kinds, (list, tuple)) or not kinds or any(not isinstance(kind, str) or kind not in SHAPES for kind in kinds):
            return self.miss("type with something that is no type")
        keys, used = keys - {"type"}, set()
        for kind in kinds:
            own = keys & set().union(*SHAPES[kind])
            used |= own
            any(own <= shape for shape in SHAPES[kind]) or self.miss(f"{names(own)} together")
        if "propertyNames" in keys and schema.get("additionalProperties") is False:
            self.miss("additionalProperties and propertyNames together")
        for key in sorted(keys - used):
            self.miss(names({key}))
        for key in sorted(keys & used):
            value = schema[key]
            right = isinstance(value, int) and number(value) and value >= 0 if key in COUNTS else number(value) if key in NUMBERS else held(value) if key == "pattern" else value in STRING_SUPPORTED_FORMATS if key == "format" and isinstance(value, str) else (
                value is False if key in ("unevaluatedItems", "unevaluatedProperties") else isinstance(value, list) and value if key == "prefixItems" else isinstance(value, list) and all(isinstance(name, str) and name in self.table(schema, "properties") for name in value) if key == "required" else
                isinstance(value, dict) and len(value) == 1 and all(map(held, value)) if key == "patternProperties" else isinstance(value, dict) and set(value) - NOTES <= {"type", "pattern"} and value.get("type", "string") == "string" and held(value.get("pattern", "")) if key == "propertyNames" else
                isinstance(value, dict) if key == "properties" else key != "format")
            right or self.miss(f"{key} as it is written here")
            asked = [value] if key == "pattern" else value if key == "patternProperties" else [value.get("pattern", "")] if key == "propertyNames" else []
            right and not all(map(readable, asked)) and self.miss(UNREADABLE)


def schemas(part):
    if isinstance(part, (list, tuple)):
        for inner in part:
            yield from schemas(inner)
    elif isinstance(part, dict):
        for name, value in part.items():
            if name in ("json_schema", "schema"):
                yield value
            else:
                yield from schemas(value)


def fields(part):
    if isinstance(part, (list, tuple)):
        return any(map(fields, part))
    if not isinstance(part, dict):
        return False
    return part.get("type") not in FIELDS or bool(set(part) - FIELDS[part["type"]]) or any(fields(value) for name, value in part.items() if name != "json_schema")


def parts(part, kind):
    if isinstance(part, (list, tuple)):
        for inner in part:
            yield from parts(inner, kind)
    elif isinstance(part, dict):
        if part.get("type") == kind:
            yield part
        for name, value in part.items():
            if name not in ("json_schema", "schema"):
                yield from parts(value, kind)


def styled(tag):
    return any(part.get("style", "json") != "json" for part in parts(tag, "json_schema")) or any(parts(tag, "qwen_xml_parameter"))


def loose(schema, steps=None):
    try:
        return list(Reading(schema, steps or Steps()).loose)
    except Exception:
        return ["something in it that could not be judged"]


def read_tag(tag):
    steps = Steps()
    found = list(dict.fromkeys(what for schema in schemas(tag) for what in loose(schema, steps)))
    odd = set(tag) != {"type", "format"} or fields(tag["format"]) if "structures" not in tag else set(tag) != {"type", "structures", "triggers"} or any(set(part) != {"begin", "schema", "end"} for part in tag["structures"])
    return found + ["an unknown field of a structural tag"] * odd + ["a schema in another style than JSON"] * styled(tag) + ["a regex as it is written here"] * any(not held(part.get("pattern")) for part in parts(tag, "regex"))


def loose_tag(tag):
    try:
        return read_tag(tag)
    except Exception:
        return ["something in it that could not be judged"]


def page():
    lines = ["| `type` | What holds a reply |", "| --- | --- |"]
    for kind, shapes in SHAPES.items():
        lines.append(f"| `{kind}` | {'; or '.join(', '.join(f'`{key}`' for key in sorted(shape)) for shape in shapes) or 'the type itself'} |")
    return "\n".join(lines)
