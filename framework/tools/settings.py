import json
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = ROOT / "contract/settings.toml"
FREE, FIXED, MANY = "numbers", "fixed", "callable"
MAY_BE_ZERO = {"default_tokens", "capacity", "port"}
TOGETHER = "model", "assets"


def read(path):
    try:
        return tomllib.loads(Path(path).read_text())
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as why:
        raise ValueError(f"{path} can't be read as TOML: {why}") from None


def flat(table, before=""):
    for name, value in table.items():
        if isinstance(value, dict):
            yield from flat(value, f"{before}{name}.")
        else:
            yield before + name, value


def said(path, table, name, value, usual):
    where = f"{path}: {name} in [{table}]"
    if type(value) is not type(usual):
        raise ValueError(f"{where} has to be like {json.dumps(usual)}, and is {json.dumps(value, default=str)}")
    if type(value) is int and not (name in MAY_BE_ZERO and value == 0 or 0 < value < 2**32):
        raise ValueError(f"{where} has to be from 1 to {2**32 - 1}, and is {value}")
    return value


def callables(path, given, usual):
    if not isinstance(given, list) or not given or not all(isinstance(one, dict) for one in given):
        raise ValueError(f"{path}: write each callable as a table of its own, [[callable]]")
    for one in given:
        if one.keys() != usual.keys():
            raise ValueError(f"{path}: a callable takes {', '.join(usual)}, each of them, and this one has {', '.join(one) or 'none'}")
        if not isinstance(one["library"], str) or not isinstance(one["trusted"], bool) or not isinstance(one["config"], (str, dict)):
            raise ValueError(f"{path}: a callable's library is a text, trusted is true or false, and config is a table or a text")
        if isinstance(one["config"], str) and "\n" in one["config"]:
            raise ValueError(f"{path}: a callable's config has to be one line if it is a text")
    return given


def load(path):
    contract, given = read(CONTRACT), read(path)
    fixed = contract.pop(FIXED)
    if Path(path).resolve() == CONTRACT:
        given.pop(FIXED)
    if FIXED in given:
        raise ValueError(f"{path}: what stands under [{FIXED}] in contract/settings.toml is built in, and no configuration can change it")
    for table, values in given.items():
        if table not in contract:
            raise ValueError(f"{path}: there is no setting {table}. contract/settings.toml has all of them")
        if table != MANY and not isinstance(values, dict):
            raise ValueError(f"{path}: {table} is a table, [{table}]")
    model = given.get("model", {})
    if any(name in model for name in TOGETHER) and not all(name in model for name in TOGETHER):
        raise ValueError(f"{path}: model and assets belong together, so give both")
    whole = {FIXED: {name: one["is"] for name, one in fixed.items()}}
    for table, usual in contract.items():
        if table == MANY:
            whole[table] = callables(path, given.get(table, usual), usual[0])
        elif table == FREE:
            whole[table] = dict(flat(given.get(table, usual)))
        else:
            values = given.get(table, {})
            for name in values:
                if name not in usual:
                    raise ValueError(f"{path}: there is no setting {name} in [{table}]. contract/settings.toml has all of them")
            whole[table] = {name: said(path, table, name, values.get(name, standard), standard) for name, standard in usual.items()}
    return whole


def built_in():
    for name, one in read(CONTRACT)[FIXED].items():
        if str(one["is"]) not in one["as"] or one["as"] not in (ROOT / one["in"]).read_text():
            yield f"contract/settings.toml says that {name} is {one['is']}, and {one['in']} has no `{one['as']}`"


def main(words):
    if words == ["--built-in"]:
        wrong = list(built_in())
        if wrong:
            raise ValueError("\n".join(wrong))
    elif len(words) == 1:
        print(json.dumps(load(words[0])))
    else:
        raise ValueError("usage: settings.py CONFIG | --built-in")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except ValueError as why:
        raise SystemExit(str(why))
