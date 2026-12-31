# Hypertype 0.1

Moist Research · experimental specification · offline profile

MUST and MUST NOT impose unconditional requirements or prohibitions. SHOULD and SHOULD NOT permit exceptions with understood consequences. MAY indicates a choice. The following chapters and two local schemas are normative except for passages marked rationale, examples or implementation notes. Apply both structural and cross-field rules. Reject ambiguous documents.

1. [Application model](0001-application-model.md)
2. [Identity](0002-identity.md)
3. [Manifest](0003-manifest.md) · [schema](schemas/manifest.json)
4. [Integrity](0004-artifact-integrity.md) · [envelope schema](schemas/release.json)
5. [Navigation](0005-navigation.md)
6. [Capabilities](0006-capabilities.md)
7. [Semantic content](0007-semantic-content.md)
8. [Conformance](0008-conformance.md) · [vectors](fixtures/cases.json)

## Implementation notes

Run `make spec conformance` from the checkout. The reader accepts only local files. For a complete unsigned package see examples/directory/dist/releases/gruvbox-dark-desktop after make examples. For an intentionally public signing key see fixtures/v01/original.json. Never authorize that key outside tests. The format has no external standards status, registration or registry dependency.
