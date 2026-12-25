import inspect

from vllm.v1.structured_output.backend_xgrammar import STRING_SUPPORTED_FORMATS
from xgrammar import structural_tag

NOTES = {"title", "description", "default", "examples", "deprecated", "readOnly", "writeOnly", "$comment", "discriminator", "$schema"}
NUMBERS = {"minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum"}
SHAPES = {
    "string": ({"minLength", "maxLength"}, {"pattern"}, {"format"}),
    "integer": (NUMBERS,),
    "number": (NUMBERS,),
    "boolean": (set(),),
    "null": (set(),),
    "array": ({"items", "prefixItems", "minItems", "maxItems", "unevaluatedItems"},),
    "object": ({"properties", "required", "additionalProperties", "unevaluatedProperties"}, {"additionalProperties", "minProperties", "maxProperties"}, {"properties", "minProperties", "maxProperties"}, {"patternProperties"}, {"propertyNames"}),
}
ALONE = ("$ref", "anyOf", "oneOf", "allOf")
TABLES = ("$defs", "definitions")
COUNTS = {"minLength", "maxLength", "minItems", "maxItems", "minProperties", "maxProperties"}
BINDING = set().union(*(shape for shapes in SHAPES.values() for shape in shapes), ALONE, TABLES, ("type", "enum", "const"))
KNOWN = BINDING | NOTES | {"$id", "$anchor", "$dynamicRef", "$dynamicAnchor", "$recursiveRef", "$recursiveAnchor", "$vocabulary", "id", "not", "if", "then", "else", "multipleOf", "uniqueItems", "contains", "minContains", "maxContains", "additionalItems",
                           "dependentRequired", "dependentSchemas", "dependencies", "contentEncoding", "contentMediaType", "contentSchema", "nullable"}
ESCAPES = set("dDwWsSnrtfv/.^$*+?()[]{}|\\-")
FIELDS = {kind.model_fields["type"].default: set(kind.model_fields) for _, kind in inspect.getmembers(structural_tag, inspect.isclass) if "type" in getattr(kind, "model_fields", {})}


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def fits(value, kinds):
    kind = "null" if value is None else "boolean" if isinstance(value, bool) else "string" if isinstance(value, str) else "array" if isinstance(value, list) else "object" if isinstance(value, dict) else "number"
    return kind in kinds or isinstance(value, int) and not isinstance(value, bool) and "integer" in kinds


def held(pattern):
    if not isinstance(pattern, str):
        return False
    at, depth, inside, starts = 0, 0, False, True
    while at < len(pattern):
        sign, rest = pattern[at], pattern[at + 1 :]
        if sign == "\\":
            size = {"x": 2, "u": 4}.get(rest[:1], 0)
            if rest[:1] not in ESCAPES and not (size and len(rest) > size and all(digit in "0123456789abcdefABCDEF" for digit in rest[1 : 1 + size])):
                return False
            at += 1 + size
        elif inside:
            inside = sign != "]"
        elif sign == "[":
            inside = True
        elif sign == "(":
            depth += 1
            if rest.startswith("?") and not rest.startswith("?:"):
                return False
        elif sign == ")":
            depth -= 1
        elif sign == "^" and (depth or not starts) or sign == "$" and (depth or rest and rest[0] != "|"):
            return False
        at, starts = at + 1, sign == "|" and not inside and not depth
    return True


def names(keys):
    return " and ".join(sorted(keys & KNOWN) + ["an unknown keyword"] * bool(keys - KNOWN))


