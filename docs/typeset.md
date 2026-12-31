# Typeset 2 · authoring reference

Start with the [two-screen tutorial](tutorial.md). The source language is TOML with a version marker. Use [the portfolio](../examples/portfolio/typeface.toml) as a project template. Commands run in the directory containing typeface.toml.

## Project conventions

|Path|Role|
|---|---|
|typeface.toml|Identity, entry, variants, imports and explicit input maps|
|app/*.toml|Page records and collection templates|
|components/*.toml|Shared layouts and component declarations|
|themes/*.toml|Token trees with optional inheritance|
|data/|Local snapshots supplied by the author|
|assets/|Licensed SVGs and static TrueType sources|
|dist/|Compiler output, safe to regenerate. No automatic public directory copy.|

Use UTF-8 and unique keys. At the root specify typeset=2, name, version, family, slug, entry, theme and viewport. A short ASCII installation family starts with a letter and may contain spaces or digits. A slug starts with a lowercase ASCII letter or digit and permits hyphens, up to 48 characters. Reserve room for variant suffixes. Use lowercase route segments with the same character set. Avoid spaces or underscores in routes. The root layout name is optional.

Imports are explicit arrays of project-relative file paths, e.g. `imports=["@gpd/components.toml","app/pages.toml"]`. Imported documents may contain imports, components, pages and generate. Names share a namespace per declaration type. No last-writer precedence. Importing a file twice is an error. The @gpd prefix addresses the compiler's fixed library.

## Pages, components and slots

A page has a title, a nonempty body array, optional keys and a layout override. Nodes are inline TOML tables. A custom component has a body, a params table, optional defaults and an optional list of required slot names. Set layout to a component declaring a content slot.

```toml
[components.Card]
params={title="String",size="Int",featured="Bool"}
defaults={size=22,featured=false}
slots=["summary"]
body=[{kind="Stack",gap="$spacing.sm",children=[
  {kind="Badge",text="Featured",when="$props.featured"},
  {kind="Heading",text="$props.title",size="$props.size"},
  {kind="Slot",name="summary"}
]}]

[pages.home]
title="Work"
body=[{kind="Card",props={title="Typeset",featured=true},slots={summary=[
  {kind="Text",text="A compiler for font applications."}
]}}]
```

Types are String, Int, Bool, Route, Color and Asset. Route checks that the ID exists, Color checks the selected palette and Asset checks the named SVG map. Omitted properties require defaults. Extra properties and unknown slots fail. A component body has its own props scope alongside page, app, viewport, theme and data. Pass a record field as a property. Slot contents resolve in the caller's scope. Component cycles are rejected before expansion.

Use a dollar prefix for a typed reference, such as `size="$props.size"`. Braces interpolate scalars into strings, e.g. `text="{page.sequence}  /  {page.title}"`. Page fields are id, title, sequence and home. Viewport fields are name, compact, width and height. The compact flag tests the name "compact". Use `when="$page.home"`, or `when="$viewport.name",equals="desktop"`. Expressions have no arithmetic, calls or script evaluator.

## Data and static routes

```toml
[data]
projects="data/projects.json"
notes="data/notes.md"

[pages.projects]
title="Projects"
body=[{kind="For",each="data.projects",sort="name",as="project",children=[
 {kind="Link",text="$project.name",to="work/{project.id}"}
]}]

[generate.work]
parent="projects"
each="data.projects"
title="$item.name"
body=[{kind="Text",text="$item.description"},{kind="Back"}]
```

Connect projects to the entry, e.g. `keys={p="projects"}`. Use records like `[{"id":"atlas","key":"1","name":"Atlas","description":"An index of maps."}]`. This yields work/atlas at @p1. ID and key come from the record, so reordering the collection cannot silently change an address. Under a given parent no key may appear twice. Templates support where and sort. Both the graph and all generated link targets are checked.

JSON and TOML preserve object fields, CSV uses the first row as names and yields strings. Markdown accepts TOML frontmatter between lines containing +++ and exposes body as plain text. Markdown markup is literal. A JSON object with a projects array imported as snapshot is accessible at data.snapshot.projects.

For loops bind item by default, or the requested as name, and a one-based index. Use `where={published=true}` for exact equality, `sort="name"` for ascending stable order, and `group="language"` for first-seen groups with name, count and items. Filter, sort, then group. Dot paths access nested fields. Formatters include `{item.n|number}`, `{item.iso|date}` for YYYY-MM-DD, `{item.title|truncate:32}` counting code points including the ellipsis, and `{item.note|default:none}`. No implicit shortening of descriptions.

The [fixture adapter boundary](../examples/portfolio/data/projects.json) is an ordered array of id, key, name, language and description. A future Duckboard preprocessor can replace that file after assigning stable unique keys. No fetch occurs during compilation. Keep secrets and private fields out of publication inputs.

## Standard components

|Kind|Behavior and additional fields|
|---|---|
|Box, Container, Section|Vertical children with measured bounds. Section and Container retain their role in metadata.|
|Stack|Top-to-bottom children with gap.|
|Row|Equal-width horizontal children, height of the tallest child.|
|Grid|Positive columns, child span, wrap to the next row when a span cannot fit.|
|Spacer|Empty measured space, default 16 high.|
|Divider, Line|Filled horizontal rule, default height 1.|
|Heading, Text, Label, Caption|Text at default sizes 38, 20, 15, 14. Heading and Label use bold.|
|Code|17-unit monospaced text.|
|Quote|Body text with paired quotation marks.|
|Link|Required to, optional text. Local targets need a direct key. External targets show the identifier with an arrow.|
|Navigation, Menu|One line per outgoing key in key order. Optional active key takes the accent color.|
|Breadcrumb|Titles of all route prefixes separated by slashes. Informational only.|
|Back|Parent hint with optional text. Requires a parent and a host capable of deleting the last character.|
|Pagination|A labeled transition to a prepared next page using to and optional text.|
|List, DefinitionList|Items as strings or pairs. Bullets or name/value lines.|
|Table|Rectangular rows, up to 12 equal columns, measured row heights.|
|Badge|Bracketed bold text.|
|Metric|Value followed by text.|
|Progress|Horizontal fill for numeric value from 0 to 100, with a semantic percentage.|
|Rectangle, Circle|Filled box, optional radius on rectangles. A circle needs equal dimensions.|
|Path|Closed d path in a 100 × 100 design box.|
|Icon, Image|Fit an asset into the given width and height while preserving aspect ratio. Supply alt.|
|Pattern|Repeat an SVG asset in square tile cells across its entire region. Choose a tile dividing both dimensions.|
|Page, Layout, Header|Vertical containers with distinct measured semantic roles.|
|Footer|15-unit closing text.|
|Slot|Expand the named caller-provided node array.|

Layout containers require nonempty children. Named application components can combine the above. See the [actual sheets](../examples/catalogue/sheets.toml) and [shared GPD library](../library/gpd/components.toml).

## Layout and typography

Use integer logical units. Each box gets the available width by default. Set width, height, min_width, max_width, min_height and max_height as needed. Text, Label, Heading, Code, Caption and Footer accept `width="fit"` for their measured width up to the parent limit. Height normally follows the contents. Padding is inside, margin outside. Gap separates children or list entries. Justify positions a narrower box left, center or right in its allocation. Align positions text inside the line. No flex weights, absolute positioning or browser reflow. A grid uses integer cells and leaves any division remainder on the right.

Overflow fails with measured dimensions. Explicit `clip=true` discards whole ink marks crossing the clip rectangle. This is coarse clipping, including at partial glyph edges. Semantic text stays complete. Prefer pagination for meaningful content. Very long unbroken words require a wider column or an explicit content edit.

Set family, weight (400 or 700), size (6–128), leading (baseline spacing), tracking (−12 to 12) and color. Default leading is the ceiling of 1.28 times size. Paragraph breaks use newline. Whitespace within a line collapses. HarfBuzz shapes candidate and final lines, including kerning, combining marks and font-provided ligatures. It works on left-to-right runs in the selected face, falling back per scalar to sans at the same weight and then regular. Tracking applies after nonzero advances. A fallback boundary can break a grapheme. Missing glyphs fail with the Unicode scalar. Bidirectional runs are rejected. There is no full Unicode line-breaking algorithm, complex-script guarantee, emoji sequence support, color source paint import or variable instancing.

## Tokens, themes and assets

```toml
[themes]
gruvbox-dark="@gpd/dark.toml"
gruvbox-light="@gpd/light.toml"
[viewports.desktop]
width=960
height=640
[viewports.compact]
width=480
height=640
[tokens.colors]
accent="#d65d0e"
[assets.mark]
path="assets/mark.svg"
license="My own illustration"
```

Themes are TOML files. A root `extends="gruvbox-dark"` in another theme selects its parent by name. Merge parent, child and application overrides in that order. Resolve aliases after merging. Circular references fail. A palette requires colors.background, foreground, accent, muted and border as six-digit hex colors. Use color="accent" or color="$colors.accent". Other scalar namespaces are open. The [GPD theme](../library/gpd/dark.toml) defines typography, spacing, geometry, dimensions, patterns and illustrations. The light child switches palette and mark. GPD's shared Shell fixes outer margins at 40 and a 34-unit masthead in both variants. The same 880-unit desktop content width becomes 400 in compact. Navigation has no underline. Static documentation anchors change color on hover. The font has no hover events.

The built-in families are sans-400, sans-700 and mono-400. Configure a licensed local face with a table such as `[fonts.display-700]`, a path and a license string. Set `family="display",weight=700` on the heading. Vault Alarm can be used locally only with appropriate permissions and supported static TrueType outlines. There is no bundled proprietary font.

SVG assets need a viewBox and 1–64 direct path, circle or rect children. Use currentColor or a six-digit hex fill, simple closed contours and no XML preamble. Geometry is fitted and quadraticized. Simple nested even-odd contours are reoriented for TrueType. Layers are grouped by paint in first-use order. Avoid interleaved overlapping colors, self intersections, transforms, gradients, strokes, text, CSS, raster images and references. See [security and licensing](security.md).

## Debugging

Use `typeface check --diagnostics-json`. Errors include a stable category, file, route and expansion trace when available. TOML parsing gives native locations. Semantic positions locate a matching declaration or token in the active file and may point to the first repeated name. Validation stops at the first error. Restore a broken input in dev mode for a new pass. TYP011–013 indicate properties or slots, TYP014–015 expansion, TYP020–022 themes, DAT002 fields, ROU001–002 routes, NAV001–002 destinations, TXT002–003 typography and LAY013–014 overflow. Unused application components warn with TYP101. The shared standard library is excluded from this warning. Unknown external assets and unsupported SVG fail at build time.
