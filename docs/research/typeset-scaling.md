# Typeset performance and experiments

Reproduce with make bench and make experiments. [Raw timings and table lengths](typeset-measurements.json) · [Density](density.json) · [Packaging and recovery](typeset-experiments.json) · [0.1 baseline](../milestones/02-baseline.md)

## Scale

Linux, Intel Core i7-7700K, Cargo 1.100.1, Python 3.14, FontTools 4.69.1 and HarfBuzz 15. The fixture uses a shared Article component with a heading, rule, label, Placeville paragraph and caption. Index nodes carry the same body and route keys. A decimal tree reaches terminal records generated from JSON. No expensive list of every destination is drawn. Use this as a reproducible content mix. It does not predict the density of every application.

|States|Full build ms|Cold ms|Warm ms|TTF bytes|Glyphs|Lookups|Peak KiB|Median shape µs|
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|5|264|261|251|47,432|186|1|56,064|1.726|
|25|330|315|301|84,128|231|2|57,312|1.938|
|100|563|550|492|219,792|381|2|62,372|1.849|
|500|1,822|1,759|1,468|949,004|1,181|3|91,256|2.056|
|1,000|3,769|3,286|2,992|1,860,052|2,181|3|128,380|2.190|

Full builds include CLI startup, all SVG, text and HTML exports, font generation and publication. Cold and warm are two font-only bench passes with new Python processes, a shared command-private layout cache and full serialization. Timings include rustybuzz verification. The independent HarfBuzz, FontTools and OTS checks ran afterward and passed in every row. Single wall-clock samples fluctuate with load. Peak is the largest child ru_maxrss across the benchmark and build from a new parent per row. It excludes the final validation and is not the sum of concurrent memory. Latency is the median of 1,000 uharfbuzz calls on the last sequence, including buffer and result creation.

|States|Parse ms|Resolve ms|Layout cold/warm ms|Glyph generation ms|Serialize ms|
|---:|---:|---:|---:|---:|---:|
|5|1.3|0.5|5.8 / 1.7|11.5|22.3|
|25|1.7|2.1|19.8 / 7.3|32.9|38.8|
|100|3.0|8.3|75.6 / 29.7|114.1|113.7|
|500|18.6|41.3|378.1 / 143.9|556.5|468.9|
|1,000|57.9|83.6|784.0 / 322.8|1,103.9|892.2|

Parse includes theme, collection parsing, template expansion and declaration checks. Resolve binds nodes and slots. Layout includes key computation and JSON cache I/O. Serialization includes reopening. The remainder includes interpreter startup, graph exchange, loading type assets, validation and file operations. Warm cache hits covered all unchanged pages. A two-page watcher test confirmed one hit after changing only the other page. The 1,000-page layout savings translated to 294 ms end-to-end on this run. This supports scoped scene caching. A persistent font cache would require a separate trust and invalidation design.

At 500 states the previous experiment recorded 3,814 ms, 618,732 bytes, 1,638 glyphs and 1.744 µs. The new workload ran faster with fewer glyphs, but produced 53% more bytes and a slower measured shape. The older pages were shorter and carried very little semantic information. These are different workloads. At 500 the new glyf table was 394,698 bytes versus 527,438 before, while TFAC grew from 27,869 to 492,230 bytes. Metadata now costs more than the outlines. GSUB remained 4,322 bytes. Store less redundant geometry metadata or share structure in a future schema before pursuing smaller route rules.

## Experiments A–G

**A · Reuse.** A 100-page flat build kept the same source outlines and layout, disabled ink-list sharing and repeated placements in each monochrome base. It measured 401,796 bytes, 678 glyphs and 264,108 bytes of glyf. Nested composition reduced these to 219,792, 381 and 87,924. Shared layer placements and nested references saved 45.3% overall. A dense case with tripled body copy and per-record labels grew to 356,852 bytes. A repeated vector pattern produced 230,088. A four-way tree used four lookups and 218,796 bytes. The light variant was 219,896 and compact 219,832. The [ADR](../adr/004-geometry.md) explains the selection and cursor tradeoffs.

**B · Themes.** The two-page starter had identical outlines in dark and light. Separate fonts occupied 37,660 and 37,764 bytes. A research copy with both CPAL palettes occupied 37,680 bytes. OTS retained both palettes and the copy passed shaping. No automatic palette switch was tested. The extra palette needs host support, and artwork can differ between themes. The monochrome fallback follows host ink without a background or accent. Variation axes would require another host control and a separate outline interpolation experiment. Ship separate fonts.

**C · Viewports.** The same starter used 37,700 bytes in compact. A disposable combined font kept both pools, one em, a common input alphabet and conditional advances. Manual @ and @a rendered desktop states, @c and @ca rendered compact at advances of 7,680 and 3,840 font units respectively. HarfBuzz and OTS accepted the 46,356-byte prototype. It uses a reserved key and lacks unified metadata. This is a manual choice with one shared height. It cannot infer the window size. No combined font ships.

**D · Density.** Adjacent measured samples put 33 states at 98,576 bytes and 34 at 100,396. At 528 the file was exactly 1,000,000 bytes and at 529 it reached 1,001,828. At both 5 MB and 10 MB the 1,024-state guard intervenes before this fixture fills the budget. The largest validated file in this sweep was 1,903,916 bytes. These are decimal budgets, not universal maxima. Text, path complexity, font repertoire, metadata volume and navigation depth can bind sooner.

**E · Semantic recovery.** Independent FontTools extraction matched the directory sidecar, including identity, route titles, nested component boxes, text, destinations and theme tokens. OTS 9.2.0 removed TFAC and preserved both route shapes. A compatible host must check for the table or obtain a matching manifest. A glyph alone has no reliable semantic inverse.

**F · Publication.** The directory compiled to a 54,364-byte font, 126,274 bytes of route SVG, 656 bytes of reading-order text and a 1,519-byte HTML index referencing those SVGs. These sizes exclude duplicate entry aliases. All targets share component resolution and layout. Both graphics formats use the same quantized paths. The HTML and text exports expose the original strings.

**G · Links.** FontTools recovered five ttps identifiers from the original directory TTF. The browser rendered the labels without opening anything. No protocol was implemented. Tests reject credentials, query strings and script schemes.

## Failures and qualifications

The first light benchmark failed because bench lacked a theme flag. The CLI was corrected and the case rerun. An isolated density invocation without the environment on PATH could not import uharfbuzz. Running through Make supplies the environment. The first same-color comparison still reused layer lists in the flat control. The final flat result disables both forms of sharing. The combined-viewport prototype and palette pair were validated as binary experiments only. The production variants have separate host measurements.
