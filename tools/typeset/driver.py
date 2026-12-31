"""The Rust parent validates the route tree before composition and verifies the staged font."""

import json
import re
import sys
import time
from html import escape
from pathlib import Path

from components import Resolver, validate_defs
from emit import Writer, load_assets
from layout import Layout
from project import LIB, Project, digest, require


def encode(obj):
    return json.dumps(
        obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def site(p, writer, states, semantics):
    markup = [
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>'
        + escape(p.config["name"])
        + "</title>",
        f"<style>body{{margin:3em auto;max-width:{p.w}px;font:16px system-ui;background:{writer.bg};color:{p.palette['foreground']}}}a{{color:inherit;margin-right:1em}}a:hover,a:focus{{color:{p.palette['accent']}}}img{{width:100%;display:block}}pre{{white-space:pre-wrap}}</style><h1>"
        + escape(p.config["name"])
        + "</h1><nav>",
    ]
    for s in states:
        route = s["route"]
        name = route.replace("/", "_")
        markup.append(f'<a href="#{name}">{escape(p.pages[route]["title"])}</a>')
    markup.append("</nav>")
    for s in states:
        route = s["route"]
        name = route.replace("/", "_")
        markup.append(
            f'<section id="{name}"><h2>{s["sequence"]} · {escape(p.pages[route]["title"])}</h2><img src="specimens/{p.variant}/{name}.svg" alt=""><details><summary>Read text</summary><pre>{escape(semantics[route]["text"])}</pre></details></section>'
        )
    writer.write("index.html", "\n".join(markup) + "</html>")


def compile_project(p):
    opts = p.options
    mode = opts["mode"]
    out = Path(sys.argv[2])
    start = time.perf_counter()
    request = p.load()
    validate_defs(p)
    parse = time.perf_counter() - start
    print(encode(request), flush=True)
    p.sent = True
    raw = sys.stdin.buffer.read()
    if not raw:
        sys.exit(1)
    states = json.loads(raw)
    if mode == "graph":
        return {}
    c = p.config
    fonts = load_assets(p)
    theme = p.theme.removeprefix("gruvbox-")
    suffix = (
        theme
        if p.viewport == c["viewport"]
        else (p.viewport if p.theme == c["theme"] else theme + "-" + p.viewport)
    )
    p.variant = p.theme + "-" + p.viewport
    resolver = Resolver(p, states)
    layout = Layout(p, fonts)
    writer = Writer(p, fonts, states, out)
    timings = {
        "parse": parse,
        "resolution": 0,
        "layout": 0,
        "glyphs": 0,
        "serialization": 0,
    }
    cache = LIB / "cache"
    cache.mkdir(exist_ok=True)
    caching = mode in ("bench", "dev")
    retained = set()
    context = encode([opts["version"], p.w, p.h, p.palette, p.provenance])
    semantics = {}
    hits = 0
    count = 0
    semantic_bytes = 0
    selection = opts["route"] or c["entry"]
    require(selection == "*" or selection in p.pages, "unknown selected route")
    for s in states:
        route = s["route"]
        then = time.perf_counter()
        root = resolver.resolve(route)
        timings["resolution"] += time.perf_counter() - then
        then = time.perf_counter()
        key = digest((context + encode(root)).encode())
        path = cache / key
        retained.add(key)
        if caching and path.exists():
            scene = json.loads(path.read_bytes())
            hits += 1
        else:
            scene = layout.resolve(root)
            if caching:
                path.write_text(encode(scene))
        count += len(scene["marks"])
        require(count <= 220000, "application exceeds 220000 marks")
        semantics[route] = {
            "title": p.pages[route]["title"],
            "text": "\n".join(scene["lines"]),
            "components": scene["boxes"],
            "content": scene["content"],
            "scene_key": key,
        }
        semantic_bytes += len(encode(semantics[route]).encode())
        require(semantic_bytes <= 6 << 20, "semantic metadata exceeds 6 MiB")
        timings["layout"] += time.perf_counter() - then
        then = time.perf_counter()
        export = mode in ("build", "dev", "preview") or (
            mode == "export" and selection in ("*", route)
        )
        writer.screen(route, scene, export)
        timings["glyphs"] += time.perf_counter() - then
    if caching:
        for old in cache.iterdir():
            if old.name not in retained:
                old.unlink()
    unused = sorted(
        k
        for k in p.defs["components"].keys() - resolver.used
        if not p.origins["components", k].startswith("@gpd/")
    )
    if unused:
        warning = {
            "severity": "warning",
            "code": "TYP101",
            "message": "unused components: " + ", ".join(unused),
        }
        require(not opts["strict"], warning["message"], "TYP101")
        print(
            encode(warning)
            if opts["machine"]
            else "warning[TYP101] " + warning["message"],
            file=sys.stderr,
        )
    if mode == "check":
        return {}
    if mode in ("build", "dev", "preview") or selection == "*":
        site(p, writer, states, semantics)
    report = {
        "variant": p.variant,
        "cache_hits": hits,
        "routes": len(states),
        "marks": count,
    }
    if mode not in ("export", "preview"):
        family = c["family"] + " " + suffix.replace("-", " ").title()
        require(
            len(family) <= 50 and re.fullmatch("[A-Za-z0-9 ]+", family),
            "invalid variant family",
        )
        meta = {
            "schema_version": 1,
            "id": c["slug"],
            "publisher": c.get("publisher", "local"),
            "application": c["name"],
            "family": family,
            "version": c["version"],
            "compiler": opts["version"],
            "entry": {"route": c["entry"], "sequence": "@"},
            "route_count": len(states),
            "state_count": len(states),
            "states": states,
            "semantics": semantics,
            "destinations": resolver.links,
            "features": ["rlig"] if len(states) > 1 else [],
            "capabilities": ["local-navigation", "semantic-text", "color"],
            "compatibility": {
                "direction": "ltr",
                "run": "single",
                "external": "host required",
            },
            "assets": p.provenance,
            "dependencies": p.inputs,
            "themes": sorted(c["themes"]),
            "theme": p.theme,
            "tokens": p.tokens,
            "viewports": c["viewports"],
            "viewport": p.viewport,
            "width": p.w,
            "height": p.h,
        }
        require(len(json.dumps(meta).encode()) < 8 << 20, "metadata exceeds 8 MiB")
        then = time.perf_counter()
        data = writer.font(meta)
        timings["serialization"] += time.perf_counter() - then
        report["font"] = c["slug"] + "-" + suffix + ".ttf"
        (out / report["font"]).write_bytes(data)
        if p.theme == c["theme"] and p.viewport == c["viewport"]:
            (out / (c["slug"] + ".ttf")).write_bytes(data)
        writer.write("manifest.json", encode(meta))
        writer.write(f"manifests/{p.variant}.json", encode(meta))
        writer.write("routes.json", encode(states))
    report["ms"] = {k: round(v * 1000, 3) for k, v in timings.items()}
    return report


def main():
    if sys.platform.startswith("linux"):
        import resource

        for limit, cap in [
            (resource.RLIMIT_AS, 1100 << 20),
            (resource.RLIMIT_CPU, 120),
            (resource.RLIMIT_FSIZE, 64 << 20),
        ]:
            soft, hard = resource.getrlimit(limit)
            if soft == resource.RLIM_INFINITY or soft > cap:
                resource.setrlimit(limit, (cap, hard))
    p = Project(json.loads(sys.argv[3]))
    try:
        print(encode(compile_project(p)))
    except Exception as e:  # noqa: BLE001 - serialize all backend failures at the CLI boundary
        d = p.diagnostic(e)
        message = (
            encode(d)
            if p.options["machine"]
            else f"error[{d['code']}] {d['file']}:{d['line']}:{d['column']} {d['route']} {' > '.join(d['trace'])} {d['message']}"
        )
        # The first frame requests route lowering. Later failures use plain diagnostics.
        print(message if getattr(p, "sent", False) else encode({"error": message}))
        sys.exit(1)
