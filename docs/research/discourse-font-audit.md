# Forum Alphabet audit

Read-only clone of [ducks/discourse-font at 68097f6](https://github.com/ducks/discourse-font/tree/68097f6d367d0ee3c347c8f0f148069156363a6b). Inspected the checked-in binary with TTFont, zipfile and uharfbuzz without executing archive members. These findings concern this revision.

## Compilation

[forum.py](https://github.com/ducks/discourse-font/blob/68097f6d367d0ee3c347c8f0f148069156363a6b/forum.py#L74-L225) starts from generated A–Z boards or overrides from latest.json and the first post of up to three topics. PlainText strips markup. A row contains title, username, reply count, likes and body. Board letters, ordering, counts and topic slots drive the design.

FontBuilder uses 1000 units/em. It copies regular and bold DejaVu Sans at 1/8 scale into a small alphabet of printable ASCII and four symbols. Regular characters supply cmap defaults. Uppercase mappings are replaced by board composites. Label placement accumulates scaled advances, normalizes whitespace and some punctuation, substitutes question marks and stops at a right limit. Topic body wrapping is by character count (58, four lines). Headings and rules are placed at fixed coordinates. There is no general flow engine. Child bounds are transformed explicitly for positive diagonal scales. A zero-advance post base shares geometry among four action strips and a draft. Board and action advances are 9000, draft advance 1650 so subsequent ordinary letters sit beside the prompt. Ascender 4200 and descender −420 explain the unusual line spacing.

Binary inventory, 694 glyphs, head, hhea, maxp, OS/2, hmtx, cmap, loca, glyf, name, post and GSUB. No GPOS, GDEF or color tables. DFLT and latn register rlig with eight type-4 lookups. Each repeats the transition set, consuming a current screen and one input. A digit selects a slot, l and b XOR two bits, r enters draft. No record is persisted by a substitution. Uppercase starts another board. Local shape probes gave F → boardF, F1lb → postF13 and F1llllllll → postF11 plus u108_0. That last leftover is the finite step budget. Backspace depends on the editor deleting one character and reshaping.

## Execution boundaries

The sfnt is followed by a ZIP containing __main__.py, server.py, index.html, caret.js, live.js, boards.json, LICENSE.txt and forum.sqlite3. Python can open the same path as a zipapp. Rebuilding from a template recovers alphabet glyphs and metrics and copies GSUB bytes when glyph order matches. This shortcut relies on unchanged rule semantics. A snapshot export requires a distinct unused path. In serve mode [server.py](https://github.com/ducks/discourse-font/blob/68097f6d367d0ee3c347c8f0f148069156363a6b/server.py) serves loopback, handles a subset of JSON routes, serializes SQLite, regenerates snapshots and locks/checks the prior file before replacement. This is application code with write privileges. Never run an untrusted font this way.

index.html uses @font-face, an input with rlig, normal tracking and explicit sizing. Caret and live scripts augment editing. Pages mode runs Python from the shipped archive via CDN Pyodide in forum-worker.js and persists SQLite in IndexedDB with revision checks. Neither publication nor persistence follows from browser shaping. The README describes native editor use at large sizes with about five lines of leading. No cross-editor pass list was found. Splitting runs, clipping overlarge metrics, disabled features, stripping trailing data and stale font caches all threaten portability.

test.py checks ZIP integrity, board coverage and hb-shape names for slots, flags, repeated toggles and drafts. test_server.py exercises temporary copies, persistence across restart, JSON responses, escaping and unsuccessful writes. These are source observations, separate from the probes above. No automated GUI editing evidence inferred.

## Reuse boundary

|Forum concept|Typeface abstraction|What stays outside Core|
|---|---|---|
|Board, slot|Entry, route|Discourse fetch and sorting|
|Post flags|Enumerated states|Likes, bookmarks, publication|
|Label, rule, header|Scene primitives and components|Fixed forum coordinates|
|Repeated lookup|Bounded graph lowering|Draft semantics|
|Alphabet cache|Reusable outline pool|Archive as template|
|Snapshot, server|Future Live adapter|SQLite, locks, networking|
|Input scripts|Future Host|Caret simulation and forms|

LICENSE.txt covers DejaVu, Bitstream Vera and Arev material. No general source grant identified. Treat the scripts and bundled binary as unavailable for copying. No upstream code or assets extracted. Typeface carries a separate distribution of DejaVu Sans with its own notices and renames derived faces.
