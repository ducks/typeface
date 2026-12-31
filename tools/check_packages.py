"""Run the independent conformance harness against fresh compiler output as well."""

import json
import subprocess
from pathlib import Path

from hypertype_core.reader import load

paths = []
expected = []
roles = set()
for root in sorted(Path("examples").glob("*/dist/releases/*")):
    font = root / "application.ttf"
    env = root / "release.json"
    doc = root / "application.manifest.json"
    item = load(font, env)
    assert item["diagnostic"] == "unsigned"
    m = item["semantics"]
    assert m["variant"] == root.name
    for page in m["routes"]:
        roles.update(n["role"] for n in page["content"])
    paths.append([str(font), str(env), str(doc), {}])
    expected.append(item)
assert len(paths) >= 11
assert roles == {
    "heading",
    "label",
    "control",
    "table",
    "paragraph",
    "image",
    "list",
}, roles
observed = json.loads(
    subprocess.check_output(
        ["node", "tools/reader.mjs"], input=json.dumps(paths).encode()
    )
)
assert observed == expected
print(len(paths), "fresh packages agree on both readers, roles", sorted(roles))
