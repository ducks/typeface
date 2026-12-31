# Entering Hypertype from Typeface 0.2

Before changes, `make check browser pango` passed on Manjaro Linux. Three Rust and 16 Python tests passed. Five applications have 5 + 16 + 10 + 8 + 2 = 41 default states. All 15 TTF names including aliases passed FontTools, HarfBuzz and OTS. Chromium exercised input and deletion, 114 Typeset color states and 16 forced mono screens plus Hello Glyph. Pango/Cairo compared five Hello screens with SVG, maximum mean channel difference 1.325. These are specific tests, not general editor guarantees.

Using the preserved release binary with tools/scaling.py normal inputs yielded the following one-run measurements.

States | TTF bytes | TFAC bytes | Full ms | Glyphs | GSUB lookups
---:|---:|---:|---:|---:|---:
100|219792|99244|642|381|2
500|949004|492230|2051|1181|3
1000|1860052|983482|3927|2181|3
1024|1903916|1007176|4108|2229|3

The previous [scaling study](../research/typeset-scaling.md) recorded 2.190 µs median for shaping a single final sequence at 1000, excluding any painting, editor or input. TFAC occupied 51.87% at 500. The controlled geometry experiment saved 45.3%. The validated 1024 case hits a compiler policy cap. The previous cross-environment comparison in FINDINGS-AND-NEXT-STEPS.md found byte-identical local, Nix and Docker fonts. This baseline reran local tests only.

Rust validates a bounded tree and checks each shaped state after Python constructs composite outlines, COLR and rlig. TFAC includes layout and compiler information. The old detached JSON has equal values with different bytes. Neither identifies exact output bytes. OTS 9.2 removed TFAC. See [historical inventory](../../spec/hypertype/fixtures/legacy.sha256). Per-file publication could retain obsolete routes and mix releases on interruption. These findings motivate separate semantic and release contracts and whole-tree publication.
