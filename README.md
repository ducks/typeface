# Typeface · Hypertype

**We're all chars down here.** Typeface is a Moist Research experiment in compiling a static application into an installable OpenType font.

![Portfolio rendered from Typeset geometry](docs/specimens/portfolio-dark.svg)

A document holds the input. The font maps that input to a screen. A compatible editor handles typing and deletion. Viewing works offline with no browser, Python, JavaScript or server.

## Hypertype 0.1

The [experimental specification](spec/hypertype/README.md) separates the presentation a text editor can shape from the semantics an independent client can inspect. [Milestone findings](docs/milestones/03-results.md) · [Reader and trust guide](docs/hypertype.md) · [Host measurements](docs/research/ht-hosts.md)

After environment setup, install Node 18+ for the independent conformance harness. Run these commands at the repository root.

```sh
make hypertype conformance offline
export PATH="$PWD/target/release:$PATH"
hypertype inspect examples/directory/dist/directory.ttf
hypertype text examples/portfolio/dist/portfolio.ttf --route /projects
hypertype navigate target/offline/map.json ttps://portfolio.example/ /projects back back
make reports
```

The map is local. No URI resolution service or runtime is involved. Use the self-contained packages under dist/releases/VARIANT for exact pair verification. Generated releases are unsigned. A successful digest comparison alone gives no publisher authority.

## Start here

Use `nix develop` in the checkout, or install Rust stable with Cargo, rustfmt and Clippy, GNU Make and Python 3.11–3.14. On Linux the following creates a local environment. Other platforms may need a system ots-sanitize in place of the sanitizer wheel.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
make build
export PATH="$PWD/target/debug:$PATH"
typeface init portfolio --typeset
cd portfolio
typeface check --strict
typeface build
typeface inspect dist/portfolio.ttf
typeface graph
typeface export --all --format svg
```

The CLI includes its compiler modules, default fonts and GPD library. Use the Python environment from requirements.txt for the compiler and reader. Publication now also uses jsonschema and cryptography. Linux and Darwin have directory swap implementations. Linux was tested. Use `typeface init hello-glyph` for the original format. [Tutorial](docs/tutorial.md) · [Language and component reference](docs/typeset.md) · [Original schema](docs/schema.md)

## Open a font

Run `make examples` from the repository root or unpack a release. Use application-local loading where available. Only install fonts you have built and trust. In an editor choose the installation family shown by inspect. Use a wide, empty left-to-right line, normal tracking and required ligatures (rlig). Try 240 pt and allow at least 400 pt of horizontal space. Adjust page width or zoom as necessary. Type the command without spaces or styling changes.

|Project source|Font under its dist directory|Try|
|---|---|---|
|[Hello Glyph](examples/hello-glyph/typeface.toml)|hello-glyph.ttf|@, @a, @p, @p1, @p2|
|[Component Catalogue](examples/catalogue/typeface.toml)|catalogue-dark.ttf|@a typography, @d then n, @g patterns|
|[General Purpose Portfolio](examples/portfolio/typeface.toml)|portfolio-dark.ttf|@p then 1–9, @r research, @f The Pond|
|[Placeville](examples/placeville/typeface.toml)|placeville-ivory.ttf|@t transportation, @a airport|
|[Hypertype Directory](examples/directory/typeface.toml)|directory-dark.ttf|@ for identifiers, @i for instructions|

Type @p1 in the portfolio, press Backspace, then type 8 to open Typeface. If your editor deletes the entire cluster, retype the desired sequence. A selection can expose only the typed characters. Provide conventional text for readers and assistive technology. See [host evidence](docs/research/compatibility-matrix.md).

### Publication specimens

[Portfolio light](docs/specimens/portfolio-light.svg) · [Portfolio dark](docs/specimens/portfolio-dark.svg) · [Catalogue](docs/specimens/catalogue.svg) · [Placeville](docs/specimens/placeville.svg) · [Directory](docs/specimens/directory.svg) · [Hello Glyph](docs/specimens/hello-glyph.svg)

Each Typeset build also produces a static dist/index.html, matching SVGs in dist/specimens and text under dist/semantic. Use these two portfolio files in a GitHub README with an accessible description.

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/specimens/portfolio-dark.svg">
  <img src="docs/specimens/portfolio-light.svg" alt="General Purpose Engineer. Selected projects, research, design, field notes and The Pond.">
</picture>
```

## Commands

|Command|Behavior|
|---|---|
|typeface check|Validate, measure and check Typeset ink bounds. Use --strict for warnings as errors and --diagnostics-json for structured errors on stderr.|
|typeface build|Write the application font, manifest, route graph, report and publications. Use --theme gruvbox-light or --viewport compact on a project declaring those variants.|
|typeface preview|Generate the static specimen site. Open dist/index.html locally.|
|typeface export --route projects --format svg|Export a route and matching semantic text. Defaults to entry. Use --all for the site and all routes.|
|typeface graph|Print the sequence and transitions of every state as JSON.|
|typeface inspect FILE --json|Inspect embedded metadata and parsed font counts, independently of the source project.|
|typeface dev|Watch Typeset project contents and rebuild on changes. Stop with Ctrl+C.|
|typeface bench|Two Typeset compilation passes, reporting cold and warm timings as JSON lines.|

Run make build, test, lint, fmt, examples, validate, docs or check. The combined check includes static SVG regression comparisons and make experiments. Make bench writes measurements under target/ and prints the encoding trial. Make specimens refreshes the checked-in visual references. For optional Linux host tests install requirements-hosts.txt, Chromium, pango-view and rsvg-convert, then run make browser pango. Make release packages the native binary, examples and documentation in release/typeface.tar.gz. There is no upload step.

Docker builds and tests with `docker build -t typeface .`. Try `docker run --rm typeface` or run `docker run --rm -v "$PWD:/work" -w /work --user "$(id -u):$(id -g)" typeface typeface build` in a trusted project. The compiler targets deterministic TTF bytes. Reports, tar timestamps and images can vary.

## Research and contributions

- [Baseline](docs/milestones/02-baseline.md) and [Typeset results](docs/milestones/02-results.md)
- [Architecture](docs/architecture/compiler.md), [navigation](docs/architecture/state-model.md), [profiles](docs/architecture/runtime-model.md), [metadata](docs/architecture/metadata.md)
- [OpenType capabilities](docs/research/opentype-capabilities.md), [Forum Alphabet audit](docs/research/discourse-font-audit.md), [performance](docs/research/typeset-scaling.md)
- [Security and licensing](docs/security.md), [contributing](CONTRIBUTING.md), [roadmap](docs/plan.md)

The framework is MIT licensed. DejaVu assets have [separate notices](assets/LICENSE-DejaVu.txt). The GPD marks remain brand artwork. No Vault Alarm files are included.
