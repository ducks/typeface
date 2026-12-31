"""Build a local, operator-pinned map from known example releases."""

import json
import shutil
from pathlib import Path

from hypertype_core.cli import navigate
from hypertype_core.reader import digest, load

root = Path("target/offline")
root.mkdir(parents=True, exist_ok=True)
mapping = {}
for app, target in [
    ("directory", "start"),
    ("placeville", "ttps://placeville.example/"),
    ("portfolio", "ttps://portfolio.example/"),
    ("catalogue", "ttps://typeface.example/catalogue"),
]:
    src = Path("examples") / app / "dist"
    folder = root / app
    folder.mkdir(exist_ok=True)
    for old, new in [
        (app + ".ttf", "application.ttf"),
        ("release.json", "release.json"),
        ("application.manifest.json", "application.manifest.json"),
    ]:
        shutil.copyfile(src / old, folder / new)
    m = load(folder / "application.ttf", folder / "release.json")["semantics"]
    mapping[target] = dict(
        id="moist/" + app,
        directory=app,
        pin=digest((folder / "release.json").read_bytes()),
    )
path = root / "map.json"
path.write_text(json.dumps(mapping, indent=2))
log = navigate(
    path,
    [
        "ttps://portfolio.example/",
        "/projects",
        "back",
        "back",
        "ttps://placeville.example/",
        "back",
        "ttps://typeface.example/catalogue",
    ],
)
assert [s["sequence"] for s in log] == ["@", "@", "@p", "@", "@", "@", "@", "@"]
print([(s["application"], s["sequence"]) for s in log])
