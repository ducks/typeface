"""Shared deterministic SFNT and route substitution writer."""

import io
import json

from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib import TTFont, newTable
from hyperemit import attach


def serialize(
    meta,
    ids,
    glyphs,
    metrics,
    cmap,
    layers,
    colors,
    copyright,
    license_text,
):
    order = [".notdef", *ids.values()]
    order += sorted(glyphs.keys() - set(order))
    h = meta["height"] * 8
    family = meta["family"]
    theme = meta["theme"]
    states = meta["states"]
    fb = FontBuilder(h)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=h, descent=0)
    fb.setupOS2(sTypoAscender=h, sTypoDescender=0, usWinAscent=h, usWinDescent=0)
    fb.setupNameTable(
        {
            "familyName": family,
            "styleName": "Regular",
            "fullName": family + " Regular",
            "uniqueFontIdentifier": family + " " + meta["version"] + " " + theme,
            "version": "Version " + meta["version"],
            "psName": family.replace(" ", "") + "-Regular",
            "copyright": copyright,
            "licenseDescription": license_text,
        }
    )
    fb.setupPost()
    font = fb.font
    font["head"].created = font["head"].modified = 3786912000
    font.recalcTimestamp = False
    font["COLR"] = buildCOLR(layers, version=0, glyphMap=font.getReverseGlyphMap())
    font["CPAL"] = buildCPAL(
        [[tuple(v / 255 for v in bytes.fromhex(c[1:])) + (1.0,) for c in colors]]
    )
    rules = []
    for depth in range(1, 9):
        step = [
            f"sub {ids[s['route']]} {cmap[ord(key)]} by {ids[target]};"
            for s in states
            if len(s["sequence"]) == depth
            for key, target in s["keys"].items()
        ]
        if step:
            rules.append(f"lookup level{depth} {{ {' '.join(step)} }} level{depth};")
    if rules:
        addOpenTypeFeaturesFromString(
            font,
            "languagesystem DFLT dflt; languagesystem latn dflt; feature rlig { "
            + " ".join(rules)
            + " } rlig;",
        )
    attach(font, meta)
    font["TFAC"] = newTable("TFAC")
    font["TFAC"].data = json.dumps(meta, sort_keys=True, separators=(",", ":")).encode()
    out = io.BytesIO()
    fb.save(out)
    out.seek(0)
    TTFont(out, checkChecksums=2).ensureDecompiled()
    return out.getvalue()
