# Compatibility protocol

Start with an empty, single-style LTR line, installed face or local font resource, default tracking, rlig on, 420 px size and at least 800 px width. Type @, a, delete, p, 1, delete, 2. Check titles, palette, baseline, right and lower edges. Select and copy the run into plain text. Narrow the line and repeat. Record version, platform, loading, entry, transitions, deletion unit, color, metrics, selection and wrapping separately. Compare outlines in monochrome too.

## Evidence from Linux

Automated Hello Glyph results. Yes denotes a measured pass, — is outside a tool's scope, ? is untested. Navigation in batch shapers means shaping complete input strings. Only the Chromium row includes live keyboard edits. No manual GUI pass is claimed.

|Environment|Load|Entry|Navigation|Backspace|Color|Metrics|Selection|Wrap|
|---|---|---|---|---|---|---|---|---|
|HarfBuzz 15.0.0 via uharfbuzz 0.57.0|Yes|Yes|Yes|—|—|advance|—|—|
|rustybuzz 0.20.1|Yes|Yes|Yes|—|—|advance|—|—|
|Chromium 158.0.8127.36 contenteditable|Yes|Yes|Yes|Yes|Yes|Yes|source|?|
|pango-view 1.58.2, Cairo|Yes|Yes|Yes|—|Yes|Yes|—|?|
|Firefox|?|?|?|?|?|?|?|?|
|LibreOffice Writer|?|?|?|?|?|?|?|?|
|Qt / Kate|?|?|?|?|?|?|?|?|
|macOS CoreText / TextEdit|?|?|?|?|?|?|?|?|
|Windows DirectWrite / Notepad|?|?|?|?|?|?|?|?|
|GNOME Text Editor, VS Code|?|?|?|?|?|?|?|?|
|Terminal emulators|?|?|?|?|?|?|?|?|

Both shapers also passed every portfolio sequence. FontTools 4.69.1 reopened both fonts with checksum checking, and OTS 9.2.0 accepted both. The Nix shell also built Hello Glyph with FontTools 4.63.0 and OTS 9.3.0. Sanitization may drop TFAC. Use the original for inspection.

Run make browser and make pango after installing requirements-hosts.txt and system Chromium, pango-view, fontconfig and rsvg-convert. The former injects a local font into an empty editable line with no application handlers. Playwright drives keys and checks selection. The latter uses a temporary fontconfig file and static strings. Both compare every screen at 800 × 480 against the same exported SVG, with an upper bound of 3 on the largest channel mean absolute error on a 0–255 scale. Observed maxima were 0.010 and 1.325 respectively. Chromium selected @p2 and also matched the last screen after removing COLR/CPAL and comparing against black on white. No inference about native color preferences follows from this forced fallback.

For Firefox repeat with the same editable CSS and a local font. For Writer and TextEdit choose a large paper width, a single rich-text run and automatic leading. In Kate, GNOME Text Editor, Notepad and VS Code check whether a proportional custom face can be selected, then record ligature settings and try the protocol above. For a terminal, use a temporary profile and print the strings without shell interpolation. Record cell clipping, rejection of nonmonospaced faces or missing shaping as separate failures. Native platform results require the actual OS and editor versions. A Pango utility result alone cannot qualify a desktop editor.

## Typeset 0.2 host extension

The Chromium 158 harness in tools/typeset_browser.py drives actual keys in a plain contenteditable field with no navigation callbacks. It backspaces to shared prefixes, checks the input string and compares every shaped frame to the route SVG. The tolerance is 2 on the largest channel mean absolute error in 0–255 units. Each application uses its natural width and em height. Automated Linux results follow.

|Project|Color frames|Variants|Worst error|
|---|---:|---|---:|
|Catalogue|40|dark/light × desktop/compact|0.1006|
|Portfolio|64|dark/light × desktop/compact|0.0202|
|Placeville|8|ivory desktop|0.0136|
|Directory|2|dark desktop|0.0171|

All 114 matched. The 16 portfolio dark desktop screens also matched a black outline reference with CPAL and COLR stripped, worst error 0.3726. These checks exercise nested fallback construction, vector artwork and editing. No inter-application navigation, dynamic palette switching, accessibility API, line wrap or additional native GUI behavior is inferred. Pango and live selection coverage remain scoped to the original Hello Glyph probes. FontTools, OTS, rustybuzz and HarfBuzz covered all generated example fonts including aliases.
