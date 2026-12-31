"""Offline Hypertype 0.1. No compiler, URL handlers or font execution."""

import hashlib
import json
import re
import struct
from functools import lru_cache
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from jsonschema import Draft202012Validator

LIMIT = 8 << 20
CAPS = {
    "local",
    "semantics",
    "color",
    "applications",
    "resources",
    "clipboard",
    "editing",
}


class Failure(ValueError):
    pass


def check(ok, code):
    if not ok:
        raise Failure(code)


def read(path, limit=LIMIT):
    path = Path(path)
    check(not path.is_symlink() and path.is_file(), "missing")
    with path.open("rb") as f:
        b = f.read(limit + 1)
    check(len(b) <= limit, "size")
    return b


def digest(b):
    return "sha256:" + hashlib.sha256(b).hexdigest()


def pairs(items):
    obj = dict(items)
    check(len(obj) == len(items), "duplicate")
    return obj


def bad(_):
    raise Failure("encoding")


def parse(b):
    check(len(b) <= LIMIT, "size")
    try:
        s = b.decode("utf8")
        check(
            s.count('"') <= 600000 and sum(s.count(x) for x in "[{") <= 120000, "size"
        )
        obj = json.loads(
            s,
            object_pairs_hook=pairs,
            parse_constant=bad,
            parse_float=bad,
            parse_int=bad,
        )

        def walk(x, depth):
            check(
                depth < 32 or (depth == 32 and not isinstance(x, (dict, list))), "size"
            )
            if isinstance(x, str):
                x.encode("utf8")
            if isinstance(x, list):
                for v in x:
                    walk(v, depth + 1)
            if isinstance(x, dict):
                for k, v in x.items():
                    walk(k, depth + 1)
                    walk(v, depth + 1)

        walk(obj, 0)
        return obj
    except (UnicodeError, json.JSONDecodeError, RecursionError) as e:
        raise Failure("encoding") from e


@lru_cache
def schema(kind):
    import pkgutil

    if __package__ and hasattr(__loader__, "archive"):
        raw = pkgutil.get_data(__package__, "schemas/" + kind + ".json")
    else:
        raw = (
            Path(__file__).resolve().parents[1]
            / "spec/hypertype/schemas"
            / (kind + ".json")
        ).read_bytes()
    return Draft202012Validator(json.loads(raw))


def structural(m, kind):
    check(isinstance(m, dict) and "spec" in m, "schema")
    check(m["spec"] == "0.1", "version")
    if kind == "release" and "transform" in m:
        check(m["transform"] == "ots-9.2.0", "transform")
    check(schema(kind).is_valid(m), "schema")
    for key in (
        ("key", "signature", "artifact", "manifest", "parent")
        if kind == "release"
        else ("publisher", "application", "variant", "language", "release", "name")
    ):
        check("\n" not in m.get(key, ""), "schema")


