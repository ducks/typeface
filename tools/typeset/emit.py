"""Local outline extraction, normalized shape allocation and shared publications."""

import io
import re
import xml.etree.ElementTree as ET
from html import escape

import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.pointInsidePen import PointInsidePen
from fontTools.pens.recordingPen import DecomposingRecordingPen, RecordingPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont
from fontwriter import serialize
from project import LIB, digest, fields, require


def shape_path(w, h, r):
    if not r:
        return f"M0 0H{w}V{h}H0Z"
    a = f"A{r} {r} 0 0 1 "
    return (
        f"M{r} 0H{w - r}{a}{w} {r}V{h - r}{a}{w - r} {h}H{r}{a}0 {h - r}V{r}{a}{r} 0Z"
    )


def evenodd(d, pen):
    """Orient simple nested subpaths for the nonzero TrueType fill rule."""
    recording = RecordingPen()
    parse_path(d, recording)
    contours = []
    for cmd, args in recording.value:
        if cmd == "moveTo":
            contours.append(RecordingPen())
        contours[-1].value.append((cmd, args))
    require(len(contours) <= 32, "too many even-odd contours")
    for contour in contours:
        point = contour.value[0][1][0]
        inside = PointInsidePen(None, point, evenOdd=True)
        for other in contours:
            if other is not contour:
                other.replay(inside)
        area = AreaPen()
        contour.replay(area)
        reverse = (area.value > 0) == inside.getResult()
        contour.replay(ReverseContourPen(pen) if reverse else pen)


def parse_svg(data):
    text = data.decode()
    require(
        "<!" not in text and "<?" not in text and "&" not in text,
        "active or unsupported SVG content",
        "SVG001",
    )
    root = ET.fromstring(text)

    def tag(e):
        return e.tag.removeprefix("{http://www.w3.org/2000/svg}")

    require(
        tag(root) == "svg" and 1 <= len(root) <= 64,
        "expected 1..64 SVG shapes",
        "SVG001",
    )
    fields(root.attrib, "viewBox fill width height")
    x, y, w, h = map(float, root.attrib["viewBox"].split())
    require(
        all(abs(t) <= 10000 for t in (x, y, w, h)) and min(w, h) >= 1, "invalid viewBox"
    )
    shapes = []
    for e in root:
        a = e.attrib
        require(
            not len(e) and tag(e) in ("path", "circle", "rect"),
            f"unsupported SVG element {tag(e)}",
            "SVG001",
        )
        color = a.get("fill", root.get("fill", "currentColor"))
        require(
            color == "currentColor" or re.fullmatch("#[0-9a-fA-F]{6}", color),
            "unsupported SVG paint",
            "SVG001",
        )
        if tag(e) == "path":
            fields(a, "d fill fill-rule")
            d = a["d"]
            require(
                a.get("fill-rule", "nonzero") in ("nonzero", "evenodd"),
                "invalid fill rule",
            )
        elif tag(e) == "circle":
            fields(a, "cx cy r fill")
            cx, cy, r = [float(a[i]) for i in ("cx", "cy", "r")]
            require(0 < r <= 10000, "invalid radius")
            d = f"M{cx - r} {cy}A{r} {r} 0 1 1 {cx + r} {cy}A{r} {r} 0 1 1 {cx - r} {cy}Z"
        else:
            fields(a, "x y width height fill")
            left, t = float(a.get("x", 0)), float(a.get("y", 0))
            rw, rh = float(a["width"]), float(a["height"])
            require(min(rw, rh) > 0, "invalid SVG rect")
            d = f"M{left} {t}h{rw}v{rh}h{-rw}Z"
        validate_path(d)
        shapes.append((color, d, a.get("fill-rule") == "evenodd"))
    return (x, y, w, h), shapes


def validate_path(d):
    require(
        len(d) <= 8192
        and re.fullmatch(r"[MmZzLlHhVvCcSsQqTtAa0-9.,+\s-]+", d)
        and d.strip().endswith(("Z", "z")),
        "expected a closed SVG path",
        "SVG002",
    )
    numbers = re.findall(r"[-+]?(?:\d*\.\d+|\d+)", d)
    require(
        len(numbers) <= 2048 and all(abs(float(x)) <= 10000 for x in numbers),
        "path budget exceeded",
        "SVG002",
    )


