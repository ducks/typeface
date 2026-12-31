"""Read one scene bundle and a static TTF from stdin. Emit sfnt on stdout."""

import io
import json
import sys
from html import escape
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontwriter import serialize

# Bound expansion of user-configured TrueType assets.
if sys.platform.startswith("linux"):
    import resource

    for limit, cap in [(resource.RLIMIT_AS, 768 << 20), (resource.RLIMIT_CPU, 120)]:
        soft, hard = resource.getrlimit(limit)
        if soft == resource.RLIM_INFINITY or soft > cap:
            resource.setrlimit(limit, (cap, hard))

job = json.loads(sys.stdin.buffer.readline())
source = TTFont(io.BytesIO(sys.stdin.buffer.read()))
source_set = source.getGlyphSet()
mapping = source.getBestCmap()
meta = job["meta"]
states = meta["states"]
ids = {s["route"]: f"screen{i}" for i, s in enumerate(states)}
w, h = meta["width"] * 8, meta["height"] * 8
theme = meta["theme"]
colors = (
    ["#282828", "#ebdbb2", "#fe8019"]
    if theme == "dark"
    else ["#fbf1c7", "#3c3836", "#af3a03"]
)
glyphs = {}
metrics = {}
layers = {}
cmap = {64: "screen0"}
paths = {}


def put(name, pen, advance=0):
    g = pen.glyph()
    g.recalcBounds(glyphs)
    if (
        len(g.coordinates if not g.isComposite() else g.getCoordinates(glyphs)[0])
        > 60000
    ):
        raise ValueError(f"{name} exceeds point budget")
    glyphs[name] = g
    metrics[name] = (advance, g.xMin)


def rect(width, height):
    name = f"box{width}_{height}"
    if name not in glyphs:
        pen = TTGlyphPen(None)
        pen.moveTo((0, 0))
        for p in [(0, height), (width, height), (width, 0)]:
            pen.lineTo(p)
        pen.closePath()
        put(name, pen)
    return name


def letter(ch, size):
    name = f"c{ord(ch)}_{size}"
    if name not in glyphs:
        if len(glyphs) > 30000:
            raise ValueError("glyph budget exceeded")
        original = source_set[mapping[ord(ch)]]
        scale = size / source["head"].unitsPerEm
        pen = TTGlyphPen(None)
        # Flatten trusted static source composites before applying size.
        from fontTools.pens.recordingPen import DecomposingRecordingPen

        recording = DecomposingRecordingPen(source_set)
        original.draw(recording)
        recording.replay(TransformPen(pen, (scale, 0, 0, scale, 0, 0)))
        put(name, pen, round(original.width * scale))
    return name


def composite(name, parts):
    pen = TTGlyphPen(glyphs)
    for child, x, y in parts:
        pen.addComponent(child, (1, 0, 0, 1, x, y))
    put(name, pen, w)
    g = glyphs[name]
    if g.xMin < 0 or g.yMin < 0 or g.xMax > w or g.yMax > h:
        raise ValueError(f"{name}: ink outside viewport")


def write(name, body):
    p = Path(job["stage"]) / name
    if p.is_symlink():
        raise ValueError("refusing symlink")
    import tempfile

    with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as tmp:
        tmp.write(body.encode())
    Path(tmp.name).replace(p)
    p.chmod(0o644)


def export(route, scene, groups):
    title = escape(meta["application"] + " / " + route)
    text = "\n".join(scene["lines"]) + "\n"
    notice = "\n".join(source["name"].getDebugName(n) or "" for n in (0, 13))
    notice = "".join(ch for ch in notice if ch.isprintable() or ch == "\n")
    notice = "\n".join(line.rstrip() for line in notice.splitlines())
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w // 8}" height="{h // 8}" viewBox="0 0 {w} {h}" role="img"><title>{title}</title><desc>{escape(text)}</desc>',
        f"<metadata>{escape(notice)}</metadata>",
        f'<rect width="{w}" height="{h}" fill="{colors[0]}"/>',
        f'<g transform="translate(0 {h}) scale(1 -1)">',
    ]
    for index, parts in enumerate(groups, 1):
        svg.append(f'<g fill="{colors[index]}">')
        for name, x, y in parts:
            if name not in paths:
                pen = SVGPathPen(None)
                glyphs[name].draw(pen, glyphs)
                paths[name] = pen.getCommands()
            svg.append(f'<path transform="translate({x} {y})" d="{paths[name]}"/>')
        svg.append("</g>")
    svg.append("</g></svg>")
    bases = [f"{route}-{theme}"]
    if route == states[0]["route"] and (job["build"] or len(job["selection"]) == 1):
        bases.append("specimen")
    for base in bases:
        write(base + ".svg", "\n".join(svg))
        write(base + ".txt", text)


put(".notdef", TTGlyphPen(None), 0)
bg = rect(w, h)
for code in range(32, 127):
    if code != 64:
        cmap[code] = letter(chr(code), 192)
for route, scene in job["scenes"].items():
    if not job["build"] and route not in job["selection"]:
        continue
    base = ids[route]
    groups = [[], []]
    for m in scene["marks"]:
        box = m["width"] > 0
        child = rect(m["width"], m["size"]) if box else letter(m["ch"], m["size"])
        groups[int(m["accent"])].append(
            (child, m["x"], h - m["y"] - (m["size"] if box else 0))
        )
    composite(base, groups[0] + groups[1])
    layers[base] = [(bg, 0)]
    for index, parts in enumerate(groups, 1):
        if parts:
            name = base + "ink" + str(index)
            composite(name, parts)
            layers[base].append((name, index))
    if route in job["selection"]:
        export(route, scene, groups)
if not job["build"]:
    sys.exit(0)

sys.stdout.buffer.write(
    serialize(
        meta,
        ids,
        glyphs,
        metrics,
        cmap,
        layers,
        colors,
        source["name"].getDebugName(0) or "",
        source["name"].getDebugName(13) or "",
    )
)
