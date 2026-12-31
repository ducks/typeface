# OpenType capability matrix

Supported means directly expressible in the format. Constraints indicate limits relevant to this compiler. Host dependent requires an application decision. Unverified marks an experiment still to run. See [environment evidence](compatibility-matrix.md).

|Technique|Classification|Application consequence|
|---|---|---|
|[GSUB](https://learn.microsoft.com/en-us/typography/opentype/spec/gsub) ligature|Supported with constraints|Type 4 can consume a screen and a key within a run. Order longer competing matches first or avoid conflicts by construction.|
|Context and chained context|Supported with constraints|Types 5/6 invoke other lookups on matched positions. Backtrack and lookahead constrain context. No guarantee of a paragraph-wide buffer.|
|[Lookup ordering](https://learn.microsoft.com/en-us/typography/opentype/spec/chapter2)|Supported with constraints|Use ordered lookup indices in a single feature. Do not rely on recursive reapplication, feature source order across shaping stages or arbitrary context length.|
|[GPOS](https://learn.microsoft.com/en-us/typography/opentype/spec/gpos)|Supported|Adjusts glyph positions and advances, unsuitable for line or page layout.|
|[GDEF](https://learn.microsoft.com/en-us/typography/opentype/spec/gdef)|Host dependent|Glyph classes guide lookup filtering. Ligature caret coordinates can suggest stops but cannot force editor deletion units.|
|[TrueType glyf](https://learn.microsoft.com/en-us/typography/opentype/spec/glyf)|Supported with constraints|Quadratic contours and composite references share letters. Bound signed coordinates, point totals, component depth and offsets.|
|[CFF](https://learn.microsoft.com/en-us/typography/opentype/spec/cff)|Unverified|Cubic charstrings and subroutines could encode screens. Would need a different writer and geometry tests.|
|[COLR/CPAL](https://learn.microsoft.com/en-us/typography/opentype/spec/colr)|Host dependent|v0 layers reference palette entries or foreground. v1 paint graphs add transforms, clips and gradients. Keep a visible plain outline without a solid backing plate.|
|[SVG table](https://learn.microsoft.com/en-us/typography/opentype/spec/svg)|Host dependent|Restricted SVG glyph documents require renderer support. Do not depend on scripting or remote assets. Standalone export avoids this dependency.|
|[Variations](https://learn.microsoft.com/en-us/typography/opentype/spec/otvaroverview)|Unverified|Axes can interpolate compatible designs and select feature variations. The host chooses coordinates. No automatic history.|
|PUA cmap|Supported with constraints|Private conventions need an input method or paste and can collide with other fonts. Prefer ordinary ASCII.|
|[Metrics](https://learn.microsoft.com/en-us/typography/opentype/spec/hmtx)|Supported with constraints|Advance and side bearing differ from ink bounds. Host leading, clipping and zoom affect legibility.|
|[name](https://learn.microsoft.com/en-us/typography/opentype/spec/name) and custom tables|Supported with constraints|Name IDs carry family and notices. Private bytes can describe a graph but may disappear during sanitization.|
|[WOFF2](https://www.w3.org/TR/WOFF2/)|Unverified|Compressed web transport with transformed tables. Compare decoded shaping and custom metadata before supporting it.|
|Selection, wrapping, deletion|Host dependent|Line breaking, font fallback, script itemization, tracking or style boundaries can split the sequence. Selection usually exposes source characters.|
|Refresh, durable writes, network|Requires external runtime|Recompile outside shaping.|
|Arbitrary persistent program in standard substitutions|Unsupported|No portable event loop, I/O or mutable store.|

[Maxp](https://learn.microsoft.com/en-us/typography/opentype/spec/maxp) has a 16-bit glyph count (at most 65,535 including .notdef). Layout offsets can overflow earlier. Rule duplication grows with lookup depth, geometry with unique placements. Limit both independently. [OTS](https://github.com/khaledhosny/ots) parses and rewrites fonts, so validate the original and exercise real loaders too. Never infer CoreText or DirectWrite behavior from a HarfBuzz result.
