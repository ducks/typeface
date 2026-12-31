# 4 · Integrity

A producer MUST finalize embedded semantic bytes before serializing the font. The detached envelope MUST carry artifact and manifest, respectively SHA-256 identifiers of the entire final font and exact detached semantic bytes. Hashes MUST include all padding and whitespace. If HYPT exists, it MUST equal the detached bytes byte-for-byte. Neither JSON reformatting nor fallback to one of two conflicting sources is permitted. There is no embedded whole-file digest.

The optional key and signature MUST occur together as lowercase raw Ed25519 hex, 32 and 64 bytes respectively. Use standard Ed25519 verification. The signed message is ASCII, formed by concatenating the following lines, each terminated by one LF including the last. Substitute the exact field values. An absent parent or transform uses one ASCII hyphen.

```
Hypertype/0.1
<artifact>
<manifest>
<parent>
<transform>
<key>
```

The profile fixes all signed fields. Unknown envelope fields MUST fail. Manifest bytes transitively bind publisher, release and capabilities. Producers SHOULD serialize JSON compactly with lexicographically sorted keys. Verification MUST NOT reserialize semantic bytes. A matching digest establishes correspondence within this envelope. A signature establishes key possession. Clients MUST require an independently configured publisher-to-key binding for verified status and MUST enforce any operator signature requirement even when both signature fields were stripped. Unknown keys never grant trust. Rotation requires explicit replacement through the operator's trust channel. No timestamp, revocation, freshness, rollback protection or content safety follows from these checks.

A publisher derivative MUST carry a valid signature, parent digest unequal to artifact and transform "ots-9.2.0". It MUST represent the publisher's validated output of OTS 9.2.0 on that parent. The signature authenticates this assertion. A reader MAY independently replay it. Unsupported transformations MUST fail. An unsigned derivative declaration is invalid.

For a local derivative the client MUST verify the original with a trusted pin, run its own explicitly selected supported sanitizer on those same bytes, check for conflicting surviving metadata, then record origin local, parent, transform, new artifact digest and manifest digest together in local trusted storage. Only that operation or a fresh replay may establish local provenance. A supplied record alone MUST NOT qualify. Recheck bytes before reuse. Local records MUST NOT be relabeled as publisher signatures. Sanitization MUST NOT be weakened to preserve HYPT.

**Rationale.** Signing a fixed envelope avoids a self-reference and avoids dependence on language-specific JSON normalization. Two parents can produce the very same sanitized byte string.