def validate(m):
    structural(m, "manifest")
    check(
        not (set(m["required"]) - {"local", "semantics"})
        and not (set(m["features"]) - {"rlig"}),
        "required",
    )
    check(
        set(m["required"]) == {"local", "semantics"}
        and not set(m["optional"]).intersection(m["required"]),
        "capability",
    )
    for a in [*m["variants"], *m["optional"]]:
        check("\n" not in a, "schema")
    check(
        len(set(m["variants"])) == len(m["variants"]) and m["variant"] in m["variants"],
        "variant",
    )
    routes = {r["id"]: r["sequence"] for r in m["routes"]}
    seqs = set(routes.values())
    check(len(routes) == len(seqs) == len(m["routes"]), "duplicate")
    check(routes.get(m["entry"]["route"]) == "@", "entry")
    check(("rlig" in m["features"]) == (len(routes) > 1), "feature")
    for r, seq in routes.items():
        check(
            re.fullmatch(r"/(?:[a-z0-9][a-z0-9-]*(?:/[a-z0-9][a-z0-9-]*)*)?", r)
            and re.fullmatch("@[0-9a-z]{0,8}", seq)
            and (seq == "@" or seq[:-1] in seqs),
            "route",
        )
    for r in m["routes"]:
        for n in r["content"]:
            if n["role"] == "table":
                check(len({len(row) for row in n["rows"]}) == 1, "table")
    for d in m["destinations"]:
        k, t = d["kind"], d["target"]
        check(d["from"] in routes, "destination")
        if k == "LocalRoute":
            check(t in routes, "destination")
            continue
        if k == "HostAction":
            check(t in ("action:copy", "action:backspace"), "action")
            cap = "clipboard" if t == "action:copy" else "editing"
        else:
            app = k == "ExternalApplication"
            cap = "applications" if app else "resources"
            prefix = "ttps://" if app else "https://"
            host, _, path = t.removeprefix(prefix).partition("/")
            check(
                t.startswith(prefix)
                and all(
                    re.fullmatch("[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                    for label in host.split(".")
                )
                and re.fullmatch(r"[A-Za-z0-9_./~-]*", path)
                and ".." not in path
                and "//" not in t[len(prefix) :]
                and "." not in path.split("/"),
                "destination",
            )
        check(cap in m["optional"], "capability")
    return sorted(set(m["optional"]) - CAPS)


def extract(data):
    check(len(data) <= 64 << 20, "size")
    check(len(data) >= 12 and data[:4] == b"\0\1\0\0", "font")
    count = struct.unpack_from(">H", data, 4)[0]
    end = 12 + 16 * count
    check(1 <= count <= 128 and end <= len(data), "font")
    tables = {}
    for i in range(count):
        name, _, pos, size = struct.unpack_from(">4sIII", data, 12 + 16 * i)
        check(
            name not in tables
            and end <= pos
            and pos % 4 == 0
            and pos + size <= len(data),
            "font",
        )
        tables[name] = (pos, pos + size)
    for a, b in sorted(tables.values()):
        check(a >= end, "font")
        end = b
    check(
        {b"head", b"maxp", b"cmap", b"glyf", b"loca", b"hmtx", b"hhea"}
        <= tables.keys(),
        "font",
    )
    a, b = tables[b"head"]
    check(b - a >= 54 and data[a + 12 : a + 16] == b"\x5f\x0f\x3c\xf5", "font")
    if b"HYPT" in tables:
        a, b = tables[b"HYPT"]
        check(b - a <= LIMIT, "size")
        return data[a:b]
    return None


def signed_bytes(e):
    return (
        "Hypertype/0.1\n"
        + "\n".join(
            e.get(k, "-")
            for k in ["artifact", "manifest", "parent", "transform", "key"]
        )
        + "\n"
    ).encode("ascii")


def recover(data, release=None, detached=None, pins=None):
    raw = extract(data)
    status = "unverified"
    note = "embedded"
    if release is not None:
        check(len(release) <= 4096, "size")
        e = parse(release)
        structural(e, "release")
        check(e["artifact"] == digest(data), "artifact")
        check(detached is not None, "missing")
        check(e["manifest"] == digest(detached), "manifest")
        check(raw is None or raw == detached, "conflict")
        check(
            "parent" not in e or (e["parent"] != e["artifact"] and "signature" in e),
            "derivative",
        )
        raw = detached
        note = "unsigned"
    else:
        check(detached is None, "unbound")
    if raw is None:
        return result("visual-only", "absent")
    m = parse(raw)
    warnings = validate(m)
    if release is not None and "signature" in e:
        try:
            Ed25519PublicKey.from_public_bytes(bytes.fromhex(e["key"])).verify(
                bytes.fromhex(e["signature"]), signed_bytes(e)
            )
        except InvalidSignature as err:
            raise Failure("signature") from err
        if (pins or {}).get(m["publisher"]) == e["key"]:
            status = "verified"
            note = "publisher-derivative" if "parent" in e else "pinned"
        else:
            note = "unknown-publisher"
    return result(status, note, m, warnings)


def result(status, note, m=None, warnings=()):
    allowed = ["inspect"]
    if m:
        allowed += ["text", "routes", "destinations"]
    if status == "verified":
        allowed += ["local-map"]
    return dict(
        status=status,
        diagnostic=note,
        warnings=list(warnings),
        allowed=allowed,
        prohibited=["execute", "fetch", "install"],
        semantics=m,
    )


def classify(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except (Failure, OSError) as e:
        code = str(e) if isinstance(e, Failure) else "io"
        return result(
            "unsupported"
            if code in ("version", "required", "action", "transform")
            else "invalid",
            code,
        )


def load(font, envelope=None, pins=None):
    data = read(font, 64 << 20)
    if not envelope:
        return recover(data)
    path = Path(envelope)
    return recover(
        data, read(path, 4096), read(path.with_name("application.manifest.json")), pins
    )
