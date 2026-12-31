"""Exercise an ordinary editable line. No input or navigation handlers."""

import base64
import io
import json
import shutil
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright


def pixels(locator):
    return Image.open(io.BytesIO(locator.screenshot())).convert("RGB")


root = Path("examples/hello-glyph/dist")
font = base64.b64encode((root / "hello-glyph.ttf").read_bytes()).decode()
routes = {
    s["sequence"]: s["route"] for s in json.loads((root / "routes.json").read_text())
}
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    print("Chromium", browser.version)
    page = browser.new_page(viewport={"width": 1000, "height": 1100})
    page.on("console", lambda msg: print(msg.text[:180]))
    page.set_content(f"""<style>@font-face{{font-family:Demo;src:url(data:font/ttf;base64,{font})}}
    #edit{{font:480px/480px Demo;width:880px;height:480px;white-space:pre;caret-color:transparent;outline:none}}
    #ref{{width:800px;height:480px}}</style><div id="edit" contenteditable spellcheck="false"></div><div id="ref"></div>""")
    assert page.evaluate("document.fonts.load('480px Demo').then(f=>f.length)") == 1
    edit = page.locator("#edit")
    edit.focus()
    for key, seq in [
        ("@", "@"),
        ("a", "@a"),
        ("Backspace", "@"),
        ("p", "@p"),
        ("1", "@p1"),
        ("Backspace", "@p"),
        ("2", "@p2"),
    ]:
        page.keyboard.press(key)
        assert edit.inner_text() == seq
        width = edit.evaluate(
            "e=>{let r=document.createRange();r.selectNodeContents(e);return r.getBoundingClientRect().width}"
        )
        actual = pixels(edit).crop((0, 0, 800, 480))
        page.locator("#ref").evaluate(
            "(e,s)=>e.innerHTML=s", (root / (routes[seq] + "-dark.svg")).read_text()
        )
        expected = pixels(page.locator("#ref"))
        error = max(ImageStat.Stat(ImageChops.difference(actual, expected)).mean)
        print(key, seq, width, round(error, 3))
        actual.save(root / (routes[seq] + "-chromium.png"))
        assert abs(width - 800) < 1 and error < 3
        assert actual.getpixel((1, 1)) == (40, 40, 40)
        assert (254, 128, 25) in set(actual.get_flattened_data())
    page.keyboard.press("Control+a")
    assert page.evaluate("getSelection().toString()") == "@p2"
    print("Selection OK")
    # Force a renderer without palette support by removing paint tables.
    mono = TTFont(root / "hello-glyph.ttf")
    del mono["COLR"], mono["CPAL"]
    data = io.BytesIO()
    mono.save(data)
    encoded = base64.b64encode(data.getvalue()).decode()
    page.add_style_tag(
        content=f"@font-face{{font-family:Plain;src:url(data:font/ttf;base64,{encoded})}} #edit{{font-family:Plain}}"
    )
    assert page.evaluate("document.fonts.load('480px Plain').then(f=>f.length)") == 1
    page.keyboard.press("ArrowRight")
    actual = pixels(edit).crop((0, 0, 800, 480))
    page.locator("#ref").evaluate(
        """e=>{e.querySelector('rect').remove(); e.querySelectorAll('g').forEach(g=>g.setAttribute('fill','black'))}"""
    )
    expected = pixels(page.locator("#ref"))
    assert max(ImageStat.Stat(ImageChops.difference(actual, expected)).mean) < 3
    print("Monochrome fallback OK")
    browser.close()
