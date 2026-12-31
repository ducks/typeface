"""Measure in logical units and place ink in integer eighths."""

import math
import unicodedata
from functools import lru_cache

import uharfbuzz as hb
from components import CONTAINERS, SHAPES
from project import require


class Layout:
    def __init__(self, p, fonts):
        self.p = p
        self.fonts = fonts
        self.shape = lru_cache(maxsize=2048)(self.shape)

    def shape(self, text, family, weight, size, tracking):
        name = f"{family}-{weight}"
        require(name in self.fonts, f"unknown font {name}")
        runs = []
        for c in text:
            require(
                unicodedata.bidirectional(c)
                not in (
                    "R",
                    "AL",
                    "RLE",
                    "RLO",
                    "RLI",
                    "LRE",
                    "LRO",
                    "LRI",
                    "FSI",
                    "PDI",
                    "PDF",
                ),
                "RTL and bidi controls unsupported",
                "TXT003",
            )
            selected = next(
                (
                    key
                    for key in dict.fromkeys((name, f"sans-{weight}", "sans-400"))
                    if ord(c) in self.fonts[key]["map"]
                ),
                None,
            )
            require(selected, f"missing glyph U+{ord(c):04X}", "TXT002")
            if runs and runs[-1][0] == selected:
                runs[-1][1] += c
            else:
                runs.append([selected, c])
        x = 0
        marks = []
        for key, run in runs:
            f = self.fonts[key]
            buf = hb.Buffer()
            buf.add_str(run)
            buf.guess_segment_properties()
            buf.language = "en"
            hb.shape(f["hb"], buf)
            scale = size * 8 / f["em"]
            for info, pos in zip(buf.glyph_infos, buf.glyph_positions, strict=True):
                require(info.codepoint, "missing shaped glyph", "TXT002")
                marks.append(
                    (
                        key,
                        info.codepoint,
                        x + round(pos.x_offset * scale),
                        -round(pos.y_offset * scale),
                    )
                )
                x += round(pos.x_advance * scale) + (
                    tracking * 8 if pos.x_advance else 0
                )
        return max(0, x - tracking * 8), marks

    def typography(self, n):
        k = n["kind"]
        size = n.get(
            "size",
            {
                "Heading": 38,
                "Label": 15,
                "Caption": 14,
                "Footer": 15,
                "Badge": 15,
                "Metric": 24,
                "Code": 17,
            }.get(k, 20),
        )
        leading = n.get("leading", math.ceil(size * 1.28))
        weight = n.get(
            "weight", 700 if k in ("Heading", "Label", "Badge", "Metric") else 400
        )
        require(
            6 <= size <= 128 and 6 <= leading <= 240 and weight in (400, 700),
            "invalid typography",
        )
        font = (
            n.get("family", "mono" if k == "Code" else "sans"),
            weight,
            size,
            n.get("tracking", 0),
        )
        return font, leading

    def text(self, n, text, width, x, y):
        k = n["kind"]
        font, leading = self.typography(n)
        size = font[2]
        require(
            isinstance(text, str) and text.strip() and len(text) <= 4096,
            "text must contain 1..4096 characters",
        )
        self.lines.append(text)
        for para in text.split("\n"):
            lines = []
            line = ""
            for word in para.split():
                trial = (line + " " + word).strip()
                if line and self.shape(trial, *font)[0] > width * 8:
                    lines.append(line)
                    line = word
                else:
                    line = trial
            lines.append(line)
            for line in lines:
                advance, marks = self.shape(line, *font)
                require(
                    advance <= width * 8 or n.get("clip"),
                    f"{k} unbroken text needs {advance / 8:g}, available width {width}. Shorten text or set clip.",
                    "LAY013",
                )
                dx = {
                    "left": 0,
                    "center": (width * 8 - advance) // 2,
                    "right": width * 8 - advance,
                }[n.get("align", "left")]
                for key, gid, px, py in marks:
                    self.mark(
                        n,
                        "glyph",
                        x * 8 + px + dx,
                        (y + size) * 8 + py,
                        font=key,
                        gid=gid,
                        size=size * 8,
                    )
                y += leading
        return y

    def mark(self, n, kind, x, y, **extra):
        require(len(self.marks) < 1200, "1200 marks per screen", "LAY016")
        color = n.get("color", "foreground")
        color = self.p.palette.get(color, color)
        require(color in self.p.palette.values(), f"unknown palette color {color}")
        self.marks.append({"type": kind, "x": x, "y": y, "color": color, **extra})

    def draw(self, n, x, y, w, h):
        k = n["kind"]
        if k == "Spacer":
            return
        if k == "Progress":
            require(0 <= n["value"] <= 100, "progress outside 0..100")
            self.lines.append(str(n["value"]) + "%")
            self.content.append(dict(role="label", text=self.lines[-1]))
            cut = round(w * n["value"] / 100)
            if cut < w:
                self.mark(
                    n | {"color": "border"},
                    "rect",
                    (x + cut) * 8,
                    y * 8,
                    w=(w - cut) * 8,
                    h=h * 8,
                )
            if cut:
                self.mark(n, "rect", x * 8, y * 8, w=cut * 8, h=h * 8)
        elif k in ("Path", "Icon", "Image", "Pattern"):
            if "alt" in n:
                self.lines.append(n["alt"])
                if n["alt"]:
                    self.content.append(dict(role="image", text=n["alt"]))
            if k == "Path":
                self.mark(n, "path", x * 8, y * 8, w=w * 8, h=h * 8, d=n["d"])
            else:
                asset = n["asset"]
                require(asset in self.p.assets, f"unknown asset {asset}")
                if k == "Pattern":
                    tile = n.get("tile", h)
                    require(
                        isinstance(tile, int)
                        and tile >= 2
                        and h % tile == 0
                        and w % tile == 0,
                        "choose a tile dividing the full pattern region",
                        "LAY017",
                    )
                    for j in range(0, h, tile):
                        for i in range(0, w, tile):
                            self.mark(
                                n,
                                "image",
                                (x + i) * 8,
                                (y + j) * 8,
                                w=tile * 8,
                                h=tile * 8,
                                asset=asset,
                            )
                else:
                    self.mark(n, "image", x * 8, y * 8, w=w * 8, h=h * 8, asset=asset)
        else:
            if k == "Circle":
                require(w == h, "Circle needs equal dimensions")
            r = w / 2 if k == "Circle" else n.get("radius", 0)
            require(0 <= r <= min(w, h) / 2, "invalid radius")
            self.mark(n, "rect", x * 8, y * 8, w=w * 8, h=h * 8, r=round(r * 8))

    def flow(self, n, x, y, width):
        gap = n.get("gap", 0)
        children = n["children"]
        k = n["kind"]
        if k in ("Row", "Grid"):
            cols = n.get("columns", len(children))
            require(1 <= cols <= 64, "invalid grid columns")
            cell = (width + gap) // cols - gap
            require(cell > 0, "no grid space")
            top = y
            col = 0
            row_h = 0
            for c in children:
                span = c.get("span", 1)
                require(1 <= span <= cols, "invalid grid span")
                if col + span > cols:
                    top += row_h + gap
                    col = 0
                    row_h = 0
                row_h = max(
                    row_h,
                    self.box(c, x + col * (cell + gap), top, span * (cell + gap) - gap),
                )
                col += span
            return top + row_h
        for i, c in enumerate(children):
            if i:
                y += gap
            y += self.box(c, x, y, width)
        return y

    def box(self, n, x, y, available):
        p = self.p
        k = n["kind"]
        p.trace = n["trace"] + [k]
        p.file = n["source"]
        p.hint = k
        if n.get("width") == "fit":
            require(
                k in {"Text", "Label", "Code", "Heading", "Caption", "Footer"},
                "fit requires a text primitive",
            )
            font, _ = self.typography(n)
            advances = [
                self.shape(" ".join(line.split()), *font)[0]
                for line in n["text"].split("\n")
            ]
            width = math.ceil(max(advances) / 8) + 2 * n.get("padding", 0)
            n = n | {"width": min(width, available - 2 * n.get("margin", 0))}
        require(type(n.get("clip", False)) is bool, "clip expects boolean")
        for key in "margin padding width height min_width min_height max_width max_height gap span columns size leading radius".split():
            if key in n:
                require(
                    type(n[key]) is int and 0 <= n[key] <= 1800,
                    f"{key} must be an integer 0..1800",
                )
        require(
            abs(n.get("tracking", 0)) <= 12 and type(n.get("tracking", 0)) is int,
            "invalid tracking",
        )
        require(
            n.get("align", "left") in ("left", "center", "right")
            and n.get("justify", "left") in ("left", "center", "right"),
            "unknown alignment",
        )
        m = n.get("margin", 0)
        pad = n.get("padding", 0)
        room = available - 2 * m
        w = min(n.get("width", room), n.get("max_width", 1800))
        w = max(w, n.get("min_width", 0))
        require(
            w > 2 * pad and w <= room and w <= n.get("max_width", 1800),
            f"{k} width {w} exceeds available {room}",
            "LAY013",
        )
        x += (
            m
            + {"left": 0, "right": room - w, "center": (room - w) // 2}[
                n.get("justify", "left")
            ]
        )
        top = y + m
        ix = x + pad
        iy = top + pad
        inner = w - 2 * pad
        start = len(self.marks)
        entry = {"kind": k, "x": x, "y": top, "width": w, "depth": self.depth}
        if n["trace"]:
            entry["via"] = n["trace"]
        if n["source"] != "typeface.toml":
            entry["source"] = n["source"]
        self.boxes.append(entry)
        if k in CONTAINERS:
            self.depth += 1
            bottom = self.flow(n, ix, iy, inner)
            self.depth -= 1
        elif k in SHAPES:
            height = (
                n.get("height", {"Divider": 1, "Line": 1, "Circle": inner}.get(k, 16))
                - 2 * pad
            )
            require(height > 0, "empty visual primitive")
            self.draw(n, ix, iy, inner, height)
            bottom = iy + height
        elif k == "Table":
            rows = n["rows"]
            self.content.append(
                dict(role="table", rows=[[str(x) for x in row] for row in rows])
            )
            cols = len(rows[0])
            require(
                1 <= cols <= 12
                and len(rows) <= 128
                and all(len(r) == cols for r in rows),
                "invalid table",
            )
            cw = inner // cols
            bottom = iy
            for row in rows:
                bottom = max(
                    self.text(n, str(v), cw - 4, ix + i * cw, bottom)
                    for i, v in enumerate(row)
                ) + n.get("gap", 0)
        else:
            if k == "DefinitionList":
                items = [f"{a}   ·   {b}" for a, b in n["items"]]
            elif k == "List":
                items = ["• " + v for v in n["items"]]
            elif k in ("Menu", "Navigation"):
                items = n["items"]
            elif k == "Metric":
                items = [f"{n['value']}   {n['text']}"]
            elif k == "Quote":
                items = ["“" + n["text"] + "”"]
            elif k == "Badge":
                items = ["[ " + n["text"] + " ]"]
            else:
                items = [n["text"]]
            require(1 <= len(items) <= 128, "empty or oversized list")
            bottom = iy
            if k in ("List", "DefinitionList"):
                self.content.append(
                    dict(role="list", items=n["items"] if k == "List" else items)
                )
            else:
                role = (
                    "control"
                    if k in ("Menu", "Navigation", "Back", "Pagination", "Link")
                    else {"Heading": "heading", "Label": "label", "Badge": "label"}.get(
                        k, "paragraph"
                    )
                )
                self.content.extend(
                    dict(role=role, text=item) for item in items if item
                )
            for i, item in enumerate(items):
                if i:
                    bottom += n.get("gap", 0)
                style = (
                    n | {"color": "accent"}
                    if n.get("active") and item.startswith("[" + n["active"] + "]")
                    else n
                )
                bottom = self.text(style, item, inner, ix, bottom)
        natural = bottom - top + pad
        h = max(
            n.get("min_height", 0),
            min(n.get("max_height", 1800), n.get("height", natural)),
        )
        require(0 < h <= n.get("max_height", 1800), "invalid measured height")
        entry["height"] = h
        p.trace = n["trace"] + [k]
        p.file = n["source"]
        p.hint = k
        if n.get("clip"):
            # Whole ink clipping avoids cutting through character contours.
            for mark in self.marks[start:]:
                mark.setdefault("clips", []).append(
                    [x * 8, top * 8, (x + w) * 8, (top + h) * 8]
                )
        else:
            require(
                natural <= h,
                f"{k} measured {natural}, available height {h}. Paginate or enlarge the viewport.",
                "LAY014",
            )
        return h + 2 * m

    def resolve(self, root):
        self.content = []
        self.lines = []
        self.marks = []
        self.boxes = []
        self.depth = 0
        height = self.box(root, 0, 0, self.p.w)
        require(
            height <= self.p.h,
            f"Page measured {height}, available height {self.p.h}. Paginate or enlarge the viewport.",
            "LAY014",
        )
        require(self.marks, "empty screen")
        return {
            "content": self.content,
            "marks": self.marks,
            "lines": self.lines,
            "boxes": self.boxes,
        }
