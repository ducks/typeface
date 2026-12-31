"""Materialize a single shared corpus. Compare both complete reader outputs to the oracle."""

import json
import shutil
import subprocess
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

from hypertype_core import reader as ht
from hypertype_core.derivative import sanitize
from tools.validate import shape

base = Path("spec/hypertype/fixtures")
root = base / "v01"


def file(name):
    return (root / name).read_bytes()


def encode(obj):
    return json.dumps(obj, separators=(",", ":")).encode()


def inputs(case):
    data = (base / case["font"]).read_bytes()
    raw = file("application.manifest.json")
    e = json.loads(file(case.get("envelope", "original") + ".json"))
    change = case.get("change")
    pins = {"moist": e["key"]} if case.get("trust") else {}
    if change == "font":
        data += b"!"
    if change == "badfont":
        data = b"bad"
    if change == "signature":
        e["signature"] = "00" * 64
    if change == "transform":
        e["transform"] = "other"
    if change in ("mismatch", "altered", "malformed"):
        raw = file(change + ".json")
    if change == "absent":
        raw = None
    if change == "oversized":
        raw = b" " * (ht.LIMIT + 1)
    if change == "invalidutf":
        raw = b"\xff"
    if change == "duplicate":
        raw = b'{"x":true,"x":false}'
    if change == "conflict":
        raw = file("altered.json")
    if "patch" in case:
        obj = json.loads(raw)
        key, value = case["patch"]
        keys = key.split(".")
        part = obj
        for token in keys[:-1]:
            part = part[int(token) if token.isdigit() else token]
        token = keys[-1]
        if value is None:
            del part[token]
        else:
            part[int(token) if token.isdigit() else token] = value
        if case["name"] == "copy":
            obj["optional"].append("clipboard")
        raw = encode(obj)
    if "envelope" in case:
        envelope = encode(e)
    elif change or "patch" in case:
        envelope = encode(
            dict(spec="0.1", artifact=ht.digest(data), manifest=ht.digest(raw))
        )
    else:
        envelope = raw = None
    if change == "unbound":
        envelope = None
    return data, envelope, raw, pins


def main():
    for folder in ("legacy", "v01"):
        for line in (base / (folder + ".sha256")).read_text().splitlines():
            h, name = line.split()
            assert ht.digest((base / folder / name).read_bytes()) == "sha256:" + h
        fonts = [
            hb.Font(hb.Face((base / folder / (name + ".ttf")).read_bytes()))
            for name in ["original", "sanitized"]
        ]
        for index, seq in enumerate(["@", "@i"], 1):
            assert shape(fonts[0], seq) == shape(fonts[1], seq) == [(index, 7680)]
    legacy = base / "legacy"
    assert (
        TTFont(legacy / "original.ttf").getTableData("TFAC")
        == (legacy / "embedded.json").read_bytes()
    )
    assert json.loads((legacy / "embedded.json").read_bytes()) == json.loads(
        (legacy / "detached.json").read_bytes()
    )
    assert "TFAC" not in TTFont(legacy / "sanitized.ttf")
    assert "HYPT" not in TTFont(root / "sanitized.ttf")
    assert file("sanitized.ttf") == (legacy / "sanitized.ttf").read_bytes()
    cases = json.loads((base / "cases.json").read_bytes())
    paths = []
    temp = Path("target/corpus")
    temp.mkdir(exist_ok=True, parents=True)
    for i, c in enumerate(cases):
        args = inputs(c)
        expected = c["expected"]
        if expected["semantics"]:
            expected["semantics"] = json.loads(
                args[2] or file("application.manifest.json")
            )
        observed = ht.classify(ht.recover, *args)
        assert observed == expected, (
            c["name"],
            observed["diagnostic"],
            expected["diagnostic"],
        )
        files = []
        for k, b in enumerate(args[:3]):
            p = temp / f"{i}-{k}"
            if b is not None:
                p.write_bytes(b)
            files.append(str(p) if b is not None else None)
        paths.append([*files, args[3]])
    other = json.loads(
        subprocess.check_output(["node", "tools/reader.mjs"], input=encode(paths))
    )
    assert len(other) == len(cases)
    for actual, c in zip(other, cases, strict=True):
        assert actual == c["expected"], (
            c["name"],
            actual["diagnostic"],
            c["expected"]["diagnostic"],
        )
    print(
        len(cases),
        "cases agree across Python and Node including semantic content and policy",
    )
    try:
        import ots

        exe = ots.OTS_SANITIZE
    except ImportError:
        exe = shutil.which("ots-sanitize")
    if subprocess.check_output([exe, "--version"]).strip() == b"ots 9.2.0":
        data, record, m = sanitize(*inputs(cases[1]), exe)
        assert data == file("sanitized.ttf") and m == cases[1]["expected"]["semantics"]
        print(record)
    else:
        print("Local transform requires OTS 9.2.0, frozen vectors still checked")


if __name__ == "__main__":
    main()
