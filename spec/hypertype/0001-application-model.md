# 1 · Application model

A presentation is a standalone TrueType sfnt containing screen geometry, metrics, typography, optional colors and a deterministic mapping from input strings to screen states. The publisher MUST make the entry and each declared route renderable in a compatible single left-to-right run without auxiliary files, private table interpretation, scripts or I/O. Each sequence MUST yield one screen glyph. A publisher MUST test its own route mapping. Glyph numbers have no cross-artifact meaning.

A semantic document describes one variant in application terms. It MUST provide identity, release, routes, destinations, capabilities and reading-order content. A release envelope associates those claims with exact bytes. A package MUST carry the font, detached semantic document and envelope. A standalone font MAY include the identical semantic document in a private HYPT table. A host MUST treat absence as loss of embedded semantics. It MUST NOT infer semantics, authorship or equivalence from shape similarity, display names, legacy tables or the presence of glyphs.

Inspection MUST be passive. Rendering MUST NOT resolve destinations, install fonts or invoke executable application content. A host MAY offer isolated visual display separately after its own font safety checks, even after semantic failure. It MUST discard the failed association first.

**Rationale.** A sanitizer can remove every semantic claim and leave the presentation intact. Conversely, an author can sign misleading content. Proof of association and testing the screen are separate tasks.
