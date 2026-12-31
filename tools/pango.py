"""Render through native Pango/Cairo with a temporary fontconfig directory."""

import json
import os
import subprocess
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageChops, ImageStat

root = Path("examples/hello-glyph/dist").resolve()
with tempfile.TemporaryDirectory() as tmp:
    cfg = Path(tmp) / "fonts.conf"
    cfg.write_text(
        f"<fontconfig><dir>{escape(str(root))}</dir><cachedir>{tmp}</cachedir></fontconfig>"
    )
    for state in json.loads((root / "routes.json").read_text()):
        route = state["route"]
        png = root / f"{route}-pango.png"
        subprocess.run(
            [
                "pango-view",
                "--no-display",
                "--pixels",
                "--font=Hello Glyph 480",
                "--margin=0",
                "--text=" + state["sequence"],
                "-o",
                png,
            ],
            env={**os.environ, "FONTCONFIG_FILE": str(cfg)},
            check=True,
        )
        subprocess.run(
            ["rsvg-convert", root / f"{route}-dark.svg", "-o", Path(tmp) / "ref.png"],
            check=True,
        )
        actual = Image.open(png).convert("RGB")
        expected = Image.open(Path(tmp) / "ref.png").convert("RGB")
        print(route, actual.size, actual.getpixel((5, 5)))
        assert actual.size == expected.size
        error = max(ImageStat.Stat(ImageChops.difference(actual, expected)).mean)
        print("max channel mean error", round(error, 3))
        assert error < 3
