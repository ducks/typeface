"""Exercise Typeset through the same embedded compiler distributed to users."""

import json
import shutil
import subprocess
import tempfile
import time
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen

from tools.validate import validate

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "target/debug/typeface"


class Typeset(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name) / "demo"
        subprocess.run([CLI, "init", self.dir, "--typeset"], check=True)
        self.src = self.dir / "typeface.toml"
        self.original = self.src.read_text()
        self.dist = self.dir / "dist"

    def call(self, *args, bad=False):
        p = subprocess.run(
            [CLI, *args],
            cwd=self.dir,
            capture_output=True,
            check=False,
            text=True,
            timeout=20,
        )
        self.assertEqual(p.returncode == 0, not bad, p.stderr or p.stdout)
        return p.stderr if bad else p.stdout

    def fixture(self, app):
        shutil.copytree(
            ROOT / "examples" / app,
            self.dir,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns("dist"),
        )

    def meta(self):
        return json.loads((self.dist / "manifest.json").read_text())

    def test_starter_and_preserved_build(self):
        self.call("build", "--strict")
        path = self.dist / "portfolio.ttf"
        original = path.read_bytes()
        _, meta, _ = validate(path)
        self.assertEqual(meta, self.meta())
        self.assertEqual(meta["states"], json.loads(self.call("graph")))
        self.call("build")
        self.assertEqual(path.read_bytes(), original)
        self.src.write_text(self.original.replace("size=34", "size=600"))
        self.call("build", bad=True)
        self.assertEqual(path.read_bytes(), original)
        self.src.write_text(self.original)
        self.call("build", "--viewport", "compact")
        self.assertEqual(self.meta()["width"], 480)
        self.assertEqual((self.dist / "portfolio.ttf").read_bytes(), original)
        self.call("export", "--route", "about", "--theme", "gruvbox-light")
        self.assertIn(
            "This page",
            (self.dist / "semantic/gruvbox-light-desktop/about.txt").read_text(),
        )

    def test_property_errors(self):
        for a, b, code in [
            ('label="$page.title"', 'different="about"', "TYP011"),
            ('label="$page.title"', "label=17", "TYP012"),
            ("size=34", 'size="big"', "TYP012"),
            ('label="$page.title"', 'label="$page.title"},slots={foo=[]', "TYP013"),
            ('kind="Heading"', 'kind="Title"', "TYP014"),
            ('kind="Heading"', 'kind="Typo"', "TYP010"),
            ('kind="Heading"', 'kind="Heading",children=[]', "TYP010"),
            ('keys={a="about"}', 'keys={a="home"}', "ROU001"),
            ('keys={a="about"}', 'keys={a="about",a="home"}', "TYP001"),
            ('color="border"', 'color="$colors.missing"', "TYP021"),
            ("This page is a glyph.", "🛸", "TXT002"),
            ("This page is a glyph.", "א", "TXT003"),
            ("This page is a glyph.", "W" * 160, "LAY013"),
            ("height=640", "height=128", "LAY014"),
        ]:
            with self.subTest(b=b):
                self.src.write_text(self.original.replace(a, b))
                d = json.loads(self.call("check", "--diagnostics-json", bad=True))
                self.assertEqual(d["code"], code, d)
                self.assertIn("file", d)

    def test_import_trace_and_warning(self):
        self.src.write_text(
            'imports=["part.toml"]\n'
            + self.original.replace(
                '{kind="Text",text="This page is a glyph."}', '{kind="Copy"}'
            )
        )
        part = self.dir / "part.toml"
        part.write_text(
            '[components.Copy]\nbody=[\n {kind="Text",text="ok",color="$colors.missing"}\n]\n'
        )
        d = json.loads(self.call("check", "--diagnostics-json", bad=True))
        self.assertEqual(
            (d["file"], d["route"], d["line"], d["trace"]),
            ("part.toml", "about", 3, ["Copy"]),
        )
        part.write_text('imports=["typeface.toml"]')
        self.assertIn("circular import", self.call("check", bad=True))
        self.src.write_text(
            self.original + '\n[components.Unused]\nbody=[{kind="Text",text="copy"}]\n'
        )
        self.call("check")
        self.assertIn("TYP101", self.call("check", "--strict", bad=True))

    def test_theme_override_and_cycles(self):
        self.src.write_text(self.original + '\n[tokens.colors]\naccent="#123456"\n')
        self.call("build", "--theme", "gruvbox-light")
        m = self.meta()
        self.assertEqual(m["tokens"]["colors.background"], "#fbf1c7")
        self.assertEqual(m["tokens"]["colors.accent"], "#123456")
        self.assertEqual(m["tokens"]["spacing.xl"], 40)
        self.src.write_text(
            self.original
            + '\n[tokens.colors]\naccent="$colors.border"\nborder="$colors.accent"\n'
        )
        self.assertIn("TYP022", self.call("check", bad=True))
        self.src.write_text(self.original.replace("@gpd/dark.toml", "loop.toml"))
        (self.dir / "loop.toml").write_text('extends="gruvbox-light"')
        self.assertIn("TYP020", self.call("check", bad=True))

    def test_collections(self):
        self.fixture("portfolio")
        self.call("build")
        m = self.meta()
        self.assertEqual(m["route_count"], 16)
        self.assertIn("21 Dec 2026", m["semantics"]["notes"]["text"])
        self.assertIn("Placeville", m["semantics"]["design"]["text"])
        self.assertIn("Typeset", m["semantics"]["research"]["text"])
        f = self.dir / "data/projects.json"
        data = json.loads(f.read_text())
        f.write_text(json.dumps(data[::-1]))
        self.assertEqual(json.loads(self.call("graph")), m["states"])
        data[1]["id"] = data[0]["id"]
        f.write_text(json.dumps(data))
        self.assertIn("ROU002", self.call("check", bad=True))

    def test_filter_sort_and_budget(self):
        self.src.write_text(
            self.original.replace(
                '{kind="Text",text="This page is a glyph."}',
                '{kind="For",each="data.items",sort="v",where={ok=true},children=[{kind="Text",text="{item.v|number} {item.x|default:none} {item.s|truncate:4}"}]}',
            )
            + '\n[data]\nitems="items.json"'
        )
        data = self.dir / "items.json"
        data.write_text(
            json.dumps([{"v": n, "s": "abcdef", "ok": n != 2} for n in (5000, 2, 1)])
        )
        self.call("build")
        self.assertIn(
            "1 none abc…\n5,000 none abc…", self.meta()["semantics"]["about"]["text"]
        )
        data.write_text(json.dumps([{"v": 1, "ok": True, "s": "hi"}] * 513))
        self.assertIn("TYP015", self.call("check", bad=True))

    def test_unicode_grid_and_geometry(self):
        self.fixture("catalogue")
        self.call("build", "--viewport", "compact")
        f, m, _ = validate(self.dist / "catalogue-compact.ttf")
        text = m["semantics"]["type"]["text"]
        for word in ("Příliš", "Smörgåsbord", "café", "office"):
            self.assertIn(word, text)
        rects = [
            b
            for b in m["semantics"]["layout"]["components"]
            if b["kind"] == "Rectangle"
        ]
        self.assertEqual(rects[0]["width"], rects[1]["width"] * 2 + 8)
        self.assertEqual(rects[0]["y"], rects[1]["y"])
        self.assertGreater(rects[2]["y"], rects[0]["y"])
        for i, s in enumerate(m["states"]):
            svg = ET.parse(
                self.dist / ("specimens/gruvbox-dark-compact/" + s["route"] + ".svg")
            )
            paths = svg.findall(".//{*}path")
            glyf = f["glyf"]
            screen = glyf[f"screen{i}"]
            parts = [
                part
                for layer in screen.components
                for part in glyf[layer.glyphName].components
            ]
            self.assertEqual(len(paths), len(parts))
            for path, c in zip(paths, parts, strict=True):
                pen = SVGPathPen(None)
                glyf[c.glyphName].draw(pen, glyf)
                self.assertEqual(path.get("d"), pen.getCommands())
                self.assertEqual(path.get("transform"), f"translate({c.x} {c.y})")
        self.assertIn("Icons and patterns", (self.dist / "index.html").read_text())

    def test_fit_clip_and_fallback(self):
        self.src.write_text(
            self.original.replace(
                '{kind="Text",text="This page is a glyph."}',
                '{kind="Code",width="fit",text="Ǆ"},{kind="Text",width=80,height=32,clip=true,text="office office office"}',
            )
        )
        self.call("build")
        m = self.meta()["semantics"]["about"]
        self.assertLess(
            next(b["width"] for b in m["components"] if b["kind"] == "Code"), 40
        )
        self.assertIn("office office office", m["text"])
        self.src.write_text(self.src.read_text().replace("clip=true", "clip=false"))
        self.assertIn("LAY014", self.call("check", bad=True))

    def test_untrusted_inputs(self):
        self.fixture("catalogue")
        tile = self.dir / "assets/tile.svg"
        for bad in (
            "<script/>",
            '<image href="https://example.org"/>',
            '<path d="M0 0H1Z" onload="x"/>',
            "<use/>",
        ):
            tile.write_text('<svg viewBox="0 0 1 1">' + bad + "</svg>")
            self.call("build", bad=True)
        self.assertFalse(self.dist.exists())
        outside = self.dir.parent / "outside.svg"
        outside.write_text('<svg viewBox="0 0 8 8"><path d="M0 0H4L8 8H4Z"/></svg>')
        tile.unlink()
        tile.symlink_to(outside)
        self.assertIn("SEC001", self.call("check", bad=True))
        self.src.write_text('imports=["../x"]\n' + self.original)
        self.assertIn("SEC001", self.call("check", bad=True))
        self.src.write_text(self.original)
        self.dist.symlink_to(self.dir.parent, target_is_directory=True)
        self.assertIn("symlink", self.call("build", bad=True))

    def test_destinations(self):
        self.fixture("directory")
        self.call("build")
        m = json.loads(self.call("inspect", self.dist / "directory.ttf", "--json"))
        self.assertEqual(
            len([d for d in m["destinations"] if d["kind"] == "ExternalApplication"]), 5
        )
        self.assertIn("ttps://forum.example/", m["semantics"]["home"]["text"])
        path = self.dir / "applications.json"
        src = path.read_text()
        for url in [
            "ttps://user:pw@placeville.example/",
            "javascript:alert(1)",
            "https://test/?key=x",
        ]:
            path.write_text(src.replace("ttps://placeville.example/", url))
            self.assertIn("NAV001", self.call("check", bad=True))

    def test_dev_recovery(self):
        with subprocess.Popen(
            [CLI, "dev"],
            cwd=self.dir,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ) as proc:

            def wait_for(text):
                for _ in range(100):
                    if (self.dist / "manifest.json").exists() and text in self.meta()[
                        "semantics"
                    ]["about"]["text"]:
                        return
                    time.sleep(0.1)
                self.fail("watch did not publish")

            try:
                wait_for("This page")
                first = (self.dist / "portfolio.ttf").read_bytes()
                self.src.write_text("broken")
                time.sleep(1)
                self.assertEqual((self.dist / "portfolio.ttf").read_bytes(), first)
                self.src.write_text(self.original.replace("This page", "Every page"))
                wait_for("Every page")
                self.assertEqual(
                    json.loads((self.dist / "build-report.json").read_text())[
                        "cache_hits"
                    ],
                    1,
                )
            finally:
                proc.terminate()
