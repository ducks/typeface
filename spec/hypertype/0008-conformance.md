# 8 · Conformance

A producer MUST satisfy chapters 1–7. A reader MUST bound inputs, check the sfnt directory, verify any supplied envelope and both digests, enforce exact embedded agreement, validate semantic structure and cross-references, and verify signatures and trust before releasing claims. An explicitly supplied incomplete pair MUST fail. A bare unbound sidecar MUST NOT attach semantics. The first applicable failure terminates recovery. Inspection never fetches, installs or executes anything.

Result | Conditions | Permitted operations
---|---|---
verified | valid signed pair with locally pinned publisher | inspect, routes, text, destinations and operator-authorized local map selection
unverified | valid embedded document alone, unsigned matching pair, or valid signature with unknown key | inspect and report inert claims, routes, text and destinations
visual-only | recognizable TrueType container without HYPT or supplied pair | inspect container only
unsupported | unsupported spec, mandatory feature, capability, action or transform | diagnostics only
invalid | malformed input, mismatch, conflict or bad signature | diagnostics only

All other operations are denied by default. Visual display is a separate safety decision under chapter 1. A verified status alone MUST NOT authorize any action. A local operator MAY separately pin a specific release envelope digest and application identity for local map selection without claiming publisher verification.

[Cases](fixtures/cases.json) define expected diagnostics, warnings, allowed and prohibited operations. The semantics sentinel input means the entire decoded input document after patches. Null means no semantic output. Apply a dotted patch to v01/application.manifest.json by member or array index, deleting on null, adding clipboard for copy. Use compact UTF-8 JSON and an unsigned envelope over the selected bytes for patched vectors. Change vectors are materialized in tools/conformance.py. The oversized recipe avoids checking in an 8 MiB blank file. Test keys are public. A conforming reader MUST agree on all normative results. Other errors SHOULD include field context. Independent shaping and visual checks MUST remain separate from reader conformance.