def load_assets(p):
    p.assets = {}
    p.provenance = []
    fonts = {}
    for name, spec in p.config.get("assets", {}).items():
        fields(spec, "path license")
        path = spec["path"]
        if path.startswith("$"):
            path = p.token(path[1:])
        require(path.endswith(".svg"), "only SVG vector images supported")
        require(
            isinstance(spec["license"], str) and spec["license"].strip(),
            "missing SVG license",
        )
        data = p.read(path, 128 << 10)
        p.assets[name] = parse_svg(data)
        p.provenance.append(
            {
                "id": name,
                "path": path,
                "license": spec["license"],
                "sha256": digest(data),
            }
        )
    defaults = {
        "sans-400": "DejaVuSans.ttf",
        "sans-700": "DejaVuSans-Bold.ttf",
        "mono-400": "DejaVuSansMono.ttf",
    }
    for key, spec in (defaults | p.config.get("fonts", {})).items():
        if isinstance(spec, str):
            require(
                key in defaults and spec == defaults[key],
                "custom fonts need a path and license",
            )
            path = spec
            data = (LIB / path).read_bytes()
            license_label = "DejaVu"
        else:
            fields(spec, "path license")
            path = spec["path"]
            data = p.read(path, 8 << 20)
            license_label = spec["license"]
        require(
            re.fullmatch("[a-z0-9-]+-(400|700)", key) and license_label,
            "expected family-weight and license",
        )
        f = TTFont(io.BytesIO(data), checkChecksums=2)
        require(
            "glyf" in f and "fvar" not in f and f.flavor is None,
            "expected static TrueType outlines",
        )
        fonts[key] = {
            "tt": f,
            "set": f.getGlyphSet(),
            "em": f["head"].unitsPerEm,
            "map": f.getBestCmap(),
            "hb": hb.Font(hb.Face(data)),
        }
        p.provenance.append(
            {"id": key, "path": path, "license": license_label, "sha256": digest(data)}
        )
    return fonts


