"""Read only explicitly selected files. Map roots and publisher pins are user inputs."""

import argparse
import json
import re
import sys
from html import escape
from pathlib import Path

from .reader import (
    check,
    classify,
    digest,
    load,
    parse,
    read,
    recover,
    result,
    validate,
)


def render(m, route, html=False):
    pages = [r for r in m["routes"] if route in (None, r["id"])]
    check(pages, "route")
    if not html:
        return "\n".join(
            "\n".join(
                n.get("items")
                or ["\t".join(row) for row in n.get("rows", [])]
                or [n.get("text", "")]
            )
            for r in pages
            for n in r["content"]
        )
    body = [
        f'<!doctype html><html lang="{m["language"]}"><meta charset="utf-8"><title>{escape(m["name"])}</title><h1>{escape(m["name"])}</h1>'
    ]
    for r in pages:
        body.append("<section><h2>" + escape(r["title"]) + "</h2>")
        for n in r["content"]:
            role = n["role"]
            text = escape(n.get("text", ""))
            if role == "table":
                body.append(
                    "<table>"
                    + "".join(
                        "<tr>"
                        + "".join("<td>" + escape(v) + "</td>" for v in row)
                        + "</tr>"
                        for row in n["rows"]
                    )
                    + "</table>"
                )
            elif role == "list":
                body.append(
                    "<ul>"
                    + "".join("<li>" + escape(v) + "</li>" for v in n["items"])
                    + "</ul>"
                )
            elif role == "image":
                body.append('<p role="img" aria-label="' + text + '">' + text + "</p>")
            elif role == "heading":
                body.append("<h3>" + text + "</h3>")
            else:
                body.append("<p>" + text + "</p>")
        body.append('<nav aria-label="Destination descriptions"><ul>')
        for d in m["destinations"]:
            if d["from"] == r["id"]:
                body.append("<li>" + escape(d["name"] + " — " + d["target"]) + "</li>")
        body.append("</ul></nav></section>")
    return "\n".join(body) + "</html>"


def navigate(path, steps):
    mapping = parse(read(path, 65536))
    check(
        isinstance(mapping, dict) and len(mapping) <= 128 and len(steps) <= 128, "map"
    )
    history = []
    log = []

    def enter(target):
        item = mapping.get(target)
        check(
            isinstance(item, dict)
            and isinstance(item.get("directory"), str)
            and re.fullmatch("[a-z0-9-]+", item["directory"]),
            "map",
        )
        root = path.parent / item["directory"]
        check(not root.is_symlink(), "map")
        release = read(root / "release.json", 4096)
        check(digest(release) == item.get("pin"), "map-pin")
        doc = recover(
            read(root / "application.ttf", 64 << 20),
            release,
            read(root / "application.manifest.json"),
        )["semantics"]
        check(doc["publisher"] + "/" + doc["application"] == item.get("id"), "map-id")
        return doc, doc["entry"]["route"]

    doc, page = enter("start")
    for step in [None, *steps]:
        if step == "back":
            check(history, "history")
            doc, page = history.pop()
        elif step:
            history.append((doc, page))
            if step.startswith("/"):
                page = step
            else:
                check(step in log[-1]["links"], "link")
                doc, page = enter(step)
        seq = {r["id"]: r["sequence"] for r in doc["routes"]}
        check(page in seq, "route")
        log.append(
            dict(
                application=doc["application"],
                route=page,
                sequence=seq[page],
                links=[
                    d["target"]
                    for d in doc["destinations"]
                    if d["from"] == page and d["kind"] == "ExternalApplication"
                ],
            )
        )
    return log


def main():
    parser = argparse.ArgumentParser(prog="hypertype")
    commands = parser.add_subparsers(dest="command", required=True)
    for cmd in [
        "inspect",
        "routes",
        "text",
        "html",
        "destinations",
        "validate",
        "verify",
        "navigate",
    ]:
        p = commands.add_parser(cmd)
        p.add_argument("path", type=Path)
        if cmd == "navigate":
            p.add_argument("steps", nargs="*")
        elif cmd != "validate":
            p.add_argument("--manifest", type=Path, required=cmd == "verify")
            p.add_argument("--trust", metavar="PUBLISHER=PUBLIC_KEY_HEX")
            if cmd in ("text", "html"):
                p.add_argument("--route")
    args = parser.parse_args()
    cmd = args.command

    def run():
        if cmd == "navigate":
            return navigate(args.path, args.steps)
        if cmd == "validate":
            m = parse(read(args.path))
            return result("unverified", "document", m, validate(m))
        pins = {}
        if args.trust:
            check(re.fullmatch("[a-z0-9-]+=[a-f0-9]{64}", args.trust), "pin")
            pub, key = args.trust.split("=")
            pins[pub] = key
        r = load(args.path, args.manifest, pins)
        m = r["semantics"]
        if cmd in ("verify", "inspect"):
            return r
        check(m is not None, "absent")
        if cmd in ("text", "html"):
            return render(m, args.route, cmd == "html")
        return m[cmd]

    answer = classify(run)
    if isinstance(answer, str):
        # Do not interpret terminal control strings embedded in text or metadata.
        print(re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]", "�", answer))
    else:
        print(json.dumps(answer, indent=2))
    if isinstance(answer, dict) and (
        answer["status"] in ("invalid", "unsupported")
        or (
            cmd == "verify"
            and (
                answer["diagnostic"] == "unknown-publisher"
                or (args.trust and answer["status"] != "verified")
            )
        )
    ):
        sys.exit(1)
