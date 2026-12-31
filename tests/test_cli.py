"""Black-box compilation, failure cases, shaping and geometry."""

import json
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen

from tools.validate import shape, validate

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "target/debug/typeface"


class Project(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name) / "hello"
        subprocess.run([CLI, "init", self.dir], check=True)
        self.file = self.dir / "typeface.toml"
        self.dist = self.dir / "dist"
        self.font = self.dist / "hello-glyph.ttf"

    def cli(self, *args, fail=False):
        p = subprocess.run(
            [CLI, *args], check=False, cwd=self.dir, capture_output=True, text=True
        )
        self.assertEqual(p.returncode == 0, not fail, p.stderr or p.stdout)
        return p.stderr if fail else p.stdout

    def test_build(self):
        self.cli("check")
        self.cli("build")
        first = self.font.read_bytes()
        self.cli("build")
        self.assertEqual(first, self.font.read_bytes())
        f, m, hb = validate(self.font)
        self.assertEqual(
            [s["sequence"] for s in m["states"]], ["@", "@a", "@p", "@p1", "@p2"]
        )
        self.assertEqual(len(shape(hb, "@p3")), 2)
        self.assertEqual(len(shape(hb, "@P")), 2)
        self.assertEqual(len(shape(hb, "@x1")), 3)
        self.assertEqual(len(shape(hb, "p1")), 2)
        self.assertEqual(f["name"].getDebugName(1), "Hello Glyph")
        self.assertIn("Bitstream", f["name"].getDebugName(13))
        isolated = self.dir / "isolated.ttf"
        self.font.rename(isolated)
        shutil.rmtree(self.dist)
        self.assertEqual(
            json.loads(self.cli("inspect", isolated, "--json"))["lookup_count"], 2
        )
        self.cli("inspect", self.file, fail=True)

    def test_same_paths(self):
        self.cli("build")
        self.cli("export", "--all", "--format", "svg")
        f, m, _ = validate(self.font)
        for i, state in enumerate(m["states"]):
            route = state["route"]
            svg = ET.parse(self.dist / f"{route}-dark.svg")
            paths = svg.findall(".//{*}path")
            components = f["glyf"][f"screen{i}"].components
            self.assertEqual(len(paths), len(components))
            for path, c in zip(paths, components, strict=True):
                pen = SVGPathPen(None)
                f["glyf"][c.glyphName].draw(pen, f["glyf"])
                self.assertEqual(path.get("d"), pen.getCommands())
                self.assertEqual(path.get("transform"), f"translate({c.x} {c.y})")
        self.cli("export", "--route", "projects", "--theme", "light")
        self.assertIn("Letter Atlas", (self.dist / "projects-light.txt").read_text())
        self.cli("preview", "--theme", "light")
        self.assertIn("#fbf1c7", (self.dist / "specimen.svg").read_text())
        self.cli("export", "--route", "missing", fail=True)

    def test_diagnostics(self):
        src = self.file.read_text()
        for a, b, msg in [
            ('a = "about"', 'a = "about", a = "home"', "duplicate"),
            ("height = 480", "height = 150", "overflow"),
            ("gap = 16", "typo = 4", "unknown field"),
            ('["rule", "back"]', '["end", "back"]', "cycle"),
            ("width = 800", "width = 200", "width"),
            ('slug = "hello-glyph"', 'slug = "../bad"', "slug"),
            ('entry = "home"', 'entry = "unknown"', "unknown route"),
        ]:
            with self.subTest(b=b):
                self.file.write_text(src.replace(a, b))
                self.assertIn(msg, self.cli("check", fail=True))

    def test_depth_and_count(self):
        from tools.bench import generate

        self.file.write_text(generate(513))
        self.assertIn("512", self.cli("check", fail=True))
        src = generate(10)
        for n in range(1, 10):
            src = src.replace(f'keys.{n - 1}="r{n}"\n', "")
        for i in range(9):
            src += f'[routes.r{i}.keys]\na="r{i + 1}"\n'
        self.file.write_text(src)
        self.assertIn("eight transitions", self.cli("check", fail=True))

    def test_local_asset(self):
        shutil.copy(ROOT / "assets/DejaVuSans.ttf", self.dir / "local.ttf")
        self.file.write_text('font="local.ttf"\n' + self.file.read_text())
        self.cli("build", "--theme", "light")
        f, m, _ = validate(self.font)
        self.assertEqual(m["theme"], "light")
        self.assertEqual(f["CPAL"].palettes[0][0].red, 251)
