# Milestone 3 · Hypertype findings and next steps

**Independent clients can use application fonts offline.** Two readers recovered the same semantic documents and policy decisions. A local map linked four separately compiled packages. The clearest result came from stripping the Directory font. Two distinct original releases became the exact same sanitized byte string. Clients must retain the selected provenance separately from that byte string.

## What shipped

The [0.1 specification](../../spec/hypertype/README.md) is experimental. It separates a presentation plane consumed by ordinary shapers from an ordered semantic document consumed by independent clients. Both original authoring formats still build. Rust validates routes and checks shaped glyphs. Typeset emits reading-order nodes during layout. The common writer adds HYPT and preserves TFAC. A separate library checks each detached package before publication. [Architecture and signing decisions](../adr/005-hypertype.md) · [Usage and migration](../hypertype.md)

Identity starts with publisher and application. Release and variant select a visual edition. Artifact identity is the digest of exact bytes. Provenance may relate several artifacts and several parents. A route is stable within an application independent of its sequence. The [semantic schema](../../spec/hypertype/schemas/manifest.json) covers identity, edition, entry, available variants, feature and capability lists, content, destinations and optional extensions. The [release schema](../../spec/hypertype/schemas/release.json) covers both exact digests and optional derivative and signature pairs.

Each examples/PROJECT/dist/releases/VARIANT directory contains application.ttf, application.manifest.json and release.json. The first two are bound by SHA-256 in the third. Signatures cover a fixed record of those identifiers, parent, transform and key. Verification uses independent Ed25519 implementations and an explicitly pinned key. The ordinary examples are unsigned. Trusted test vectors use a public demonstration key. A client-generated derivative records its verified source and local OTS result without claiming a publisher signature.

The Python reader in hypertype_core has no compiler or renderer dependency. The Node reader in tools/reader.mjs parses the directory itself and implements the schema subset with independent checks. The Python harness supplies inputs and compares each result against an oracle. Both readers report verified, unverified, visual-only, unsupported or invalid. Inert text and destination inspection are available for unverified documents. The host must grant any actual operation separately.

## Evidence

