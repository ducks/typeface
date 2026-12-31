"""Typeset expansion into concrete layout nodes."""

import re
from urllib.parse import urlsplit

from project import ROUTE, collection, fields, require, value

CONTAINERS = set("Box Stack Row Grid Container Section Page Layout Header".split())
TEXT = set("Heading Text Label Caption Code Quote Footer Badge Metric".split())
SHAPES = set(
    "Rectangle Line Circle Path Icon Image Pattern Divider Spacer Progress".split()
)
NAV = set("Link Navigation Breadcrumb Back Menu Pagination".split())
STANDARD = CONTAINERS | TEXT | SHAPES | NAV | {"List", "DefinitionList", "Table"}
STYLE = " width height min_width max_width min_height max_height padding margin gap align justify span clip color size weight family leading tracking radius"
EXTRAS = {
    "Grid": "columns",
    "Link": "to text",
    "Pagination": "to text",
    "Navigation": "active",
    "Menu": "active",
    "List": "items",
    "DefinitionList": "items",
    "Table": "rows",
    "Metric": "text value",
    "Progress": "value",
    "Path": "d alt",
    "Icon": "asset alt",
    "Pattern": "asset tile alt",
    "Image": "asset alt",
    "Back": "text",
    "Breadcrumb": "text",
}


def destination(raw):
    require(isinstance(raw, str) and len(raw) <= 256, "invalid destination")
    if re.fullmatch(ROUTE, raw):
        kind = "LocalRoute"
    elif raw in ("action:copy", "action:backspace"):
        kind = "HostAction"
    else:
        u = urlsplit(raw)
        require(
            u.scheme in ("https", "ttps")
            and re.fullmatch(r"[a-z0-9][a-z0-9.\-]*", u.netloc)
            and all(
                re.fullmatch("[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", part)
                for part in u.netloc.split(".")
            )
            and ".." not in raw
            and "//" not in u.path
            and "." not in u.path.split("/")
            and re.fullmatch(r"/[A-Za-z0-9_./~-]*|", u.path)
            and raw == f"{u.scheme}://{u.netloc}{u.path}",
            f"invalid external destination {raw}",
            "NAV001",
        )
        kind = "ExternalApplication" if u.scheme == "ttps" else "ExternalResource"
    return {"kind": kind, "target": raw}


def validate_defs(p):
    defs = p.defs["components"]
    require(len(defs) <= 1024, "too many components")
    edges = {}
    for name, c in defs.items():
        p.file = p.origins["components", name]
        p.hint = name
        fields(c, "params defaults slots body")
        require(
            name not in STANDARD | {"Slot", "For"} and c["body"],
            "reserved or empty declaration",
        )
        params = c.get("params", {})
        require(
            set(c.get("defaults", {})) <= params.keys()
            and all(
                t in ("String", "Int", "Bool", "Route", "Asset", "Color")
                for t in params.values()
            ),
            f"invalid parameter declaration {name}",
        )
        edges[name] = set()
        todo = list(c["body"])
        while todo:
            n = todo.pop()
            k = n["kind"]
            if k == "Slot":
                require(n["name"] in c.get("slots", []), "undeclared slot")
            elif k in defs:
                edges[name].add(k)
            else:
                require(k in STANDARD | {"For"}, f"unknown component {k}")
            todo.extend(n.get("children", []))
            for slot in n.get("slots", {}).values():
                todo.extend(slot)
    resolved = set()
    for _ in range(24):
        resolved.update([k for k, v in edges.items() if v <= resolved])
    require(
        len(resolved) == len(edges),
        f"circular component references or depth limit {sorted(edges.keys() - resolved)}",
        "TYP014",
    )


