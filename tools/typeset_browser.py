"""Compare color output for every Typeset sequence and a forced monochrome view."""

import base64
import io
import json
import shutil
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright


def compare(browser, path, mono=False):
    f = TTFont(path)
    m = json.loads(f.getTableData("TFAC"))
    data = path.read_bytes()
    if mono:
        del f["COLR"], f["CPAL"]
        buf = io.BytesIO()
        f.save(buf)
        data = buf.getvalue()
    width, height = m["width"], m["height"]
    page = browser.new_page(viewport={"width": width, "height": height * 2})
    font = base64.b64encode(data).decode()
    page.set_content(f"""<style>@font-face{{font-family:Demo;src:url(data:font/ttf;base64,{font})}}
    body{{margin:0}}#edit{{font:{height}px/{height}px Demo;height:{height}px;white-space:pre;caret-color:transparent;outline:none}}
    </style><div id="edit" contenteditable spellcheck="false"></div><div id="ref"></div>""")
    assert page.evaluate("document.fonts.load('32px Demo').then(f=>f.length)") == 1
    edit = page.locator("#edit")
    edit.focus()
    last = ""
    errors = []
    for s in m["states"]:
        seq = s["sequence"]
        while not seq.startswith(last):
            page.keyboard.press("Backspace")
            last = last[:-1]
        page.keyboard.type(seq[len(last) :])
        last = seq
        assert edit.inner_text() == seq
        variant = m["theme"] + "-" + m["viewport"]
        svg = (
            path.parent
            / "specimens"
            / variant
            / (s["route"].replace("/", "_") + ".svg")
        )
        page.locator("#ref").evaluate("(e,s)=>e.innerHTML=s", svg.read_text())
        if mono:
            page.locator("#ref").evaluate(
                """e=>{e.querySelector('rect').remove(); e.querySelectorAll('g').forEach(g=>g.setAttribute('fill','black'))}"""
            )
        image = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
        actual = image.crop((0, 0, width, height))
        expected = image.crop((0, height, width, height * 2))
        error = max(ImageStat.Stat(ImageChops.difference(actual, expected)).mean)
        assert error < 2, (path, seq, error)
        errors.append(error)
    print(
        path.name,
        "mono" if mono else "color",
        len(errors),
        round(max(errors), 4),
        flush=True,
    )
    page.close()


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    for path in sorted(Path("examples").glob("*/dist/*-*.ttf")):
        if path.stem == "hello-glyph":
            continue
        compare(browser, path)
    compare(browser, Path("examples/portfolio/dist/portfolio-dark.ttf"), True)
    browser.close()
