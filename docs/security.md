# Security and asset policy

Run untrusted builds as an unprivileged user in a clean offline sandbox, with no secret material, writable host mounts or untrusted tools on PATH. Isolated Python imports, file budgets and validation reduce risk. They do not isolate native font libraries from the operating system. Keep Cargo, Python, FontTools, HarfBuzz, the sanitizer and host renderer patched.

|Input|Boundary|
|---|---|
|Malicious source|Strict known declarations, explicit project paths, bounded named imports, finite trees, typed parameters, expansion and dimension limits. Expressions are field lookups and a fixed formatter list.|
|Data collections|Local files only. No fetch hooks, plugins or arbitrary script evaluation. JSON duplicate keys and ragged CSV fail. Markdown is literal text. Treat all rendered and referenced fields as potentially public.|
|Paths and assets|Reject absolute paths, traversal, symlink resolution outside the allowed path, hidden and output trees in Typeset. The @gpd allowlist is embedded. Reject active XML, unsupported SVG tags and attributes, entity references, scripts, linked images and external resource paints.|
|Generated fonts|Generate fresh tables, no archive, executable or copied source bytecode. Reopen with FontTools and assert rustybuzz output. Run make validate for OTS and HarfBuzz before distribution. OTS can rewrite or remove data.|
|Metadata and destinations|Escape SVG and HTML text. Navigation strings are inert. Reject userinfo and queries. A future client must separately validate metadata, require consent, constrain retrieval, check content type, size, provenance and integrity, and sanitize before rendering.|
|Developer outputs|The compiler trusts its installed dependencies and local project ownership. Avoid racing a build with another writer. Watch mode reads file contents for hashes. Keep projects separate from personal directories.|

Limits include 512 KiB per source document, 2 MiB per dataset, 128 KiB per SVG, 8 MiB per font, 32 MiB of aggregate project reads, 12 import levels, 24 expansion levels, 1,024 records per iteration, 512 visits per page, 100,000 visits per app, 1,200 marks per page, 220,000 marks overall, 60,000 points per screen and 30,000 allocated glyphs. Linux Typeset backend limits include 1,100 MiB of address space, 120 CPU seconds and 64 MiB per output file. The publication writer caps aggregate text and SVG bytes at 256 MiB. Smaller platform limits and format constraints may apply first. The original source format has its own limits.

No secret scanner can infer every sensitive string. Keep credentials out of inputs, tokens, paths, labels and records. Builds carry rendered copy, resolved tokens, dependency names and source hashes. Keep local font files and private data out of commits and release directories. Publish from a clean reviewed checkout. Never execute a downloaded font as a program.

## Licensing

The bundled DejaVu Sans regular, bold and mono files came from the installed DejaVu distribution. Keep [its separate notices](../assets/LICENSE-DejaVu.txt) with copies. Derived faces use new names. The backend transfers available name IDs 0 and 13 and includes notices in SVG metadata. Outline conversion, subsetting and publication require appropriate rights. A license field records an author's statement. It cannot establish those rights. Use only approved static TrueType files. Purchased lettering such as Vault Alarm is not bundled.

The unmodified front-facing soft-serve-dark.svg and soft-serve-light.svg files come from the owner's General Purpose Design static/soft collection. Brand use in the examples does not grant an independent MIT license to the marks. Placeville takes its municipal colors and civic references from the local Zoned Placeville survey. No replacement municipal logo is asserted. The project does not copy Forum Alphabet implementation code.

## Hypertype 0.1

Assume both channels are hostile. A user-selected path is a local input. The Python reader refuses final symlinks, special files, oversized artifacts, duplicate or overlapping tables, out-of-range offsets and a malformed head marker. It reads only directory records and the semantic table. It does not validate all outlines, instructions, checksums or visual truth. Use an isolated process and a current sanitizer before rendering. Never relax OTS or install an unknown font globally for metadata recovery.

The JSON profile bounds bytes, depth, raw delimiters, fields, route and list counts. It rejects duplicates, invalid UTF-8, numeric values, malformed typed destinations, undeclared effects and unsupported mandatory requirements. No external schema references are loaded. Compressed inputs have no reader path. Keep expansion limits if a future profile adds one. The mutation tests exercise 256 reproducible byte changes and malformed destinations. They provide limited coverage. They are not a security audit or coverage-guided fuzzing. Impose independent memory and CPU quotas for untrusted inputs.

A matching unsigned envelope can be fabricated by an attacker. Verify with a separately provisioned publisher pin whenever authenticity is required. Reject altered or mismatched bytes, conflicts, unsupported transforms and signature stripping under that policy. Keep the map and pins in trusted, race-free storage. Never authorize from metadata. A local-map digest identifies exactly one envelope. Do not copy the demonstration's automatic pin creation into a client that accepts untrusted packages. No production publisher trust is bootstrapped here.

Commands accept only explicitly selected local files. Map entries are restricted to single segment directories under the selected map folder. There is no URI-to-path conversion. Host actions are descriptive and no subprocess can be requested by an application. Explicit sanitizer replay is a separate trusted-tool experiment. The static reader escapes HTML and neutralizes terminal controls. Future TTPS clients need bounded downloads, trusted origins, redirect controls, explicit integrity and freshness policy, and isolation between cache, validation, rendering and any consent UI. See [ADR 005](adr/005-hypertype.md).