class Resolver:
    def __init__(self, p, states):
        self.p = p
        self.states = {s["route"]: s for s in states}
        self.path = {s["sequence"]: s["route"] for s in states}
        self.links = []
        self.used = set()
        self.total = 0

    def resolve(self, route):
        p = self.p
        p.route = route
        p.file = p.origins["pages", route]
        p.trace = []
        self.state = self.states[route]
        self.count = 0
        page = p.pages[route]
        scope = p.scope | {
            "page": {
                "id": route,
                "title": page["title"],
                "sequence": self.state["sequence"],
                "home": self.state["sequence"] == "@",
            },
            "item": p.records.get(route, {}),
        }
        body = page["body"]
        layout = page.get("layout", p.config.get("layout"))
        if layout:
            body = [{"kind": layout, "slots": {"content": body}}]
        nodes = self.expand(body, scope, {}, 0)
        require(nodes, "empty page")
        return {"kind": "Page", "children": nodes, "source": p.file, "trace": []}

    def prop(self, v, scope):
        if isinstance(v, list):
            return [self.prop(i, scope) for i in v]
        if (
            isinstance(v, str)
            and v.startswith("$")
            and v[1:].split(".")[0] not in scope
        ):
            return self.p.token(v[1:])
        return value(v, scope)

    def expand(self, nodes, scope, slots, depth):
        p = self.p
        require(
            isinstance(nodes, list) and depth <= 24,
            "invalid children or component depth exceeded",
            "TYP014",
        )
        out = []
        for n in nodes:
            self.count += 1
            self.total += 1
            require(
                self.count <= 512 and self.total <= 100000,
                "component expansion budget exceeded",
                "TYP015",
            )
            k = n["kind"]
            p.hint = k
            require("equals" not in n or "when" in n, "equals requires when")
            if "when" in n:
                condition = self.prop(n["when"], scope)
                if "equals" in n:
                    condition = condition == n["equals"]
                require(type(condition) is bool, "condition must be boolean")
                if not condition:
                    continue
            args = {
                key: v for key, v in n.items() if key not in ("kind", "when", "equals")
            }
            if k == "For":
                fields(args, "each where group sort as children")
                require(args["children"], "For requires children")
                alias = args.get("as", "item")
                require(
                    alias not in ("app", "data", "page", "props", "viewport", "theme"),
                    "reserved loop name",
                )
                for i, r in enumerate(collection(args, scope)):
                    out.extend(
                        self.expand(
                            args["children"],
                            scope | {alias: r, "index": i + 1},
                            slots,
                            depth + 1,
                        )
                    )
                continue
            if k == "Slot":
                fields(args, "name")
                require(args["name"] in slots, f"unknown slot {args['name']}")
                children, caller, outer, file = slots[args["name"]]
                old = p.file
                p.file = file
                out.extend(self.expand(children, caller, outer, depth + 1))
                p.file = old
                continue
            if k in p.defs["components"]:
                p.trace.append(k)
                self.used.add(k)
                c = p.defs["components"][k]
                fields(args, "props slots")
                props = c.get("defaults", {}) | args.get("props", {})
                params = c.get("params", {})
                require(
                    props.keys() == params.keys(),
                    f"missing or invalid properties for {k}, expected {params}",
                    "TYP011",
                )
                props = {key: self.prop(v, scope) for key, v in props.items()}
                for key, t in params.items():
                    v = props[key]
                    require(
                        type(v) is {"Int": int, "Bool": bool}.get(t, str),
                        f"{k}.{key} expects {t}",
                        "TYP012",
                    )
                    if t == "Route":
                        require(v in self.states, f"unknown route {v}")
                    if t == "Color":
                        require(
                            v in p.palette or v in p.palette.values(), "unknown color"
                        )
                    if t == "Asset":
                        require(v in p.assets, f"unknown asset {v}")
                bindings = args.get("slots", {})
                require(
                    set(bindings) == set(c.get("slots", [])),
                    f"unknown or missing slots for {k}",
                    "TYP013",
                )
                passed = {key: (v, scope, slots, p.file) for key, v in bindings.items()}
                old = p.file
                p.file = p.origins["components", k]
                local = {
                    key: scope[key]
                    for key in ("app", "page", "data", "viewport", "theme")
                } | {"props": props}
                out.extend(self.expand(c["body"], local, passed, depth + 1))
                p.file = old
                p.trace.pop()
                continue
            require(k in STANDARD, f"unknown component {k}")
            fields(
                args,
                STYLE
                + " "
                + EXTRAS.get(k, "text" if k in TEXT else "")
                + (" children" if k in CONTAINERS else ""),
            )
            node = {"kind": k, "source": p.file, "trace": p.trace.copy()}
            node.update(
                {
                    key: self.prop(v, scope)
                    for key, v in args.items()
                    if key != "children"
                }
            )
            if k in CONTAINERS:
                node["children"] = self.expand(
                    args["children"], scope, slots, depth + 1
                )
                require(node["children"], f"empty {k}")
            if k in NAV:
                self.nav(node)
            out.append(node)
        return out

    def nav(self, node):
        p = self.p
        k = node["kind"]
        keys = self.state["keys"]
        if k in ("Navigation", "Menu"):
            require(keys, "no navigation edges")
            require(
                "active" not in node or node["active"] in keys, "unknown active key"
            )
            node["items"] = [
                f"[{key}] {p.pages[r]['title']}" for key, r in keys.items()
            ]
            for key, target in keys.items():
                self.links.append({"from": p.route, "key": key, **destination(target)})
            return
        seq = self.state["sequence"]
        if k == "Breadcrumb":
            node["text"] = " / ".join(
                p.pages[self.path[seq[:n]]]["title"] for n in range(1, len(seq) + 1)
            )
        elif k == "Back":
            require(len(seq) > 1, "Back requires a parent")
            node["text"] = node.get("text", "Backspace to return")
            self.links.append(
                {
                    "from": p.route,
                    "kind": "HostAction",
                    "target": "action:backspace",
                    "parent": self.path[seq[:-1]],
                }
            )
        else:
            target = node["to"]
            dest = destination(target)
            if dest["kind"] == "LocalRoute":
                require(
                    target in keys.values(),
                    f"{target} needs an outgoing route key on {p.route}",
                    "NAV002",
                )
                key = next(key for key, r in keys.items() if r == target)
                dest["key"] = key
                node["text"] = f"[{key}] " + node.get("text", p.pages[target]["title"])
            else:
                node["text"] = node.get("text", "External") + " ↗ " + target
            self.links.append({"from": p.route, "name": node["text"], **dest})
