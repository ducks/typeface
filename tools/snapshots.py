"""Compare exact geometry, ignoring licensing metadata and XML whitespace."""

from pathlib import Path
from xml.etree import ElementTree as ET

GOLD = Path("docs/specimens")


def shapes(path):
    root = ET.parse(path)
    return [
        (e.tag, e.attrib)
        for e in root.iter()
        if e.tag.rsplit("}", 1)[-1] in {"svg", "rect", "path", "g"}
    ]


for project, route, theme, filename in [
    ("portfolio", "home", "dark", "portfolio-dark"),
    ("portfolio", "home", "light", "portfolio-light"),
    ("catalogue", "art", "dark", "catalogue"),
    ("directory", "home", "dark", "directory"),
    ("placeville", "home", "ivory", "placeville"),
]:
    root = Path("examples") / project / "dist"
    variant = ("gruvbox-" if theme != "ivory" else "") + theme + "-desktop"
    measured = shapes(root / "specimens" / variant / (route + ".svg"))
    expected = shapes(GOLD / (filename + ".svg"))
    assert len(measured) == len(expected), f"{filename}: shape count changed"
    for i, (actual, reference) in enumerate(zip(measured, expected, strict=True)):
        assert actual == reference, (
            f"{filename} geometry or color changed at element {i}"
        )
    print(filename, len(measured), "SVG elements match")
