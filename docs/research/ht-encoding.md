# Identical semantic representation experiment

Run make encoding. The frozen compressed inputs in benchmarks/tfac are exact 0.2 TFAC tables from normal tools/scaling.py applications. They are local benchmark data, never decoded by a reader. Results below use CPython 3.14.10, cbor2 6.4.0, msgpack 1.2.4 and zlib level 9. One timed call per direction and a separate deterministic repeat under tracemalloc. Peak bytes cover incremental traced allocations and exclude native allocations outside Python's tracking. Encoded size excludes the sfnt directory. The next column applies deflate to each result, including a second pass on the deflate row. Each reconstruction was required to serialize to the original bytes.

States | Codec | Bytes | Further deflated | Encode ms | Decode ms | Encode peak B | Decode peak B
---:|---|---:|---:|---:|---:|---:|---:
|100|json|99244|8043|1.131|1.146|198562|561773|
|100|boxes|44614|7694|2.777|0.284|125138|186057|
|100|templates|43216|7682|1.486|0.228|112660|172019|
|100|strings|96017|9636|4.277|5.667|629168|860457|
|100|cbor|78003|7744|2.318|0.607|78387|466563|
|100|msgpack|77001|7829|0.564|0.543|339298|433080|
|100|deflate|8043|7372|2.622|1.066|400198|561773|
|500|json|492230|33617|5.881|5.515|984534|2738541|
|500|boxes|216800|32187|16.138|2.684|600814|845067|
|500|templates|209802|32156|9.777|1.004|529160|777429|
|500|strings|476647|41060|29.92|16.982|3210684|4338716|
|500|cbor|387033|32816|13.712|3.678|387234|2296024|
|500|msgpack|382031|33087|2.256|3.191|906480|2140619|
|500|deflate|33617|29291|14.257|8.408|984534|2738541|
|1000|json|983482|65368|21.193|14.977|1967038|5468085|
|1000|boxes|432052|60605|29.075|4.098|1196294|1677611|
|1000|templates|418054|60642|16.097|2.564|1050640|1542973|
|1000|strings|952899|78456|44.406|31.615|6443092|8690948|
|1000|cbor|773333|63199|22.993|6.778|775619|4584355|
|1000|msgpack|763331|63359|4.588|8.948|1812088|4275739|
|1000|deflate|65368|53476|29.096|14.93|1967038|5468085|

Boxes intern equal component objects by compact JSON. Templates intern complete ordered component arrays, including geometry. These indirections improve repeated layout and can share immutable objects after decoding. They require bounds and reference validation as schemas change. String pooling replaces string values, including names, keys stored as values and token references, with singleton index arrays. This fixture-specific representation risks ambiguity with singleton integer arrays in future documents. It cost more time and compressed poorly. Navigation IDs, scene hashes and route text often differ. Tokens are already mostly shared at document scope. Whole-stream deflate captures repeated navigation structure, labels and keys without an explicit schema change.

No implementation seeks directly into a page. Each reads the stream, then uses the route-keyed semantics dictionary. The measured decode column therefore approximates the cost before the first random lookup. CBOR canonical ordering and MessagePack over fixed source order were repeatable locally. They need binary tooling and policy for duplicate keys, type tags and limits. MessagePack order depends on the encoder. JSON works with conventional inspectors, schemas and both language stacks. Compressed JSON adds expansion risk and full decompression before random inspection. The reader accepts uncompressed JSON only. Test indexing and independent decoding limits before considering a binary profile. These measurements concern historical TFAC, not a new claim of identical savings for HYPT.
