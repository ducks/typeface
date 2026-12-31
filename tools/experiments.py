"""Disposable research fonts. Combined viewports require manual input."""

import copy
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import uharfbuzz as hb
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import TTFont
from validate import shape, validate


def sanitize(path, target):
    ots = shutil.which("ots-sanitize")
    if not ots:
        from ots import OTS_SANITIZE

        ots = OTS_SANITIZE
    subprocess.run([ots, path, target], capture_output=True, check=True)
    return TTFont(target)


def combined(desktop, compact, target):
    a, b = TTFont(desktop), TTFont(compact)
    assert a["head"].unitsPerEm == b["head"].unitsPerEm
    # Keep both outline pools, one set of keys and four independent screens.
    order = a.getGlyphOrder()[:]
    for name in b.getGlyphOrder()[1:]:
        g = copy.deepcopy(b["glyf"][name])
        if g.isComposite():
            for component in g.components:
                component.glyphName = "small" + component.glyphName
        new = "small" + name
        a["glyf"][new] = g
        a["hmtx"][new] = b["hmtx"][name]
        order.append(new)
    a.setGlyphOrder(order)
    for base, layers in b["COLR"].ColorLayers.items():
        for layer in layers:
            layer.name = "small" + layer.name
        a["COLR"].ColorLayers["small" + base] = layers
    del a["GSUB"], a["TFAC"], a["HYPT"]
    keys = a.getBestCmap()
    feature = f"""languagesystem DFLT dflt; languagesystem latn dflt;
    feature rlig {{
      lookup root {{ sub screen0 {keys[97]} by screen1; sub screen0 {keys[99]} by smallscreen0; }} root;
      lookup next {{ sub smallscreen0 {keys[97]} by smallscreen1; }} next;
    }} rlig;"""
    addOpenTypeFeaturesFromString(a, feature)
    a.recalcTimestamp = False
    a.save(target)
    f = sanitize(target, target.with_suffix(".clean.ttf"))
    font = hb.Font(hb.Face(target.read_bytes()))
    for seq, name, width in [
        ("@", "screen0", 960),
        ("@a", "screen1", 960),
        ("@c", "smallscreen0", 480),
        ("@ca", "smallscreen1", 480),
    ]:
        assert shape(font, seq) == [(a.getGlyphID(name), width * 8)]
    assert "GSUB" in f
    return target.stat().st_size


def experiment(tmp):
    cli = Path("target/debug/typeface").resolve()
    app = tmp / "demo"
    subprocess.run([cli, "init", "--typeset", app], check=True)
    for args in ([], ["--theme", "gruvbox-light"], ["--viewport", "compact"]):
        subprocess.run(
            [cli, "build", *args], cwd=app, stdout=subprocess.DEVNULL, check=True
        )
    d = app / "dist"
    a, b, c = [d / f"portfolio-{k}.ttf" for k in ("dark", "light", "compact")]
    dark, light = TTFont(a), TTFont(b)
    assert dark.getTableData("glyf") == light.getTableData("glyf")
    dark["CPAL"].palettes.append(light["CPAL"].palettes[0])
    pair = tmp / "pair.ttf"
    dark.recalcTimestamp = False
    dark.save(pair)
    validate(pair)
    result = {
        "dark": a.stat().st_size,
        "light": b.stat().st_size,
        "compact": c.stat().st_size,
        "two_palettes": pair.stat().st_size,
        "palettes_after_ots": len(
            sanitize(pair, tmp / "pair-clean.ttf")["CPAL"].palettes
        ),
        "combined_viewports": combined(a, c, tmp / "combined.ttf"),
    }
    root = Path("examples/directory/dist")
    file = root / "directory.ttf"
    meta = json.loads(TTFont(file).getTableData("TFAC"))
    assert meta == json.loads((root / "manifest.json").read_text())
    clean = tmp / "clean.ttf"
    result["ots_preserves_TFAC"] = "TFAC" in sanitize(file, clean)
    for state in meta["states"]:
        s = state["sequence"]
        assert shape(hb.Font(hb.Face(clean.read_bytes())), s) == shape(
            hb.Font(hb.Face(file.read_bytes())), s
        )
    result["applications"] = [
        v["target"] for v in meta["destinations"] if v["kind"] == "ExternalApplication"
    ]
    assert len(result["applications"]) == 5
    result["publication_bytes"] = {
        ext: sum(
            f.stat().st_size for f in root.rglob("*." + ext) if f.stem != "specimen"
        )
        for ext in ("svg", "txt", "html")
    }
    result["directory_bytes"] = file.stat().st_size
    return result


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        data = experiment(Path(d))
        print(json.dumps(data, indent=2))
        Path("target/typeset-experiments.json").write_text(
            json.dumps(data, indent=2) + "\n"
        )
