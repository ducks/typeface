# ADR 005 · Detached release binding and two readers

Accepted for the experimental 0.1 profile.

## Context

The legacy and new Directory artifacts sanitize to identical bytes. An application cannot recover publisher provenance from those bytes. The 0.2 component boxes also require knowledge of a compiler-specific layout model. A standalone client needs independent reading order, destinations and host requirements.

## Decision

Keep TFAC for existing inspection. Add a separate HYPT table and byte-identical application.manifest.json. The envelope covers two SHA-256 values computed after serialization. It has no filenames or arbitrary paths. Release signing uses a fixed ordered byte record with Ed25519 through [cryptography](https://cryptography.io/en/latest/hazmat/primitives/asymmetric/ed25519/) and Node's built-in verifier. Test-only keys are public. The caller pins a publisher key. The ordinary compiler has no signing keys or signing side effects.

We compared direct verification with [Cosign blob verification](https://docs.sigstore.dev/cosign/verifying/verify/). A certificate or bundle-based deployment could offer richer identity evidence but would need issuer policy, trust material and a defined offline bundle lifecycle. The experiment tests direct public-key pins. Production use needs a separate decision on key provisioning, authenticated rotation, expiry, revocation and rollback. JSON sorting alone would not make differently escaping libraries agree on signed bytes. The fixed signed record avoids general JSON canonicalization.

Use a separate Python library with JSON Schema and a Node conformance harness. Both can read the binary directory without a glyph interpreter. This keeps the existing Rust frontend and avoids a dependency from the reader to Typeset. The Python compiler packaging step imports the public validator. Neither reader imports compiler modules.

## Consequences

Both semantic copies cost bytes. The [encoding comparison](../research/ht-encoding.md) supports investigating template pooling before committing to an indexed binary format. Retain uncompressed JSON for offline tooling, review and simple limits. Keep all transport, host consent and executable extensions outside the format. Publication uses an atomic directory exchange for one variant and a retained set of independent variant packages. The distribution unit is the verified triple. The local mutable output path provides no historical archive.
