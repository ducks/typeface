export PATH := $(CURDIR)/.venv/bin:$(PATH)
CLI := $(CURDIR)/target/debug/typeface
.PHONY: build test lint fmt check examples validate bench docs release browser pango experiments specimens
build:
	cargo build --locked
test: build
	cargo test --locked
	python3 -m unittest discover -s tests
lint:
	cargo fmt --check
	cargo clippy --locked --all-targets -- -D warnings
	ruff check tools tests hypertype_core
	ruff format --check tools tests hypertype_core
fmt:
	cargo fmt
	ruff format tools tests hypertype_core
check: lint test validate docs experiments conformance offline reports
examples: build
	cd examples/hello-glyph && $(CLI) build && $(CLI) export --all
	for app in catalogue portfolio; do (cd examples/$$app && $(CLI) build --theme gruvbox-light --viewport compact && $(CLI) build --theme gruvbox-light && $(CLI) build --viewport compact && $(CLI) build) || exit 1; done
	cd examples/placeville && $(CLI) build
	cd examples/directory && $(CLI) build
specimens: examples
	cp examples/portfolio/dist/specimens/gruvbox-dark-desktop/home.svg docs/specimens/portfolio-dark.svg
	cp examples/portfolio/dist/specimens/gruvbox-light-desktop/home.svg docs/specimens/portfolio-light.svg
	cp examples/placeville/dist/specimen.svg docs/specimens/placeville.svg
	cp examples/catalogue/dist/specimens/gruvbox-dark-desktop/art.svg docs/specimens/catalogue.svg
	cp examples/directory/dist/specimen.svg docs/specimens/directory.svg
validate: examples
	python3 tools/validate.py examples/*/dist/*.ttf
	python3 tools/snapshots.py
experiments: examples
	python3 tools/experiments.py
pango: examples
	python3 tools/pango.py
browser: examples
	python3 tools/browser.py
	python3 tools/typeset_browser.py
bench:
	python3 tools/encoding.py
	cargo build --locked --release
	python3 tools/scaling.py
	python3 tools/density.py
docs:
	cargo doc --no-deps --locked
release: check
	cargo build --release --locked
	mkdir -p release
	tar --exclude="*.png" -czf release/typeface.tar.gz -C target/release typeface hypertype -C $(CURDIR) README.md LICENSE assets/LICENSE-DejaVu.txt requirements.txt examples library docs spec -C target reports

.PHONY: spec conformance hypertype security compat offline reports encoding
hypertype:
	python3 tools/pack_reader.py
	target/release/hypertype --help
spec:
	python3 -c 'from hypertype_core.reader import schema; from jsonschema import Draft202012Validator as V; [V.check_schema(schema(k).schema) for k in ("manifest","release")]'
conformance: spec hypertype
	python3 -m tools.conformance
	target/release/hypertype verify spec/hypertype/fixtures/v01/original.ttf --manifest spec/hypertype/fixtures/v01/original.json --trust moist=$$(python3 -c 'import json;print(json.load(open("spec/hypertype/fixtures/v01/original.json"))["key"])') >/dev/null
security: build conformance
	python3 -m unittest discover -s tests -p test_hypertype.py
offline: examples hypertype
	python3 -m tools.check_packages
	python3 -m tools.offline
	target/release/hypertype navigate target/offline/map.json ttps://portfolio.example/ /projects back back
compat: browser pango
	python3 tools/compat.py
	/usr/bin/python3 tools/qt_compat.py
encoding:
	python3 tools/encoding.py
reports: build hypertype
	python3 -m tools.reports
