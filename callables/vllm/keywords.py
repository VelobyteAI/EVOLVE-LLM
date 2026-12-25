import inspect

from vllm.v1.structured_output.backend_xgrammar import STRING_SUPPORTED_FORMATS
from xgrammar import structural_tag

NOTES = {"title", "description", "default", "examples", "deprecated", "readOnly", "writeOnly", "$comment", "discriminator"}
NUMBERS = {"minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum"}
OBJECTS = ({"properties", "required", "additionalProperties", "unevaluatedProperties"}, {"additionalProperties", "minProperties", "maxProperties"}, {"properties", "minProperties", "maxProperties"},
           {"patternProperties"}, {"propertyNames"})
SHAPES = {
    "string": ({"minLength", "maxLength"}, {"pattern"}, {"format"}),
    "integer": (NUMBERS,),
    "number": (NUMBERS,),
    "boolean": (set(),),
    "null": (set(),),
    "array": ({"items", "prefixItems", "minItems", "maxItems", "unevaluatedItems"},),
    "object": OBJECTS,
}
COUNTS = {"minLength", "maxLength", "minItems", "maxItems", "minProperties", "maxProperties"}
ESCAPES = set("dDwWsSnrtfv/.^$*+?()[]{}|\\-")
FIELDS = {kind.model_fields["type"].default: set(kind.model_fields) for _, kind in inspect.getmembers(structural_tag, inspect.isclass) if "type" in getattr(kind, "model_fields", {})}
OTHER = {"structural_tag", "qwen_xml_parameter"}


def refuse(why):
    raise ValueError(f"{why}, and this server only takes what its grammar is known to hold a reply to")


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def fits(value, kinds):
    kind = "null" if value is None else "boolean" if isinstance(value, bool) else "string" if isinstance(value, str) else "array" if isinstance(value, list) else "object" if isinstance(value, dict) else "number"
    return kind in kinds or isinstance(value, int) and not isinstance(value, bool) and "integer" in kinds


def check_pattern(pattern):
    if not isinstance(pattern, str):
        refuse(f"the pattern {pattern!r} is no text")
    at, depth, inside, starts = 0, 0, False, True
    while at < len(pattern):
        sign, rest = pattern[at], pattern[at + 1 :]
        if sign == "\\":
            size = {"x": 2, "u": 4}.get(rest[:1], 0)
            if rest[:1] not in ESCAPES and not (size and len(rest) > size and all(digit in "0123456789abcdefABCDEF" for digit in rest[1 : 1 + size])):
                refuse(f"the pattern {pattern!r} has the sign \\{rest[:1]}")
            at += 1 + size
        elif inside:
            inside = sign != "]"
        elif sign == "[":
            inside = True
        elif sign == "(":
            depth += 1
            if rest.startswith("?") and not rest.startswith("?:"):
                refuse(f"the pattern {pattern!r} has a group with ?")
        elif sign == ")":
            depth -= 1
        elif sign == "^" and (depth or not starts) or sign == "$" and (depth or rest and rest[0] != "|"):
            refuse(f"the pattern {pattern!r} has {sign} within")
        at, starts = at + 1, sign == "|" and not inside and not depth


