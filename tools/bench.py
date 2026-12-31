"""Linux, fresh process per build. Report measured peak resident set per process."""

import json
import resource
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

if __package__:
    from .validate import shape, validate
else:
    from validate import shape, validate

cli = Path("target/release/typeface").resolve()


def generate(n):
    data = """name="Bench"
version="1.0"
slug="bench"
family="Bench"
entry="r0"
width=800
height=480
padding=40
gap=18
theme="dark"
[components.title]
kind="heading"
text="{title}"
[components.copy]
kind="text"
text="This application is a font. Every page is a character."
[components.rule]
kind="rule"
[components.logo]
kind="logo"
accent=true
text="TYPEFACE"
"""
    for i in range(n):
        data += f'[routes.r{i}]\ntitle="Screen {i:03d}"\nblocks=["logo","rule","title","copy"]\n'
        for j in range(10):
            target = i * 10 + j + 1
            if target < n:
                data += f'keys.{j}="r{target}"\n'
    return data


def nested_size(f, path):
    """Experiment only. Reuse the ink layers for monochrome geometry."""
    from fontTools.pens.ttGlyphPen import TTGlyphPen

    glyf = f["glyf"]
    for name, layers in f["COLR"].ColorLayers.items():
        pen = TTGlyphPen(glyf)
        for layer in layers[1:]:
            pen.addComponent(layer.name, (1, 0, 0, 1, 0, 0))
        nested = pen.glyph()
        assert nested.getCoordinates(glyf)[0] == glyf[name].getCoordinates(glyf)[0]
        glyf[name] = nested
    f.save(path)
    validate(path)
    return path.stat().st_size


def build(n):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d)
        (p / "typeface.toml").write_text(generate(n))
        start = time.perf_counter()
        subprocess.run([cli, "build"], cwd=p, check=True, stdout=subprocess.DEVNULL)
        elapsed = time.perf_counter() - start
        peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        path = p / "dist/bench.ttf"
        f, m, font = validate(path)
        seq = m["states"][-1]["sequence"]
        samples = []
        for _ in range(1000):
            start = time.perf_counter_ns()
            shape(font, seq)
            samples.append(time.perf_counter_ns() - start)
        return {
            "routes": n,
            "nested_bytes": nested_size(f, p / "nested.ttf"),
            "seconds": round(elapsed, 3),
            "bytes": path.stat().st_size,
            "glyphs": len(f.getGlyphOrder()),
            "lookups": len(f["GSUB"].table.LookupList.Lookup),
            "median_ns": statistics.median(samples),
            "peak_kib": peak,
            "validation": "pass",
            "tables": {
                k: f.reader.tables[k].length for k in ("glyf", "GSUB", "TFAC", "COLR")
            },
        }


if __name__ == "__main__":
    import sys

    if len(sys.argv) == 2:
        print(json.dumps(build(int(sys.argv[1]))))
    else:
        rows = [
            json.loads(subprocess.check_output([sys.executable, __file__, str(n)]))
            for n in (5, 25, 100, 500)
        ]
        report = json.dumps(rows, indent=2)
        Path("docs/research/measurements.json").write_text(report + "\n")
        print(report)
