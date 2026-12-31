"""Local application font tests. No system font installs or remote assets."""

import base64
import io
import json
import os
import shutil
import statistics
import subprocess
import time
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright
from scaling import fixture

root = Path("target/compat").resolve()
root.mkdir(parents=True, exist_ok=True)
fixture(root, 500, "normal")
subprocess.run([Path("target/debug/typeface").resolve(), "build"], cwd=root, check=True)


def compare(browser, path, mono):
    f = TTFont(path, recalcTimestamp=False)
    m = json.loads(f.getTableData("TFAC"))
    if mono:
        del f["COLR"], f["CPAL"]
    buf = io.BytesIO()
    f.save(buf)
    font = base64.b64encode(buf.getvalue()).decode()
    page = browser.new_page(viewport={"width": 800, "height": 960})
    page.route("**/*", lambda route: route.abort())
    page.set_content(f"""<style>@font-face{{font-family:Demo;src:url(data:font/ttf;base64,{font})}}
    body{{margin:0}}#edit{{font:480px/480px Demo;white-space:pre;height:480px;caret-color:transparent;outline:none}}</style>
    <div id="edit" contenteditable spellcheck="false"></div><div id="ref"></div>""")
    edit = page.locator("#edit")
    assert page.evaluate("document.fonts.load('480px Demo').then(f=>f.length)") == 1
    edit.focus()
    last = m["states"][-1]["sequence"]
    prev = ""
    errors = []
    times = []
    for seq in ["@", last, last[:-1], last, last[:-1], last]:
        state = next(s for s in m["states"] if s["sequence"] == seq)
        start = time.perf_counter()
        if seq.startswith(prev):
            page.keyboard.type(seq[len(prev) :])
        else:
            page.keyboard.press("Backspace")
        image = (
            Image.open(io.BytesIO(page.screenshot()))
            .convert("RGB")
            .crop((0, 0, 800, 480))
        )
        times.append(round((time.perf_counter() - start) * 1000, 1))
        assert edit.inner_text() == seq
        prev = seq
        name = state["route"].replace("/", "_")
        svg = path.parent / (
            ("specimens/gruvbox-dark-desktop/" + name + ".svg")
            if "viewport" in m
            else name + "-dark.svg"
        )
        ref = page.locator("#ref")
        ref.evaluate("(e,s)=>e.innerHTML=s", svg.read_text())
        if mono:
            ref.evaluate(
                """e=>{e.querySelector('rect').remove(); e.querySelectorAll('g').forEach(g=>g.setAttribute('fill','black'))}"""
            )
        expected = (
            Image.open(io.BytesIO(page.screenshot()))
            .convert("RGB")
            .crop((0, 480, 800, 960))
        )
        errors.append(
            round(max(ImageStat.Stat(ImageChops.difference(image, expected)).mean), 3)
        )
    assert max(errors) < 2, errors
    page.keyboard.press("Control+a")
    assert page.evaluate("getSelection().toString()") == last
    print(
        browser.version, path.name, mono, errors, statistics.median(times), flush=True
    )
    page.close()


with sync_playwright() as pw:
    for browser in [
        pw.firefox.launch(executable_path=os.environ.get("PLAYWRIGHT_FIREFOX")),
        pw.chromium.launch(executable_path=shutil.which("chromium")),
    ]:
        for path in [
            Path("examples/hello-glyph/dist/hello-glyph.ttf"),
            root / "dist/field.ttf",
        ]:
            for mono in [False, True]:
                compare(browser, path, mono)
        browser.close()
