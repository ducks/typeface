"""Fresh-process Typeset tests. Run from the checkout after a release build."""

import json
import resource
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from validate import shape, validate

CLI = Path("target/release/typeface").resolve()


def fixture(p, n, variant):
    density = 3 if variant == "dense" else 1
    fan = 4 if variant == "deep" else 10
    # Count the fewest branch pages whose child slots cover the full tree.
    count = (n - 2) // fan + 1
    data = []
    config = f'''typeset=2
name="Field notes"
version="0.2"
slug="field"
family="Field notes"
entry="r0"
viewport="desktop"
theme="gruvbox-dark"
composition="{"flat" if variant == "flat" else "nested"}"
[themes]
gruvbox-dark="@gpd/dark.toml"
gruvbox-light="@gpd/light.toml"
[viewports.desktop]
width=800
height=480
[viewports.compact]
width=480
height=640
[data]
rows="rows.json"
[components.Article]
params={{title="String",copy="String"}}
body=[{{kind="Stack",padding=36,gap=14,children=[
{{kind="Label",text="TYPEFACE    /    FIELD EDITION",color="accent"}},
{{kind="Divider",color="border"}},
{{kind="Heading",text="$props.title",size=32}},
{{kind="Text",text="$props.copy",size=18}},
'''
    if variant == "illustrated":
        config += """{kind="Pattern",asset="tile",tile=8,height=16,color="accent"},
"""
    config += """{kind="Caption",text="Backspace retraces a route in compatible editors.",color="muted"}
]}]
"""
    if variant == "illustrated":
        config += '[assets.tile]\npath="tile.svg"\nlicense="MIT"\n'
        (p / "tile.svg").write_text(
            '<svg viewBox="0 0 8 8"><path d="M0 0H4L8 8H4Z"/></svg>'
        )
    text = "A walk through Placeville starts at the public square. Follow Railroad Avenue to the market. "
    for i in range(count):
        config += f'[pages.r{i}]\ntitle="Index {i}"\nbody=[{{kind="Article",props={{title="$page.title",copy="{text}"}}}}]\n'
        for j in range(fan):
            k = i * fan + j + 1
            if k >= n:
                break
            if k < count:
                config += f'keys.{j}="r{k}"\n'
            else:
                data.append(
                    {
                        "id": f"page{k}",
                        "key": str(j),
                        "index": i,
                        "title": f"Field note {k:04}",
                        "copy": text * density
                        + (f" Stop {k}." if variant == "dense" else ""),
                    }
                )
        if data and data[-1]["index"] == i:
            config += f"""[generate.notes{i}]
each="data.rows"
where={{index={i}}}
parent="r{i}"
title="$item.title"
body=[{{kind="Article",props={{title="$page.title",copy="$item.copy"}}}}]
"""
    (p / "rows.json").write_text(json.dumps(data))
    (p / "typeface.toml").write_text(config)


def run(n, variant):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d)
        fixture(p, n, variant)
        options = {
            "light": ["--theme", "gruvbox-light"],
            "compact": ["--viewport", "compact"],
        }.get(variant, [])
        proc = subprocess.run(
            [CLI, "bench", *options], cwd=p, capture_output=True, text=True, check=True
        )
        peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        cold, warm = map(json.loads, proc.stdout.splitlines())
        start = time.perf_counter()
        build = json.loads(
            subprocess.check_output([CLI, "build", *options], cwd=p, text=True)
        )
        full_ms = round((time.perf_counter() - start) * 1000, 2)
        peak = max(peak, resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
        f, m, font = validate(p / "dist" / build["font"])
        assert len(m["states"]) == n
        samples = []
        seq = m["states"][-1]["sequence"]
        for _ in range(1000):
            t = time.perf_counter_ns()
            shape(font, seq)
            samples.append(time.perf_counter_ns() - t)
        return {
            "case": variant,
            "full_build_ms": full_ms,
            "cold": cold,
            "warm_ms": warm["total_ms"],
            "warm_layout_ms": warm["ms"]["layout"],
            "hits": warm["cache_hits"],
            "peak_kib": peak,
            "shape_ns": statistics.median(samples),
            "tables": {
                k: f.reader.tables[k].length
                for k in ("glyf", "GSUB", "TFAC", "HYPT", "COLR")
            },
            "validation": "pass",
        }


if __name__ == "__main__":
    if len(sys.argv) > 1:
        try:
            print(json.dumps(run(int(sys.argv[1]), sys.argv[2])))
        except subprocess.CalledProcessError as e:
            print(json.dumps({"case": sys.argv[1:], "failure": str(e.stderr or e)}))
    else:
        results = []
        for n, case in [(n, "normal") for n in (5, 25, 100, 500, 1000)] + [
            (100, k)
            for k in ("flat", "dense", "deep", "illustrated", "light", "compact")
        ]:
            out = subprocess.check_output([sys.executable, __file__, str(n), case])
            print(out.decode(), flush=True)
            results.append(json.loads(out))
            Path("target/measurements.json").write_text(
                json.dumps(results, indent=2) + "\n"
            )

        if any("failure" in record for record in results):
            raise SystemExit("benchmark failures recorded")