- [Baseline](03-baseline.md) reproduced before changes. Current local checks passed three Rust and twenty Python tests, lint, formatting, snapshot assertions, documentation and experiments. All 15 example TTF names passed FontTools, HarfBuzz and OTS. The compiler checks expected glyph and advance for every route with rustybuzz.
- [44 frozen and derived cases](../../spec/hypertype/fixtures/cases.json) agree on both readers including semantic output, diagnostics and operation lists. Eleven fresh variant packages also agree, covering all seven content roles. Tests include conflicting or absent metadata, modified font, modified document, unsupported requirements, signatures, malformed inputs, identity and route errors, actions, links and derivatives. The local replay with OTS 9.2.0 matched the frozen derivative. Nix ran the historical checks and skipped replay because its OTS version differed.
- Local, clean Nix and Docker builds matched [all 15 SHA-256 values](../research/ht-fonts.sha256). Run sha256sum -c docs/research/ht-fonts.sha256 after make examples. This covers generated application fonts. Timing reports and tar timestamps vary.
- [Host results](../research/ht-hosts.md) include Firefox 162.0.1, Chromium 158.0.8127.36 and Qt 6.12.0 on Manjaro Linux. Five and 500 states were tested with selected live transitions. Qt's private clipboard returned input sequences. Existing Pango/Cairo references passed. Browser driver-to-capture times were tens of milliseconds. The 1,000-state shaping microbenchmark was 2.354 µs median in this run. The historical 2.190 µs sample is within a different run and load.
- [Publication](../hypertype.md#publishing) passed injected pre-exchange failure, byte-for-byte retention, removed-route cleanup and symlink refusal. A Linux directory swap covers one build. Separate preview exports, independently built variants, concurrent writers and power-loss durability require separate treatment.
- [Threat model](../security.md#hypertype-01) covers structural parsing, bounds, untrusted claims and future client boundaries. Inspection passed with socket and process creation blocked in the Python test. The Node harness reads controlled fixture paths. Neither reader implements network navigation, installation or destination handlers.

## Cost and failures

States | 0.2 bytes | 0.3 bytes | 0.3 HYPT | 0.3 TFAC | Full build ms
---:|---:|---:|---:|---:|---:
100|219792|298204|46756|130884|1817
500|949004|1342684|235502|650390|7441
1000|1860052|2647828|471452|1299792|8528
1024|1903916|2710708|482875|1331076|6223

[Raw measurements](../research/ht-scaling.json) include stage times, cold and warm results, memory, validation, glyph and lookup counts. Run python tools/scaling.py 1000 normal after cargo build --release with the Python environment active. These single samples under varying system load are noisy. The 1,024 build ran faster than 1,000, so timings cannot establish a throughput curve. All four passed. The 1,024 policy cap remains untested beyond that point. The larger artifact is a real regression. The compiler currently duplicates semantic material across TFAC and HYPT for compatibility.

The older cached Firefox build failed during setup. Installing the Playwright-matched binary succeeded. A boundary test caught an extra empty nesting level, fixed in both readers. The historical private table failed to survive OTS. String pooling barely helped raw size and hurt compressed size. The experiments do not establish native accessibility, indexed random access, safe rendering of arbitrary fonts, production key management, Windows publication or CoreText and DirectWrite support.

## Offline demonstration

Run make offline, then with the reader on PATH run the command below.

```sh
hypertype navigate target/offline/map.json ttps://portfolio.example/ /projects back back
```

The trace is Directory @, Portfolio @, Portfolio @p, Portfolio @, Directory @. The automated path also reaches Placeville and Catalogue. The operator pins complete envelopes in a trusted local map. Forum Alphabet and Moist Research remain visible, unresolved identifiers. No protocol registration, network service, deployment or runtime is involved.

## Research answers

1. **Can clients recognize the same application?** Yes. Python and Node agree across the measured corpus and fresh variants. This establishes interoperability within the tested 0.1 subset.
2. **Can semantics survive sanitization independently?** Yes, through a retained exact document and an explicit derivative association. Sanitized bytes alone lost both private tables.
3. **Can clients bind metadata to exact bytes?** Yes. Check both envelope digests and any embedded copy. An attacker can replace an unsigned envelope. A verified signature and trusted publisher binding add provenance. None of these checks proves that a description is truthful.
4. **Can links be interpreted without geometry?** Yes. The four typed destination kinds have source, target and accessible name. Parsing never follows a link.
5. **Can applications navigate offline?** Yes, through explicit client choices, a pinned map, route sequences and a bounded in-memory history. Shaping alone stays within a font.
6. **How far can metadata shrink?** At 1,000 states the same 983,482-byte 0.2 document used 418,054 bytes with shared templates and 65,368 with level-9 deflate, reductions of 57.5% and 93.4%. [Full trial](../research/ht-encoding.md). These are research encodings. The wire profile retains bounded uncompressed JSON.
7. **What must TTPS guarantee?** Retrieve immutable release envelopes and exact artifacts over existing HTTPS, preserve derivative lineage and detached bytes, support bounded content-addressed caches, reject unsupported policy, define freshness, version selection, explicit updates and rollback protection. A transport cache must keep semantic bindings separate when equal bytes have different provenances.
8. **What must World Wide Vim guarantee?** Isolate validation and shaping, check policy before activation, display trust and identity conflicts, offer accessible document and focus navigation, preserve history, handle absent semantics safely and request consent for every sensitive action.
9. **What remains outside pure OpenType?** Transport, identity verification, authorization, clipboard operations, mutable history, persistent state, dynamic data, arbitrary search, editing behavior and accessible platform objects all require a host or separate runtime.

## Publication and next work

[HT-001 · The Font Is the Application](../research/HT-001.md) · [HT-002 · On the Density of Font Applications](../research/HT-002.md) · [HT-003 · Visual Survival and Semantic Survival](../research/HT-003.md)

Run make reports. Each target/reports/ht-NNN/dist contains Markdown, HTML, semantic text, SVGs and a seven-state font. Enter @ then 1 through 6. Each section body is checked against the source. The release archive is release/typeface.tar.gz.

Before TTPS, test a compact build without duplicated legacy metadata, require an independently reviewed trust and rotation policy, expand cross-platform and accessibility testing, and design crash-durable snapshot storage. Then specify discovery and retrieval over HTTPS using these existing release triples and the frozen sanitized collision as an acceptance case. See the [roadmap](../plan.md).
