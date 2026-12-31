# Compiler architecture · 0.3

The Rust CLI in src/main.rs selects a parser. Unversioned manifests retain the original strict serde model, ASCII layout in src/layout.rs and tools/backend.py. The output model and tests for Hello Glyph stay available. Typeset starts with `typeset=2`. The CLI embeds the reviewed Python modules, fonts and design library at compile time and extracts them into a private temporary directory for each command. Python 3 runs in isolated mode. No project directory is added to the module path.

|Pass|Contract|Implementation|
|---|---|---|
|Parse and bind|Named TOML declarations, theme, file hashes, local record sets and selected viewport|tools/typeset/project.py|
|Application IR|Page IDs, titles, parameter and slot schemas, conditional node trees, local keys, generated record contexts|Project and component definitions|
|Graph|Rust receives only titles and transitions. Returns canonical ordered State records to the authoring process.|src/lib.rs route_graph, src/typeset.rs pipes|
|Expansion|Scoped component calls, typed properties, slots, field references, iteration and conditions become concrete nodes with expansion traces.|tools/typeset/components.py|
|Layout|HarfBuzz measurements, placement, line breaks and geometric boxes become a Scene of positioned outline references, shapes, logical colors and reading-order text.|tools/typeset/layout.py|
|Allocation|Convert fonts and paths to TrueType contours. Reuse outlines and matching paint groups. Form one nested composite per route and color layers.|tools/typeset/emit.py|
|Serialization|Ordered glyphs, cmap, metrics, COLR v0, CPAL, GSUB, TFAC and HYPT.|tools/fontwriter.py shared by both formats|
|Validation and publication|FontTools reparse, independent ttf-parser counts and rustybuzz checks on all states. Validate the release pair, stage all files and swap the output directory.|src/typeset.rs and src/main.rs|

The Application IR has no target glyph IDs. Scene glyph references identify a source face and shaped outline, independent of the output glyph numbering. The SVG exporter draws the same quantized contours used by glyf. TXT and HTML consume the reading order and geometry alongside it. Final SVG emission currently depends on the TrueType quantizer. A PDF target could reuse the outline placements. Source layout is separate from eventual distribution, rendering and host policy.

## Coordinates

The origin is the viewport's top left. Layout dimensions are integers. Shaped positions are rounded to eighths, with positive y downward. The writer flips y for the font. At height H the em and ascent are 8H, descent zero. Screen advances are 8W. At host size S the logical height is S and the advance is S × W / H before host tracking and line layout. A 960 × 640 view at 320 px consumes 480 × 320 pixels. Each named viewport is compiled independently. A host may choose an artifact explicitly.

## Incremental work

The dev watcher hashes project paths and bytes on a 450 ms polling interval, ignoring hidden, target and dist trees. Its limits are 4,096 entries including directories and 128 MiB in total. Every change reparses the snapshot and resolves all calls. The cache key covers compiler version, dimensions, selected palette, asset hashes and concrete node tree, including resolved data. A changed record need only invalidate pages whose bound output changes. The cache holds JSON scenes in the private per-command directory, never deserializes code, and drops obsolete entries after a successful pass. Restart dev for an empty cache. Regular build is always clean. No compiled font is reused. Allocation, whole-font serialization and exports still run each pass.

Both compilers stage before publication. See the [release and reader guide](../hypertype.md) for the atomicity contract. The compiler maps reading order to a separate public document in tools/hyperemit.py. The standalone hypertype_core package imports no compiler code. Its validation path also checks the release before publication.

## Boundaries

Shaping only maps source input through the graph. The host supplies editing, font choice, rendering, line breaking and accessibility. No protocol, client, executable trailer or remote data step is included. See [profiles](runtime-model.md), [metadata](metadata.md), [design decisions](../adr/003-typeset.md) and [composition measurements](../adr/004-geometry.md).
