"""Publish the Markdown section bodies verbatim to navigable fonts and conventional formats."""

import json
import shutil
import subprocess
from pathlib import Path

from hypertype_core.cli import render
from hypertype_core.reader import load
from tools.validate import validate

for md in sorted(Path("docs/research").glob("HT-*.md")):
    slug = md.stem.lower()
    root = Path("target/reports") / slug
    root.mkdir(parents=True, exist_ok=True)
    title, *sections = md.read_text().strip().split("\n## ")
    title = title.strip("# \n")
    config = (
        Path("library/starter.toml")
        .read_text()
        .split("[components.")[0]
        .replace("portfolio", slug)
        .replace("Typeset Demo", md.stem.replace("-", " "))
        .replace("My first font", title)
        .replace("0.2.0", "0.3.0")
    )
    config += (
        '[pages.home]\ntitle="Contents"\nbody=[{kind="Stack",padding=40,gap=18,children=[{kind="Label",text="'
        + md.stem
        + '    /    MOIST RESEARCH",color="accent"},{kind="Heading",size=30,text="$page.title"},{kind="Text",text="'
        + title
        + '"},{kind="Navigation"}]}]\n'
    )
    for i, _s in enumerate(sections, 1):
        config += f'keys.{i}="section-{i}"\n'
    for i, s in enumerate(sections, 1):
        name, body = s.strip().split("\n\n", 1)
        config += f'[pages.section-{i}]\ntitle="{name}"\nbody=[{{kind="Stack",padding=40,gap=20,children=[{{kind="Label",text="{md.stem}    /    {i}",color="accent"}},{{kind="Heading",text="$page.title"}},{{kind="Divider"}},{{kind="Text",size=21,text={json.dumps(body)}}},{{kind="Back"}}]}}]\n'
    (root / "typeface.toml").write_text(config)
    subprocess.run(
        [Path("target/debug/typeface").resolve(), "build"], cwd=root, check=True
    )
    dist = root / "dist"
    font = dist / (slug + ".ttf")
    validate(font)
    m = load(font, dist / "release.json")["semantics"]
    assert all(s.strip().split("\n\n", 1)[1] in render(m, None) for s in sections)
    shutil.copyfile(md, dist / md.name)
    (dist / (slug + ".html")).write_text(render(m, None, True))
    (dist / (slug + ".txt")).write_text(render(m, None))