class Checked:
    def __init__(self, schema):
        self.root, self.seen = schema, 0
        if isinstance(schema, dict):
            for name in ("$defs", "definitions"):
                for part in self.table(schema, name).values():
                    self.check(part)
        self.check(schema, ("$defs", "definitions", "$schema"))

    def table(self, schema, name):
        table = schema.get(name, {})
        return table if isinstance(table, dict) else refuse(f"{name} is no object")

    def target(self, name):
        if name == "#":
            return self.root
        parts = name.split("/") if isinstance(name, str) else []
        if len(parts) != 3 or parts[0] != "#" or parts[1] not in ("$defs", "definitions") or "~" in name or "%" in name or parts[2] not in self.root.get(parts[1], {}):
            refuse(f"$ref leads to {name!r}, and not to an entry of $defs")
        return self.root[parts[1]][parts[2]]

    def plain(self, schema):
        passed = []
        while isinstance(schema, dict) and ("$ref" in schema or "allOf" in schema):
            if any(schema is other for other in passed):
                refuse("a $ref leads back to itself")
            passed.append(schema)
            schema = self.target(schema["$ref"]) if "$ref" in schema else schema["allOf"][0] if isinstance(schema["allOf"], list) and schema["allOf"] else refuse("allOf is empty")
        return schema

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
        shared = [name for name in one.get("required", []) if name in other.get("required", [])]
        return kinds == [{"object"}, {"object"}] and any(self.apart(one["properties"][name], other["properties"][name]) for name in shared)

    def values(self, schema):
        return schema["enum"] if "enum" in schema else [schema["const"]] if "const" in schema else []

    def kinds(self, schema):
        kinds = schema.get("type", [])
        return {kinds} if isinstance(kinds, str) else set(kinds) if kinds else {next(kind for kind in SHAPES if fits(value, {kind})) for value in self.values(schema)}

    def check(self, schema, more=()):
        if schema is True:
            return
        if not isinstance(schema, dict):
            refuse(f"{schema!r} stands where a schema belongs")
        keys = set(schema) - NOTES - set(more)
        if not keys:
            return
        for name in ("$ref", "anyOf", "oneOf", "allOf"):
            if name in keys:
                if keys != {name}:
                    refuse(f"{', '.join(sorted(keys - {name}))} stands beside {name}")
                return self.join(name, schema[name])
        kinds = schema.get("type")
        kinds = [kinds] if isinstance(kinds, str) else kinds
        if kinds is not None and (not isinstance(kinds, list) or not kinds or any(kind not in SHAPES for kind in kinds)):
            refuse(f"type is {schema['type']!r}")
        if keys & {"enum", "const"}:
            return self.fixed(schema, keys, kinds)
        if kinds is None:
            refuse(f"{', '.join(sorted(keys))} stands without a type")
        self.typed(schema, keys - {"type"}, kinds)

    def join(self, name, value):
        if name == "$ref":
            self.target(value)
            return self.plain({"$ref": value})
        if not isinstance(value, list) or not value or name == "allOf" and len(value) > 1:
            refuse(f"{name} is no list, is empty, or has several schemas that all count")
        for part in value:
            self.check(part)
        if name == "oneOf" and not all(self.apart(one, other) for at, one in enumerate(value) for other in value[:at]):
            refuse("oneOf has schemas that one value could fit at once")

    def fixed(self, schema, keys, kinds):
        values = self.values(schema)
        if keys - {"type", "enum"} and keys - {"type", "const"}:
            refuse(f"{', '.join(sorted(keys))} stand together")
        if not isinstance(values, list) or not values or kinds and not all(fits(value, kinds) for value in values):
            refuse("enum is empty, or has a value of another type")

    def typed(self, schema, keys, kinds):
        used = set()
        for kind in kinds:
            own = keys & set().union(*SHAPES[kind])
            used |= own
            if not any(own <= shape for shape in SHAPES[kind]):
                refuse(f"{', '.join(sorted(own))} stand together")
        if keys - used:
            refuse(f"{', '.join(sorted(keys - used))} is not known for {', '.join(kinds)}")
        for key in keys:
            value = schema[key]
            if key in COUNTS and not (isinstance(value, int) and number(value) and value >= 0) or key in NUMBERS and not number(value):
                refuse(f"{key} is {value!r}")
        if "pattern" in keys:
            check_pattern(schema["pattern"])
        if "format" in keys and schema["format"] not in STRING_SUPPORTED_FORMATS:
            refuse(f"the format {schema['format']!r} is not known")
        self.parts(schema, keys)

    def parts(self, schema, keys):
        for key in keys & {"items", "additionalProperties"}:
            schema[key] is False or self.check(schema[key])
        for key in keys & {"unevaluatedItems", "unevaluatedProperties"}:
            schema[key] is False or refuse(f"{key} is not false")
        if "prefixItems" in keys:
            isinstance(schema["prefixItems"], list) and schema["prefixItems"] or refuse("prefixItems is no list or empty")
            for part in schema["prefixItems"]:
                self.check(part)
        for part in self.table(schema, "properties").values():
            self.check(part)
        wanted = schema.get("required", [])
        if not isinstance(wanted, list) or any(not isinstance(name, str) or name not in self.table(schema, "properties") for name in wanted):
            refuse("required names something that properties does not have")
        if "patternProperties" in keys:
            table = self.table(schema, "patternProperties")
            len(table) == 1 or refuse("patternProperties has not just one pattern")
            for pattern, part in table.items():
                check_pattern(pattern)
                self.check(part)
        if "propertyNames" in keys:
            names = schema["propertyNames"]
            if not isinstance(names, dict) or set(names) - NOTES - {"type"} != {"pattern"} or names.get("type", "string") != "string":
                refuse("propertyNames has something besides a pattern")
            check_pattern(names["pattern"])


def check_tag(part):
    if isinstance(part, (list, tuple)):
        for inner in part:
            check_tag(inner)
    if not isinstance(part, dict):
        return
    kind = part.get("type")
    if kind not in FIELDS or kind in OTHER:
        refuse(f"a structural tag has the form {kind!r}")
    if set(part) - FIELDS[kind]:
        refuse(f"{', '.join(sorted(set(part) - FIELDS[kind]))} is not known for the form {kind}")
    if kind == "json_schema":
        if part.get("style", "json") != "json":
            refuse(f"a schema is written in the style {part['style']!r}")
        Checked(part.get("json_schema"))
    elif kind == "regex":
        check_pattern(part.get("pattern"))
    else:
        check_tag(list(part.values()))


def check_structural_tag(tag):
    if "structures" not in tag:
        if set(tag) != {"type", "format"}:
            refuse(f"a structural tag has {', '.join(sorted(tag))}")
        return check_tag([tag["format"]])
    if set(tag) != {"type", "structures", "triggers"} or not tag["structures"]:
        refuse(f"a structural tag has {', '.join(sorted(tag))}")
    for part in tag["structures"]:
        set(part) == {"begin", "schema", "end"} or refuse(f"a structure has {', '.join(sorted(part))}")
        Checked(part["schema"])
