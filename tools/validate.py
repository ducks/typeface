"""Independent checks of emitted fonts and the navigation contract."""

import io
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont


def shape(font, text):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    return [
        (i.codepoint, p.x_advance)
        for i, p in zip(buf.glyph_infos, buf.glyph_positions or [], strict=True)
    ]


def validate(path):
    data = path.read_bytes()
    assert not zipfile.is_zipfile(path)
    f = TTFont(io.BytesIO(data), checkChecksums=2)
    f.ensureDecompiled()
    m = json.loads(f.getTableData("TFAC"))
    font = hb.Font(hb.Face(data))
    assert len(m["states"]) == m["route_count"]
    assert shape(font, "") == []
    for i, state in enumerate(m["states"], 1):
        seq = state["sequence"]
        assert shape(font, seq) == [(i, m["width"] * 8)], seq
        assert shape(font, seq + "?")[0][0] == i and len(shape(font, seq + "?")) == 2
        g = f["glyf"][f.getGlyphName(i)]
        assert g.isComposite() and 0 <= g.xMin < g.xMax <= m["width"] * 8
        assert 0 <= g.yMin < g.yMax <= m["height"] * 8
        assert f.getGlyphName(i) in f["COLR"].ColorLayers
    ots = shutil.which("ots-sanitize")
    if not ots:
        import ots as package

        ots = package.OTS_SANITIZE
    subprocess.run([ots, str(path)], check=True, capture_output=True)
    return f, m, font


if __name__ == "__main__":
    for name in sys.argv[1:]:
        _, meta, _ = validate(Path(name))
        print(name, meta["route_count"], "states passed FontTools, HarfBuzz and OTS")
