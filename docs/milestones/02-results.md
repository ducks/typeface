# Typeset completion report

The [baseline](02-baseline.md) was measured before implementation. The compiler retains the unversioned authoring path and adds [Typeset 2](../typeset.md), with independent graphics, text and HTML outputs from the same layout. The release is local. No GitHub profile, domain, external data service or remote repository was updated.

|Source|Default output in dist|States|Bytes|
|---|---|---:|---:|
|[Hello Glyph](../../examples/hello-glyph/typeface.toml)|hello-glyph.ttf|5|42,328|
|[Portfolio](../../examples/portfolio/app/pages.toml)|portfolio-dark.ttf|16|137,584|
|[Catalogue](../../examples/catalogue/sheets.toml)|catalogue-dark.ttf|10|106,536|
|[Placeville](../../examples/placeville/typeface.toml)|placeville-ivory.ttf|8|71,608|
|[Directory](../../examples/directory/typeface.toml)|directory-dark.ttf|2|54,364|

The local build, separate Nix checkout and Docker image produced byte-identical fonts for all 15 output names, including four default aliases. Rust unit tests and Python integrations cover both schemas. The [compatibility matrix](../research/compatibility-matrix.md) separates binary checks, browser keyboard tests and Pango evidence. [Scaling](../research/typeset-scaling.md) records raw data, alternate encodings, failed attempts and the limits of these measurements.

## Research answers

1. **Can one compiler express realistic applications?** Yes for bounded, static directories, portfolios and specimen books. Their pages and branding live in project files. The CLI has no per-project rendering cases.
2. **Does reuse affect size?** Yes. The 100-page control shrank 45.3% with shared ink lists and a nested monochrome outline. Reusing a source component produces savings only where its resulting geometry is shared.
3. **How large?** 1,024 field-note screens compiled and passed independent shaping and sanitation in 1.90 MB. That is the configured state limit. It is not a guarantee about every editor or every layout.
4. **Can identities share infrastructure?** Yes. GPD and the Placeville municipal design use the same flow, asset, shaping and publication pipeline.
5. **Do semantics survive?** Names, text, component bounds and the navigation graph survive in TFAC and sidecars. Sanitization stripped the custom table.
6. **Can external destinations survive independently of rendering?** Yes. Independent extraction recovered five application references with no geometry analysis. They are inert labels and typed records.
7. **What belongs to a host?** Editing, deletion granularity, application selection, history, clipboard, semantic accessibility, hover, artifact acquisition and authorized external actions.
8. **What cannot pure OpenType provide here?** Portable network I/O, durable writes, general event dispatch, independent access to the viewport, arbitrary dynamic search or an unbounded mutable application.

## Limits and next steps

Diagnostics are fail-fast. Some semantic locations are approximate. Grid widths use equal tracks and clipping drops whole marks. Font fallback is scalar-based, SVG support is intentionally narrow, and full bidi, raster sources and variable instances are outside this implementation. The watcher re-resolves all components, and publication still serializes the complete font. Metadata is now the largest table in the large fixture. Test more native editors and group repeated semantic structure before increasing limits.

For [Milestone 3](../plan.md) start with a transport-independent Hypertype conformance fixture. Define typed destinations and capability negotiation, stable identity and version fields, detached manifest integrity, unknown-schema behavior, semantic reading order and explicit consent requirements. Include both original and sanitizer-stripped application fonts. Leave network retrieval to TTPS and client interaction to World Wide Vim.
