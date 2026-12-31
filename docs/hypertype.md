# Using the Hypertype reader

Start with the checkout and the Python environment in the README. Node 18+ is needed only for conformance. Linux is the tested publication system. The library is pure Python plus jsonschema and cryptography. The executable is a deterministic zip application bundling both schemas. It does not import the compiler, use a shaping engine or require a project. The second reader in tools/reader.mjs is an independent Node fixture harness with its own directory parser, structural checks, navigation validation and Ed25519 verification. It implements the vocabulary of these two local schemas only.

```sh
make hypertype examples
export PATH="$PWD/target/release:$PATH"
d=examples/portfolio/dist/releases/gruvbox-dark-desktop
hypertype validate "$d/application.manifest.json"
hypertype inspect "$d/application.ttf"
hypertype verify "$d/application.ttf" --manifest "$d/release.json"
hypertype routes "$d/application.ttf"
hypertype destinations "$d/application.ttf"
hypertype text "$d/application.ttf" --route /projects
hypertype html "$d/application.ttf" > target/portfolio.html
make offline
hypertype navigate target/offline/map.json ttps://portfolio.example/ /projects back back
```

Use --manifest with the envelope, including when recovering routes or text from a stripped font. The reader looks only for the fixed sibling application.manifest.json. It checks the exact SHA-256 values and equality with HYPT whenever present. Inspect returns status, diagnostic, warnings, operation policy and the full semantic document including features and capabilities. Validate checks a semantic document by itself. Verify without a pin accepts unsigned digest correspondence with status unverified. Unknown signers and verification failures exit nonzero. For authenticity supply `--trust PUBLISHER=HEX` to verify using an independently provisioned Ed25519 public key. The command then requires verified status. Never copy the key from an untrusted package. The signed test vectors deliberately use a public test key. No production private keys are stored.

The operator map uses explicit local folder names plus pinned release hashes and publisher/application pairs. It is trusted configuration. The demonstration creates it from known local builds. The client opens start, reports every external application on the current page, checks a selected reference against those links, verifies the pinned target, selects its entry, and processes explicit absolute paths and back operations. History lives for one command. The Forum and Research references intentionally have no local package. A missing or changed target stops the command. Nothing is fetched, launched or installed.

## Authoring and migration

Set publisher to a lowercase segment at the top level of either project format. Default local. Slug, version, theme, viewport and page identifiers determine the remaining fields. Entry maps to / and other IDs receive a leading slash. Typeset emits structured roles at layout time before outlines. Legacy Hello emits paragraphs plus the local graph. English is currently fixed for examples. Audit language and alternative text before publication. Nonlocal capabilities are derived from typed links. Only action:copy and action:backspace are understood. Unknown actions fail. The profile has no custom action handler.

The old compiler's manifest.json still describes TFAC. A 0.2 font alone appears visual-only to Hypertype. Rebuild from source with the new compiler and validate all sequences. Preserve the original hash. Use a new application release when distributing changed content. If only legacy bytes remain, use typeface inspect for historical information. A publisher must author, review and bind any new sidecar to those exact bytes. Never transfer a sidecar on family or screenshot similarity.

## Publishing

One build creates one selected release. The immutable identity is the hash, not the local directory name. dist/releases/VARIANT contains exactly application.ttf, application.manifest.json and release.json. A rebuild replaces this package. Root copies of the envelope and document accompany the most recent build. Use per-variant triples to avoid pairing the default alias with a later themed build. Additional route maps, build diagnostics, old metadata and preview exports are auxiliary and unsigned. Export and preview can update those separately. Do not treat them as authenticated.

The Rust parent checks all states with rustybuzz after FontTools reopens the serialized font. The publisher copies the existing generated output tree into a private sibling, rejects symlinks and special files, replaces the selected variant's route trees and package, checks schema, digests and exact staged bytes, then exchanges directories. An initial install uses rename. Linux uses renameat2 RENAME_EXCHANGE, Darwin uses renamex_np RENAME_SWAP. Unsupported exchanges fail closed. A test injects TYPEFACE_FAIL_BEFORE_SWAP=1 and compares every prior file, then verifies obsolete route SVG and TXT removal on success. Linux tests cover the exchange. Darwin remains unverified. No Windows implementation.

This is a single-writer namespace switch on a supporting filesystem. It provides no power-loss durability or locking. Open the package through a single directory handle or recheck both digests to detect readers spanning a switch. A killed writer can leave a private temporary directory. Retained variants are independent previous builds. For an all-variant release use a clean project output tree, build each desired variant and archive only the selected validated triples. A project owns dist. Keep personal files elsewhere. CPU and disk costs grow with retained variants. There is no public hosting, persistent registry or automatic update.

## Research

Run make spec for schema validation, make conformance for both readers, make security for bounded mutation and publication tests, make encoding for reversible historical measurements, make reports for the reports, and make compat for the optional [Linux host runs](research/ht-hosts.md). The [frozen corpus](../spec/hypertype/fixtures/README.md) includes exact version and reproduction notes. The independent reader checks sfnt container structure only. Validate and isolate fonts before rendering.
