# Your first two-screen application

Install dependencies using the [README](../README.md). From the checkout activate the environment and run make build. These commands create a fresh directory with a working application.

```sh
export PATH="$PWD/target/debug:$PATH"
typeface init portfolio --typeset
cd portfolio
typeface check
typeface build
```

The only input is [the starter manifest](../library/starter.toml). Read it from the top. The first block names the project, installation family, entry, palette and default viewport. Two themes come with the compiler. The Title component accepts a required label and a size defaulting to 34. Each route supplies its body and outgoing keys. @ already opens Hello and @a opens About.

To author it from an empty directory instead, create a directory, enter it and save the following as typeface.toml.

```toml
typeset=2
name="Small atlas"
family="Small Atlas"
slug="portfolio"
version="0.2.0"
entry="home"
theme="gruvbox-dark"
viewport="desktop"

[themes]
gruvbox-dark="@gpd/dark.toml"
gruvbox-light="@gpd/light.toml"
[viewports.desktop]
width=960
height=640
[viewports.compact]
width=480
height=640

[components.Title]
params={label="String",size="Int"}
defaults={size=34}
body=[{kind="Heading",text="$props.label",size="$props.size"}]

[pages.home]
title="Small atlas"
keys={a="about"}
body=[{kind="Stack",padding=40,gap=16,children=[
  {kind="Title",props={label="$page.title"}},
  {kind="Divider",color="border"},
  {kind="Navigation",color="accent"}
]}]

[pages.about]
title="About"
body=[{kind="Stack",padding=40,gap=16,children=[
  {kind="Title",props={label="$page.title"}},
  {kind="Text",text="A map of two places."},
  {kind="Back",color="accent"}
]}]
```

Run these commands in either project.

```sh
typeface check --strict
typeface build
typeface graph
typeface inspect dist/portfolio.ttf --json
typeface build --theme gruvbox-light
typeface build --viewport compact
typeface preview
python3 - <<'PY'
from pathlib import Path
from fontTools.ttLib import TTFont
import uharfbuzz as hb
p = Path("dist/portfolio.ttf")
face = TTFont(p, checkChecksums=2)
font = hb.Font(hb.Face(p.read_bytes()))
for sequence, expected in [("@", "screen0"), ("@a", "screen1")]:
    buf = hb.Buffer()
    buf.add_str(sequence)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    assert [face.getGlyphName(i.codepoint) for i in buf.glyph_infos] == [expected]
print("Both routes shaped correctly")
PY
```

Install dist/portfolio.ttf and select the family reported by inspect. Type @ then a in one run. Backspace returns to the entry when the host removes just the a. Compare the result with dist/index.html. Change the copy, run typeface dev and save again. The last valid build stays in dist if layout fails.

To verify with the sanitizer too, run `python3 /path/to/typeface/tools/validate.py dist/portfolio.ttf` using the actual checkout path. For the next exercise move the pages into app/pages.toml and add `imports=["app/pages.toml"]` above the first table. The imported file needs just the page declarations.