class Writer:
    def __init__(self, p, fonts, states, out):
        self.p = p
        self.fonts = fonts
        self.out = out
        self.w = p.w * 8
        self.h = p.h * 8
        self.output_bytes = 0
        self.glyphs = {}
        self.metrics = {}
        self.layers = {}
        self.memo = {}
        self.paths = {}
        self.reuse = {}
        self.colors = list(dict.fromkeys(p.palette.values()))
        self.bg = p.palette["background"]
        self.ids = {s["route"]: f"screen{i}" for i, s in enumerate(states)}
        self.put(".notdef", TTGlyphPen(None))
        self.background = self.outline(
            ("bg",), shape_path(self.w, self.h, 0), (1, 0, 0, -1, 0, self.h)
        )
        self.cmap = {64: "screen0"}
        f = fonts["sans-400"]["tt"]
        for code in range(32, 127):
            if code != 64:
                gid = f.getGlyphID(fonts["sans-400"]["map"][code])
                self.cmap[code] = self.letter("sans-400", gid, 192)
        self.notices = [
            "\n".join(
                dict.fromkeys(
                    f["tt"]["name"].getDebugName(i) or "" for f in fonts.values()
                )
            )
            for i in (0, 13)
        ]

    def put(self, name, pen, advance=0):
        require(len(self.glyphs) < 30000, "glyph budget exceeded")
        g = pen.glyph()
        g.recalcBounds(self.glyphs)
        require(
            all(
                -32000 <= getattr(g, k) <= 32000
                for k in ("xMin", "xMax", "yMin", "yMax")
            ),
            "invalid outline bounds",
        )
        self.glyphs[name] = g
        self.metrics[name] = (advance, g.xMin)
        return name

    def letter(self, font, gid, size):
        key = (font, gid, size)
        if key not in self.memo:
            f = self.fonts[font]
            glyph = f["set"][f["tt"].getGlyphName(gid)]
            s = size / f["em"]
            pen = TTGlyphPen(None)
            rec = DecomposingRecordingPen(f["set"])
            glyph.draw(rec)
            rec.replay(TransformPen(pen, (s, 0, 0, s, 0, 0)))
            self.memo[key] = self.put(
                "g" + str(len(self.glyphs)), pen, round(s * glyph.width)
            )
        return self.memo[key]

    def outline(self, key, d, transform, holes=False):
        if key not in self.memo:
            pen = TTGlyphPen(None)
            (evenodd if holes else parse_path)(
                d, TransformPen(Cu2QuPen(pen, 1), transform)
            )
            self.memo[key] = self.put("v" + str(len(self.glyphs)), pen)
        return self.memo[key]

    def pieces(self, m):
        x = m["x"]
        y = self.h - m["y"]
        color = m["color"]
        if m["type"] == "glyph":
            yield color, self.letter(m["font"], m["gid"], m["size"]), x, y
            return
        w = m["w"]
        h = m["h"]
        if m["type"] == "rect":
            r = m.get("r", 0)
            yield (
                color,
                self.outline(
                    ("rect", w, h, r), shape_path(w, h, r), (1, 0, 0, -1, 0, h)
                ),
                x,
                y - h,
            )
            return
        if m["type"] == "path":
            validate_path(m["d"])
            view = (0, 0, 100, 100)
            parts = [("currentColor", m["d"], False)]
        else:
            view, parts = self.p.assets[m["asset"]]
        left, top, vw, vh = view
        scale = min(w / vw, h / vh)
        for paint, d, holes in parts:
            matrix = (
                scale,
                0,
                0,
                -scale,
                (w - vw * scale) / 2 - left * scale,
                (h + vh * scale) / 2 + top * scale,
            )
            yield (
                color if paint == "currentColor" else paint,
                self.outline((matrix, d, holes), d, matrix, holes),
                x,
                y - h,
            )

    def composite(self, parts, name=None):
        key = tuple(parts)
        if (
            not name
            and key in self.reuse
            and self.p.config.get("composition") != "flat"
        ):
            return self.reuse[key]
        pen = TTGlyphPen(self.glyphs)
        for child, x, y in parts:
            pen.addComponent(child, (1, 0, 0, 1, x, y))
        result = self.put(name or "ink" + str(len(self.glyphs)), pen, self.w)
        if not name and self.p.config.get("composition") != "flat":
            self.reuse[key] = result
        return result

    def screen(self, route, scene, export):
        groups = {}
        points = 0
        for mark in scene["marks"]:
            for color, gid, x, y in self.pieces(mark):
                g = self.glyphs[gid]
                if not g.numberOfContours:
                    continue
                if any(
                    x + g.xMin < left
                    or x + g.xMax > r
                    or self.h - y - g.yMax < t
                    or self.h - y - g.yMin > b
                    for left, t, r, b in mark.get("clips", [])
                ):
                    continue
                require(
                    0 <= x + g.xMin <= x + g.xMax <= self.w
                    and 0 <= y + g.yMin <= y + g.yMax <= self.h,
                    f"ink outside {route} viewport",
                    "LAY014",
                )
                points += len(g.coordinates)
                require(points <= 60000, "screen exceeds 60000 points")
                groups.setdefault(color, []).append((gid, x, y))
        require(groups, "no visible ink after clipping")
        base = self.ids[route]
        layers = [(self.background, self.colors.index(self.bg))]
        fallback = []
        for color, parts in groups.items():
            if color not in self.colors:
                self.colors.append(color)
            ink = self.composite(parts)
            layers.append((ink, self.colors.index(color)))
            if self.p.config.get("composition") == "flat":
                fallback.extend(parts)
            else:
                fallback.append((ink, 0, 0))
        self.composite(fallback, base)
        require(len(layers) <= 128, "too many paint layers")
        self.layers[base] = layers
        if export:
            self.export(route, scene, groups)

    def export(self, route, scene, groups):
        p = self.p
        text = "\n".join(scene["lines"])
        notice = "\n".join(self.notices)
        notice = "".join(c for c in notice if c.isprintable() or c == "\n")
        notice = "\n".join(line.rstrip() for line in notice.splitlines())
        svg = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{p.w}" height="{p.h}" viewBox="0 0 {self.w} {self.h}" role="img"><title>{escape(p.pages[route]["title"])}</title><desc>{escape(text)}</desc><metadata>{escape(notice)}</metadata>',
            f'<rect width="{self.w}" height="{self.h}" fill="{self.bg}"/>',
            f'<g transform="translate(0 {self.h}) scale(1 -1)">',
        ]
        for color, parts in groups.items():
            svg.append(f'<g fill="{color}">')
            for gid, x, y in parts:
                if gid not in self.paths:
                    pen = SVGPathPen(None)
                    self.glyphs[gid].draw(pen, self.glyphs)
                    self.paths[gid] = pen.getCommands()
                svg.append(
                    f'<path transform="translate({x} {y})" d="{self.paths[gid]}"/>'
                )
            svg.append("</g>")
        svg.append("</g></svg>")
        name = route.replace("/", "_")
        self.write("specimens/" + p.variant + "/" + name + ".svg", "\n".join(svg))
        self.write("semantic/" + p.variant + "/" + name + ".txt", text + "\n")
        if route == p.config["entry"]:
            self.write("specimen.svg", "\n".join(svg))
            self.write("specimen.txt", text + "\n")

    def write(self, path, text):
        self.output_bytes += len(text.encode())
        require(self.output_bytes <= 256 << 20, "publication exceeds 256 MiB")
        target = self.out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf8")

    def font(self, meta):
        return serialize(
            meta,
            self.ids,
            self.glyphs,
            self.metrics,
            self.cmap,
            self.layers,
            self.colors,
            *self.notices,
        )