class Reading:
    def __init__(self, schema):
        self.root, self.loose = schema, []
        self.read(schema, True)

    def miss(self, what):
        what in self.loose or self.loose.append(what)

    def read(self, schema, root=False):
        if schema is True:
            return
        if not isinstance(schema, dict):
            return self.miss("a schema that is no object")
        for name in (*TABLES, "properties", "patternProperties"):
            for part in self.table(schema, name).values():
                self.read(part)
        for name in ("anyOf", "oneOf", "allOf", "prefixItems"):
            for part in schema.get(name, []) if isinstance(schema.get(name), list) else ():
                self.read(part)
        for name in ("items", "additionalProperties"):
            schema.get(name, False) is False or self.read(schema[name])
        keys = set(schema) - NOTES - set(TABLES if root else ())
        beside = keys & {*ALONE, "enum", "const"}
        if beside:
            allowed = {*beside, "type"} if len(beside) == 1 and beside < {"enum", "const"} else beside if len(beside) == 1 else set()
            keys <= allowed or self.miss(f"{names(keys)} together")
            for name in beside:
                self.joined(name, schema)
        elif keys:
            self.typed(schema, keys)

    def table(self, schema, name):
        table = schema.get(name, {})
        return table if isinstance(table, dict) else {}

    def target(self, name):
        if name == "#":
            return self.root
        parts = name.split("/") if isinstance(name, str) else []
        if len(parts) == 3 and parts[0] == "#" and parts[1] in TABLES and not set("~%") & set(name):
            return self.table(self.root, parts[1]).get(parts[2])

    def plain(self, schema):
        passed = []
        while isinstance(schema, dict) and ("$ref" in schema or "allOf" in schema):
            if any(schema is other for other in passed):
                return None
            passed.append(schema)
            schema = self.target(schema["$ref"]) if "$ref" in schema else schema["allOf"][0] if isinstance(schema["allOf"], list) and schema["allOf"] else None
        return schema

    def values(self, schema):
        return schema["enum"] if isinstance(schema.get("enum"), list) else [schema["const"]] if "const" in schema else []

    def kinds(self, schema):
        kinds = schema.get("type", [])
        kinds = [kinds] if isinstance(kinds, str) else kinds if isinstance(kinds, list) else []
        return {kind for kind in kinds if isinstance(kind, str)} or {next(kind for kind in SHAPES if fits(value, {kind})) for value in self.values(schema)}

    def apart(self, one, other):
        one, other = self.plain(one), self.plain(other)
        if not isinstance(one, dict) or not isinstance(other, dict):
            return False
        ways = [self.values(one), self.values(other)]
        if all(ways):
            return not any(a == b for a in ways[0] for b in ways[1])
        kinds = [self.kinds(one), self.kinds(other)]
        if all(kinds) and not (kinds[0] & kinds[1] or any("integer" in a and "number" in b for a, b in (kinds, kinds[::-1]))):
            return True
        tables = [self.table(part, "properties") for part in (one, other)]
        wanted = [part["required"] if isinstance(part.get("required"), list) else [] for part in (one, other)]
        return kinds == [{"object"}, {"object"}] and any(self.apart(tables[0][name], tables[1][name]) for name in tables[0] if name in tables[1] and all(name in some for some in wanted))

    def joined(self, name, schema):
        value = schema[name]
        if name == "$ref":
            self.plain({"$ref": value}) is not None or self.miss("$ref to something else than an entry of $defs, or to itself")
        elif name in ("enum", "const"):
            values = self.values(schema)
            values and ("type" not in schema or all(fits(one, self.kinds(schema)) for one in values)) or self.miss(f"{name} with nothing in it, or with a value of another type")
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
            return self.miss(f"{names(keys)} without a type")
        if not isinstance(kinds, list) or not kinds or any(not isinstance(kind, str) or kind not in SHAPES for kind in kinds):
            return self.miss("type with something that is no type")
        keys, used = keys - {"type"}, set()
        for kind in kinds:
            own = keys & set().union(*SHAPES[kind])
            used |= own
            any(own <= shape for shape in SHAPES[kind]) or self.miss(f"{names(own)} together")
        for key in sorted(keys - used):
            self.miss(names({key}))
        for key in sorted(keys & used):
            value = schema[key]
            right = isinstance(value, int) and number(value) and value >= 0 if key in COUNTS else number(value) if key in NUMBERS else held(value) if key == "pattern" else value in STRING_SUPPORTED_FORMATS if key == "format" and isinstance(value, str) else (
                value is False if key in ("unevaluatedItems", "unevaluatedProperties") else isinstance(value, list) and value if key == "prefixItems" else isinstance(value, list) and all(isinstance(name, str) and name in self.table(schema, "properties") for name in value) if key == "required" else
                isinstance(value, dict) and len(value) == 1 and all(map(held, value)) if key == "patternProperties" else isinstance(value, dict) and set(value) - NOTES - {"type"} == {"pattern"} and value.get("type", "string") == "string" and held(value["pattern"]) if key == "propertyNames" else
                isinstance(value, dict) if key == "properties" else key != "format")
            right or self.miss(f"{key} as it is written here")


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


def loose(schema):
    return Reading(schema).loose


def loose_tag(tag):
    found = list(dict.fromkeys(what for schema in schemas(tag) for what in loose(schema)))
    odd = set(tag) != {"type", "format"} or fields(tag["format"]) if "structures" not in tag else set(tag) != {"type", "structures", "triggers"} or any(set(part) != {"begin", "schema", "end"} for part in tag["structures"])
    return found + ["an unknown field of a structural tag"] * odd + ["a schema in another style than JSON"] * styled(tag) + ["a regex as it is written here"] * any(not held(part.get("pattern")) for part in parts(tag, "regex"))


def page():
    lines = ["| `type` | What holds a reply |", "| --- | --- |"]
    for kind, shapes in SHAPES.items():
        lines.append(f"| `{kind}` | {'; or '.join(', '.join(f'`{key}`' for key in sorted(shape)) for shape in shapes) or 'the type itself'} |")
    return "\n".join(lines)
