# Typeset baseline · before implementation

Audited the local 0.1.0 working tree on main (intent-to-add files, no commit yet). Reviewed the preceding completion report against the actual sources, [reference audit](../research/discourse-font-audit.md), [capabilities](../research/opentype-capabilities.md), architecture and ADRs 001–002. No separate Milestone 1 report file was present.

Ran make check browser pango. All 3 Rust tests and 5 Python integrations passed, plus lint, docs, both example exports, FontTools, OTS and all 12 shaped paths in rustybuzz and HarfBuzz. Chromium 158 exercised live input, Backspace, selection and forced monochrome on Hello Glyph. Pango 1.58.2 rendered all five full strings. Largest channel mean errors against SVG were 0.010 and 1.325 respectively. Other editors remain unverified.

Rebuilt each example with the release CLI and inspected the TTF with inspect --json. One wall-clock run per project on Linux. Peak KiB uses fresh-process RUSAGE_CHILDREN before inspection. Median of 1,000 uharfbuzz calls on the last route includes buffer creation.

|Project|States|Seconds|Bytes|Glyphs|Lookups|Shape µs|Peak KiB|
|---|---:|---:|---:|---:|---:|---:|---:|
|Hello Glyph|5|0.259|42328|234|2|1.757|41788|
|Portfolio|7|0.379|57908|297|1|2.536|43012|

The original [synthetic series](../research/measurements.json) ends at 500 states, 618732 bytes, 3.814 s, 130388 KiB. The experimental rewrite saved 39.8% using nested ink layers. It lacked live host checks. The audit found no component properties, data loader, Unicode paragraph shaper, SVG importer, watch mode or dependency cache. A TOML record and named blocks resolve in Rust to ASCII character marks and rules at eight units per logical pixel. Tree traversal rejects aliases and depth over eight. The Python backend copies DejaVu outlines, duplicates placements between fallback and color, emits one rlig lookup per depth and embeds a small TFAC graph. Exports were written before shaping verification. Editor selection recovered commands only. No runtime or ZIP behavior was inherited from Forum Alphabet.

Keep that authoring path available. Add a versioned structured TOML layer, share the route compiler, output writer and shape gates, extend scenes for shaped runs and vector geometry, stage builds, then measure the optimization with real hosts. Retain independent sidecars and separate variants until combined rendering is demonstrated.
