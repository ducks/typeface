# Scaling experiment

Run make bench on Linux. [Measured data](measurements.json) from an Intel Core i7-7700K with Cargo 1.100.1, Python 3.14.10, FontTools 4.69.1 and HarfBuzz 15.0.0. Each fixture is a breadth-first decimal tree with a shared logo, rule and paragraph and a numbered title. It deliberately holds page density constant. No link lists are drawn.

|Routes|Build s|TTF bytes|Glyphs|Lookups|Median shape µs|Peak KiB|Nested bytes|Validation|
|---:|---:|---:|---:|---:|---:|---:|---:|---|
|5|0.221|32,268|148|1|1.497|41,320|29,808|pass|
|25|0.338|56,264|213|2|1.661|43,108|43,964|pass|
|100|0.899|144,196|438|2|1.626|49,940|94,996|pass|
|500|3.814|618,732|1,638|3|1.744|130,388|372,732|pass|

One release invocation per size, including Python startup, entry specimen, packaging, FontTools reparse and rustybuzz validation. External OTS and HarfBuzz validation and the alternate encoding are outside the timer. Peak is Linux RUSAGE_CHILDREN ru_maxrss in a fresh parent, the largest individual child high-water mark including reaped descendants, not simultaneous summed RSS. Shape latency includes Python buffer construction and result conversion over 1,000 calls on the last route using an already loaded face. Build times vary with load. A concurrent Docker build coincided with an earlier 8.779 s sample at 500.

At 500 routes glyf occupies 527,438 bytes (85%), GSUB 4,322, TFAC 27,869 and COLR 9,014. Shared letter outlines stop the contours themselves growing per letter, but every placement occurs in both a layer and the monochrome screen. The alternate writer in tools/bench.py replaced each monochrome list with references to its existing ink layers. Flattened coordinates matched and the rewritten fonts passed HarfBuzz, FontTools and OTS. Saving 246,000 bytes at 500 (39.8%) justifies testing nested depth on real hosts before changing the default. This measures storage. CPU attribution between repeated bound calculations, text outlining, graph traversal and serialization needs profiling.

No format failure observed through 500 on this fixture. Tests reject 513 routes and a nine-edge path at explicit compiler limits. Long words and overflowing viewports fail earlier regardless of graph size. More text, alphabets, arbitrary flag combinations and different depths need separate experiments. These timings do not bound general applications.
