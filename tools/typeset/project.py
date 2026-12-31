"""Bounded, explicit project inputs. No project modules or remote loaders."""

import csv
import hashlib
import io
import json
import re
import tomllib
from datetime import date
from pathlib import Path

LIB = Path(__file__).parent
ID = r"[a-z0-9][a-z0-9-]{0,47}"
ROUTE = ID + r"(?:/" + ID + r")*"


class Problem(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def require(ok, message, code="TYP010"):
    if not ok:
        raise Problem(code, message)


def fields(obj, allowed):
    require(isinstance(obj, dict), "expected a table")
    extra = obj.keys() - set(allowed.split())
    require(not extra, f"unknown properties {sorted(extra)}. Expected {allowed}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique(items):
    obj = {}
    for key, v in items:
        require(key not in obj, f"duplicate field {key}")
        obj[key] = v
    return obj


def flatten(obj, prefix=""):
    result = {}
    for k, v in obj.items():
        name = prefix + k
        if isinstance(v, dict):
            result.update(flatten(v, name + "."))
        else:
            result[name] = v
    return result


def lookup(scope, key):
    for segment in key.split("."):
        if not isinstance(scope, dict) or segment not in scope:
            return None
        scope = scope[segment]
    return scope


def value(raw, scope):
    """Only field references and a fixed set of pipe formatters."""
    if not isinstance(raw, str):
        return raw

    def field(expr):
        key, *ops = expr.split("|")
        v = lookup(scope, key)
        for op in ops:
            fn, _, arg = op.partition(":")
            if fn == "default":
                if v is None or v == "":
                    v = arg
            elif fn == "number":
                v = f"{int(v):,}"
            elif fn == "date":
                d = date.fromisoformat(str(v))
                v = f"{d.day:02} {('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split())[d.month - 1]} {d.year}"
            elif fn == "truncate":
                n = int(arg)
                require(1 <= n <= 4096, "truncate expects 1..4096")
                v = str(v)
                v = v if len(v) <= n else v[: n - 1] + "…"
            else:
                raise Problem("DAT003", f"unknown formatter {fn}")
        require(v is not None, f"unknown field {key}", "DAT002")
        require(
            isinstance(v, (str, int, float, bool)) and len(str(v)) <= 4096,
            f"field {key} must be a bounded scalar",
        )
        return v

    if raw.startswith("$"):
        return field(raw[1:])
    require(
        len(raw) <= 4096 and raw.count("{") <= 32, "excessive text or interpolation"
    )
    result = re.sub(r"\{([\w.|:-]+)\}", lambda m: str(field(m[1])), raw)
    require(len(result) <= 4096, "resolved text too long")
    return result


def collection(spec, scope):
    rows = lookup(scope, spec["each"])
    require(
        isinstance(rows, list)
        and len(rows) <= 1024
        and all(isinstance(r, dict) for r in rows),
        "expected <=1024 records",
        "DAT004",
    )
    if "where" in spec:
        rows = [
            r for r in rows if all(lookup(r, k) == v for k, v in spec["where"].items())
        ]
    if "sort" in spec:
        key = spec["sort"]
        require(
            all(lookup(r, key) is not None for r in rows), f"missing sort field {key}"
        )
        rows = sorted(rows, key=lambda r: lookup(r, key))
    if "group" in spec:
        groups = {}
        for r in rows:
            k = lookup(r, spec["group"])
            require(k is not None, "missing group key")
            groups.setdefault(k, []).append(r)
        rows = [
            {"name": k, "items": items, "count": len(items)}
            for k, items in groups.items()
        ]
    return rows


class Project:
    def __init__(self, options):
        self.options = options
        self.sources = {}
        self.origins = {}
        self.inputs = {}
        self.route = ""
        self.trace = []
        self.file = "typeface.toml"
        self.hint = ""
        self.total = 0

    def read(self, name, limit=512 << 10):
        require(isinstance(name, str), "expected local path")
        self.file = name
        if name.startswith("@gpd/"):
            part = name[5:]
            require(
                part
                in (
                    "components.toml",
                    "dark.toml",
                    "light.toml",
                    "soft-serve-light.svg",
                    "soft-serve-dark.svg",
                ),
                "unknown GPD resource",
            )
            path = LIB / part
        else:
            require(
                not Path(name).is_absolute() and ".." not in Path(name).parts,
                "outside project root",
                "SEC001",
            )
            path = Path(name).resolve()
            require(
                path.is_relative_to(Path.cwd())
                and path == Path.cwd() / name
                and all(
                    not part.startswith(".") and part not in ("dist", "target")
                    for part in Path(name).parts
                )
                and path.is_file(),
                f"invalid local file {name}",
                "SEC001",
            )
        with path.open("rb") as f:
            data = f.read(limit + 1)
        self.total += len(data)
        require(
            len(data) <= limit and self.total <= 32 << 20,
            "input byte budget exceeded",
            "SEC002",
        )
        self.inputs[name] = digest(data)
        return data

    def document(self, path):
        s = self.read(path).decode()
        self.sources[path] = s
        return tomllib.loads(s)

    def import_file(self, path, depth=0):
        require(
            depth <= 12 and path not in self.sources and len(self.sources) < 128,
            f"duplicate or circular import {path}",
        )
        doc = self.document(path)
        if depth:
            fields(doc, "imports pages components generate")
        for ref in doc.get("imports", []):
            self.import_file(ref, depth + 1)
        for section in ("pages", "components", "generate"):
            for name, definition in doc.get(section, {}).items():
                require(name not in self.defs[section], f"duplicate declaration {name}")
                self.defs[section][name] = definition
                self.origins[section, name] = path
        return doc

    def load_theme(self, key, chain=()):
        require(
            key in self.config["themes"] and key not in chain and len(chain) < 12,
            f"unknown or circular theme {key}",
            "TYP020",
        )
        theme = self.document(self.config["themes"][key])
        parent = theme.pop("extends", None)
        base = self.load_theme(parent, (*chain, key)) if parent else {}
        return base | flatten(theme)

    def token(self, key, trail=()):
        require(
            key in self.tokens,
            f"unknown theme token {key}. Available {', '.join(sorted(self.tokens))}",
            "TYP021",
        )
        require(
            key not in trail and len(trail) < 24,
            f"circular theme token {key}",
            "TYP022",
        )
        v = self.tokens[key]
        return (
            self.token(v[1:], (*trail, key))
            if isinstance(v, str) and v.startswith("$")
            else v
        )

    def data(self, path):
        text = self.read(path, 2 << 20).decode()
        if path.endswith(".json"):
            return json.loads(text, object_pairs_hook=unique)
        if path.endswith(".toml"):
            return tomllib.loads(text)
        if path.endswith(".csv"):
            reader = csv.DictReader(io.StringIO(text))
            names = reader.fieldnames or []
            require(names and len(names) == len(set(names)), "duplicate CSV header")
            rows = list(reader)
            require(
                all(None not in r and None not in r.values() for r in rows),
                "ragged CSV",
            )
            return rows
        if path.endswith(".md"):
            before, head, body = text.split("+++", 2)
            require(not before.strip(), "expected +++ TOML frontmatter")
            return tomllib.loads(head) | {"body": body.strip()}
        raise Problem("DAT001", "use JSON, TOML, CSV or Markdown")

    def load(self):
        self.defs = {k: {} for k in ("pages", "components", "generate")}
        c = self.config = self.import_file("typeface.toml")
        fields(
            c,
            "typeset publisher composition name family slug version entry layout theme viewport themes viewports components imports pages generate data assets fonts tokens",
        )
        require(
            re.fullmatch(ID, c.get("publisher", "local"))
            and c["typeset"] == 2
            and re.fullmatch(ID, c["slug"]),
            "expected typeset=2 and safe slug",
        )
        require(
            re.fullmatch("[A-Za-z][A-Za-z0-9 ]{0,34}", c["family"])
            and not re.search("vera|bitstream|arev", c["family"], re.I),
            "invalid or reserved family",
        )
        require(
            0 < len(c["name"]) <= 100 and re.fullmatch(r"[\w.\-]{1,32}", c["version"]),
            "invalid name or version",
        )
        require(
            c.get("composition", "nested") in ("nested", "flat"), "unknown composition"
        )
        self.theme = self.options["theme"] or c["theme"]
        self.viewport = self.options["viewport"] or c["viewport"]
        require(
            all(re.fullmatch(ID, k) for k in [*c["themes"], *c["viewports"]]),
            "invalid variant name",
        )
        require(self.viewport in c["viewports"], "unknown viewport")
        port = c["viewports"][self.viewport]
        fields(port, "width height")
        self.w, self.h = port["width"], port["height"]
        require(
            all(type(x) is int and 128 <= x <= 1800 for x in (self.w, self.h)),
            "invalid viewport",
        )
        require(
            c["theme"] in c["themes"] and c["viewport"] in c["viewports"],
            "unknown default variant",
        )
        self.tokens = self.load_theme(self.theme) | flatten(c.get("tokens", {}))
        self.tokens = {k: self.token(k) for k in self.tokens}
        require(
            all(type(v) in (str, int, bool, float) for v in self.tokens.values()),
            "tokens must be scalar",
        )
        self.palette = {
            k[7:]: v for k, v in self.tokens.items() if k.startswith("colors.")
        }
        require(
            {"background", "foreground", "accent", "border", "muted"}
            <= self.palette.keys()
            and len(self.palette) <= 32
            and all(re.fullmatch("#[a-fA-F0-9]{6}", v) for v in self.palette.values()),
            "expected a five-role hex palette",
        )
        self.scope = {
            "data": {k: self.data(v) for k, v in c.get("data", {}).items()},
            "app": c,
            "viewport": {
                "name": self.viewport,
                "compact": self.viewport == "compact",
                **port,
            },
            "theme": {"name": self.theme},
        }
        self.pages = self.defs["pages"]
        self.records = {}
        for prefix, spec in self.defs["generate"].items():
            self.file = self.origins["generate", prefix]
            fields(spec, "each where sort parent title body layout")
            parent = self.pages[spec["parent"]]
            keys = parent.setdefault("keys", {})
            for row in collection(spec, self.scope):
                require(re.fullmatch(ID, row["id"]), "invalid record id")
                name = prefix + "/" + row["id"]
                key = row["key"]
                require(
                    name not in self.pages and key not in keys,
                    f"duplicate record, route or transition {name} / {key}",
                    "ROU002",
                )
                keys[key] = name
                self.records[name] = row
                self.origins["pages", name] = self.file
                self.pages[name] = {
                    "title": value(spec["title"], self.scope | {"item": row}),
                    "body": spec["body"],
                    "layout": spec.get("layout", c.get("layout")),
                }
                require(len(self.pages) <= 1024, "too many generated routes")
        routes = {}
        for name, page in self.pages.items():
            self.file = self.origins["pages", name]
            fields(page, "title keys body layout")
            require(
                isinstance(page["body"], list) and page["body"],
                f"missing body for {name}",
            )
            require(
                isinstance(page["title"], str)
                and page["title"].isprintable()
                and len(page["title"]) <= 128,
                "invalid title",
            )
            keys = page.get("keys", {})
            require(
                isinstance(keys, dict)
                and len(keys) <= 36
                and all(isinstance(v, str) and len(v) <= 120 for v in keys.values()),
                "invalid route transitions",
            )
            routes[name] = {"title": page["title"], "keys": keys}
        return {"entry": c["entry"], "routes": routes}

    def diagnostic(self, e):
        message = str(e)
        src = self.sources.get(self.file, "").splitlines()
        needle = self.hint
        if "unknown theme token " in message:
            needle = message.split()[3].strip(".")
        line = next((i for i, s in enumerate(src, 1) if needle and needle in s), 1)
        col = max(1, src[line - 1].find(needle) + 1) if src else 1
        match = re.search(r"at line (\d+), column (\d+)", message)
        if match:
            line, col = map(int, match.groups())
        return {
            "severity": "error",
            "code": getattr(e, "code", "TYP001"),
            "message": message,
            "file": self.file,
            "line": line,
            "column": col,
            "route": self.route,
            "trace": self.trace,
        }
