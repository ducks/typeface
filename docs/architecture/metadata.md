# TFAC compiler metadata · schema 1

For 0.3 application interoperability see [Hypertype](../../spec/hypertype/README.md). TFAC remains a compiler inspection format. HYPT and its exact detached copy carry the public document.

Each Typeset font includes a private TFAC table with UTF-8 JSON. This project-local tag carries no registration claim. The sidecar manifest.json and manifests/THEME-VIEWPORT.json have the same decoded value. Whitespace, key order and escaping may differ. The original Hello Glyph uses an unversioned subset. Use `typeface inspect FILE --json` to read the embedded copy. It adds measured glyph_count, lookup_count, file_bytes and color. The inspect command expects an original font with TFAC.

|Field|Meaning|
|---|---|
|schema_version|Integer 1. Reject unknown major schemas. Consumers should tolerate additional fields.|
|id, application, version, family, compiler|Project slug, display name, app version, installation family and compiler version|
|entry|Route ID and @|
|states|Ordered route, sequence and keys records. routes.json is this array. route_count and state_count agree.|
|semantics|Map from ID to title, reading-order text, component boxes in preorder with nesting depth, expansion names when present, and scene_key. The source AST and private input records are not archived.|
|destinations|Declared links with from, kind and target. A local transition includes key. Automatic navigation also records its edges. The complete transition graph is always in states.|
|theme, themes, tokens|Selected name, available names and resolved scalar values|
|viewport, viewports, width, height|Selected name, variant definitions and selected dimensions|
|assets, dependencies|Input asset IDs, relative paths, license labels, SHA-256 content hashes and direct input path hashes|
|features, compatibility, capabilities|Expected shaping feature and declared assumptions. A capability declaration grants no permission.|

Typed destinations are discriminated records. LocalRoute targets a directly keyed child. ExternalApplication uses an illustrative ttps identifier, ExternalResource accepts https, and HostAction names an action such as action:copy. Back emits action:backspace with a parent hint. External syntax accepts lowercase ASCII hosts and simple paths, without userinfo, ports, percent escapes, queries or fragments. The compiler draws a visible arrow and identifier. It does no discovery, fetching, scheme registration or execution. The five reserved .example identifiers in the directory are fixtures.

The semantic portion is capped at 6 MiB and the complete table must be smaller than 8 MiB. Inspection limits the whole file to 64 MiB. Treat all fields as claims. An input hash is useful for invalidation, not publisher authentication. Do not auto-resolve a URI or trust a sidecar found beside an unrelated download.

In [the OTS experiment](../research/typeset-experiments.json), sanitization removed TFAC. The original and sanitized directory shaped both paths identically. A client without metadata can render known input. It cannot reliably recover page names, text or declared links from the shape alone. Supply a matching trusted manifest separately. Future Hypertype work should bind it to a verified artifact digest and define compatibility negotiation before any host action.
