# Hypertype visual compatibility

Manjaro Linux rolling x86_64, kernel 6.6.162-2-MANJARO. Run make compat after installing requirements-hosts.txt, Playwright Firefox with `playwright install firefox`, system Chromium, /usr/bin/python3 with PyQt6, pango-view and rsvg-convert. Use PLAYWRIGHT_FIREFOX for a matching custom binary. No global font installation. The Playwright Ubuntu 24.04 fallback binary worked on this rolling OS with a support warning. Trying the older cached Firefox build 1572 first failed during page setup.

The small probe uses Hello Glyph. The dense probe generates the normal 500-state field application in target/compat/dist/field.ttf. Both are 800 × 480. Test the entry and last route, backspace to the parent and retype the last key twice. Browser screenshots are compared against same-host SVG at 480 CSS pixels. Monochrome trials remove COLR and CPAL from an in-memory copy. Maximum errors are maximum per-channel mean absolute differences on the 0–255 scale across six captures.

Host | Load / entry / live / delete | Color and mono error small | Color and mono error dense | Metrics | Selection / clipboard | Wrap / accessibility
---|---|---|---|---|---|---
Firefox 162.0.1, Playwright 1.66.1 build 1589 | pass both | 0.175 / 0.226 | 0.214 / 0.294 | 800 × 480 crop matched | exact input / untested | untested / untested
Chromium 158.0.8127.36 | pass both | 0.008 / 0.217 | 0.011 / 0.275 | same | exact input / untested | untested / untested
Qt 6.12.0 QTextEdit offscreen | pass both, three repeatable distinct images | #282828 sample / mono untested | same | both 400 px advance at 240 px | exact input via private clipboard | untested / untested
Pango/Cairo | existing Hello snapshots only | color SVG comparison | untested | 800 × 480 | untested | untested
CoreText, DirectWrite, standalone Linux GUI editors | untested | untested | untested | untested | untested | untested

Qt checks changes and repeatability without SVG pixel equality. Browser white-space was preformatted. Selection returned character sequences. These tests cannot establish native assistive access to the contents.

## Latency

Wall milliseconds from driver input through capture, median of six transitions including initial load of the glyph after face readiness. Different transitions type different numbers of keys. Firefox small and dense measured 55.85 and 42.15 in color, 56.95 and 42.50 mono. Chromium measured 51.0 and 42.7 in color, 48.2 and 42.7 mono. Qt key event through event processing and widget grab measured 7.24 and 7.15 at half size. Screenshot encoding, scheduling, automation and paint are included to varying degrees. These are neither display scanout nor isolated shaping timings. Avoid ranking hosts from this sample.

## Portable procedure

Copy each dist package and SVG references. Record OS build, editor or framework and exact engine version. Use process-private font registration if available. On macOS use a CoreText process registration and NSTextView. On Windows use a private DirectWrite collection and editable control. In Linux editors use an isolated fontconfig environment. Record family match and measure advance at 240 px. Use routes.json to enter @, append the final route suffix one character at a time, delete once, retype, select all and copy into plain text. Compare each visited screen with SVG and record deletion granularity. Repeat below one screen width with wrap enabled. Test a stripped color copy separately. Inspect accessibility trees and read with a screen reader. Report each dimension separately including failures and unknowns. No macOS or Windows hardware was used here.
