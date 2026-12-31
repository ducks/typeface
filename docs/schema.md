> This page documents the original unversioned format. See [Typeset 2](typeset.md) for new applications.

# typeface.toml

See the complete [Hello Glyph](../examples/hello-glyph/typeface.toml) and [portfolio](../examples/portfolio/typeface.toml) files. Use UTF-8 TOML, unique keys and no unknown fields. All dimensions are integer design units.

|Root field|Meaning|
|---|---|
|name, version|Nonempty strings for display and metadata, at most 100 and 32 bytes|
|slug|Output basename, e.g. hello-glyph|
|family|Installation name, up to 40 ASCII letters, digits or spaces, starting with a letter. Avoid reserved font names.|
|entry|Route ID for @|
|theme|dark or light. A command line override applies to one invocation.|
|width, height|128–1800, one screen. Height becomes one em.|
|padding, gap|0–300, outer inset and space between top-level blocks|
|font|Optional local static TrueType file inside the project. Supply printable ASCII outlines and license permission to modify and distribute. The compiler uses DejaVu Sans when omitted.|

IDs for routes, components and slug use 1–48 lowercase ASCII letters, numbers or hyphens. Each [routes.ID] has a title, a nonempty blocks array of component IDs in reading order, and optional keys mapping one lowercase letter or digit to another route ID. Each destination must have one incoming edge except the entry, which has none. Keys can repeat at different parents. Route IDs are logical addresses. The compiler writes canonical physical sequences to routes.json.

Each [components.ID] requires kind. A named definition can be placed repeatedly. Text can interpolate {title} and {app} from its route and application. The grammar has no expressions.

|kind|Content|
|---|---|
|heading, text, footer, logo|Required text string. Logo is a typographic wordmark.|
|rule|Horizontal rectangle, default height 1|
|spacer|Empty vertical space, default height 12|
|stack, row|children array. A row divides available width equally. A stack takes the sum of child heights.|
|navigation|Outgoing keys sorted lexically with destination titles. Uppercase labels denote lowercase input.|
|list|items array of literal strings|

Optional width and height set the box including padding. Margin is outside it. Set margin, padding and gap as single nonnegative integers. Gap separates children or items. Leave padding at zero for rules and spacers. Text accepts size (8–128), accent (boolean) and align (left, center, right). Line height is 1.25 times size rounded down. Printable ASCII only, whitespace collapses and wrap occurs between words using rounded advances. There is no kerning or complex text shaping within a screen. An overlong word, unresolvable title or overflowing box fails compilation. A custom face may also fail the final ink bounds check.

## Limits and trust

512 KiB manifest, 8 MiB local asset, 512 routes, eight edges per path, 1,024 component definitions, nesting through depth 12, 64 children or items, 256 block visits per screen, 600 marks per screen and 100,000 per app. Font writing also limits point counts. Linux backend ceilings are 768 MiB virtual memory and 120 CPU seconds. These are guardrails, not a sandbox. Run untrusted projects in a restricted working directory without sensitive files, external mounts or network access. Treat dist as disposable. Inspect reads a bounded sfnt and reports self-declared TFAC metadata alongside parsed counts. Inspection does not authenticate contents. Validate before installing and use trusted local type assets only.

The compiler embeds the supplied font's name records 0 and 13 where available. Check all additional redistribution terms yourself. The bundled [DejaVu notices](../assets/LICENSE-DejaVu.txt) travel with releases. No proprietary lettering or canonical duck artwork is bundled.
