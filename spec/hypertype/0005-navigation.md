# 5 · Navigation

Each route MUST have a unique absolute id and unique sequence. The root path is / and other paths consist of slash-prefixed lowercase ASCII segments starting with an alphanumeric and continuing with alphanumerics or hyphens. No escaping, empty segments or dot references. Relative authoring paths MUST be resolved at compilation. Entry MUST name an existing route with sequence @. Other sequences append one to eight lowercase ASCII letters or digits. Every nonempty prefix MUST identify a route. Hosts MAY replace the entire run to jump across branches. Pure font descent appends a child key. Deletion depends on host editing. No history or focus is stored in the font.

Every destination has exactly from, kind, target and name. The source MUST exist. Name supplies a human-readable description. Preserve destination order. No destination grants authority.

Kind | Target | Capability and host duty
---|---|---
LocalRoute | Existing absolute route ID | local. Select its sequence on user navigation
ExternalApplication | ttps://authority/path | applications. Confirm selection and validate a separately identified package
ExternalResource | https://authority/path | resources. Require informed consent before any future handoff
HostAction | action:copy or action:backspace | clipboard or editing. Require explicit user intent for that operation

External authority comprises nonempty dot-separated lowercase ASCII labels, 1–63 letters, digits or internal hyphens. Path MAY be absent or begin with a single slash. After that slash allow ASCII letters, digits, underscore, dot, slash, tilde and hyphen. Reject adjacent slashes, adjacent dots and single-dot path segments. Reject credentials, ports, escapes, queries, fragments, whitespace, ambiguous encodings and other schemes. Application targets are opaque experimental references interpreted by an explicit local map. No scheme registration, DNS ownership inference or network resolution is implied.

Readers MUST reject unknown actions. No shell, script or path instruction is valid. Missing map entries or unavailable optional features MUST leave the current application unchanged and expose descriptive text. Exact release constraints and variant preferences belong to operator map selection in 0.1. Clients MUST NOT infer a latest release. Cross-links and aliases require host selection of a complete sequence and MUST NOT introduce implicit loops or automatic redirects.
